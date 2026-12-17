"""Conversaciones por usuario. Cada consulta filtra por user_id (aislamiento)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

DEFAULT_TITLE = "Nueva conversación"

# Tablas que crean LangGraph / LangChain en el esquema public de Supabase.
# Se les activa RLS (sin políticas) para que la API REST pública no pueda leerlas.
HARDEN_TABLES = [
    "checkpoints", "checkpoint_blobs", "checkpoint_writes", "checkpoint_migrations",
    "langchain_pg_collection", "langchain_pg_embedding",
]


def make_thread_id(user_id: str, conv_id: str) -> str:
    """El thread_id lleva el id del usuario: dos usuarios nunca comparten hilo."""
    return f"{user_id}:{conv_id}"


def _valid_uuid(value: str) -> str | None:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, AttributeError, TypeError):
        return None


class InMemoryConversationStore:
    """Implementación en memoria (pruebas automáticas)."""

    def __init__(self):
        self._rows: dict[str, dict] = {}

    def list(self, user_id):
        rows = [r for r in self._rows.values() if r["user_id"] == user_id]
        return sorted(rows, key=lambda r: r["updated_at"], reverse=True)

    def create(self, user_id, title=DEFAULT_TITLE):
        now = datetime.now(timezone.utc)
        row = {"id": str(uuid.uuid4()), "user_id": user_id, "title": title,
               "created_at": now, "updated_at": now}
        self._rows[row["id"]] = row
        return dict(row)

    def get(self, user_id, conv_id):
        row = self._rows.get(str(conv_id))
        return dict(row) if row and row["user_id"] == user_id else None

    def rename(self, user_id, conv_id, title):
        row = self._rows.get(str(conv_id))
        if not row or row["user_id"] != user_id:
            return False
        row["title"] = title
        return True

    def touch(self, user_id, conv_id):
        row = self._rows.get(str(conv_id))
        if row and row["user_id"] == user_id:
            row["updated_at"] = datetime.now(timezone.utc)

    def delete(self, user_id, conv_id):
        row = self._rows.get(str(conv_id))
        if not row or row["user_id"] != user_id:
            return False
        del self._rows[str(conv_id)]
        return True


class PgConversationStore:
    """Implementación sobre Postgres (Supabase). Consultas parametrizadas."""

    def __init__(self, pool):
        self.pool = pool

    def _q(self, sql, params=(), fetch="all"):
        with self.pool.connection() as conn:
            cur = conn.execute(sql, params)
            if fetch == "all":
                return cur.fetchall()
            if fetch == "one":
                return cur.fetchone()
            return cur.rowcount

    def list(self, user_id):
        return self._q(
            "select id::text as id, title, updated_at from public.conversations "
            "where user_id = %s::uuid order by updated_at desc", (user_id,))

    def create(self, user_id, title=DEFAULT_TITLE):
        return self._q(
            "insert into public.conversations (user_id, title) values (%s::uuid, %s) "
            "returning id::text as id, user_id::text as user_id, title, updated_at",
            (user_id, title), fetch="one")

    def get(self, user_id, conv_id):
        cid = _valid_uuid(conv_id)
        if not cid:
            return None
        return self._q(
            "select id::text as id, user_id::text as user_id, title, updated_at "
            "from public.conversations where id = %s::uuid and user_id = %s::uuid",
            (cid, user_id), fetch="one")

    def rename(self, user_id, conv_id, title):
        cid = _valid_uuid(conv_id)
        return bool(cid) and self._q(
            "update public.conversations set title = %s, updated_at = now() "
            "where id = %s::uuid and user_id = %s::uuid", (title, cid, user_id), fetch="count") > 0

    def touch(self, user_id, conv_id):
        cid = _valid_uuid(conv_id)
        if cid:
            self._q("update public.conversations set updated_at = now() "
                    "where id = %s::uuid and user_id = %s::uuid", (cid, user_id), fetch="count")

    def delete(self, user_id, conv_id):
        cid = _valid_uuid(conv_id)
        return bool(cid) and self._q(
            "delete from public.conversations where id = %s::uuid and user_id = %s::uuid",
            (cid, user_id), fetch="count") > 0


def harden_tables(pool):
    """Activa RLS (sin políticas) en las tablas técnicas. Idempotente."""
    with pool.connection() as conn:
        for t in HARDEN_TABLES:
            conn.execute(f'alter table if exists public."{t}" enable row level security')
