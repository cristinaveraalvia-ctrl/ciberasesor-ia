"""Construye el servicio con las conexiones reales (Supabase + Gemini)."""
from __future__ import annotations

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config
from .agent import build_agent, get_chat_model, get_fallback_models
from .db import PgConversationStore, harden_tables
from .rag import get_vectorstore
from .service import ChatService
from .tools import make_tools


def make_pool() -> ConnectionPool:
    # autocommit + dict_row son requeridos por PostgresSaver; prepare_threshold=None
    # evita errores con el pooler de Supabase.
    return ConnectionPool(
        conninfo=config.database_url(), min_size=1, max_size=5, open=True,
        kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row},
    )


def build_service() -> ChatService:
    from langgraph.checkpoint.postgres import PostgresSaver

    pool = make_pool()
    checkpointer = PostgresSaver(pool)
    checkpointer.setup()                       # crea las tablas de checkpoints si no existen
    vectorstore = get_vectorstore()            # crea las tablas del vector store si no existen
    harden_tables(pool)                        # RLS: la API pública no puede leerlas
    agent = build_agent(get_chat_model(), make_tools(vectorstore), checkpointer, get_fallback_models())
    return ChatService(PgConversationStore(pool), agent, checkpointer)
