"""Capa de servicio: une conversaciones, agente y memoria. Impone el aislamiento por usuario."""
from __future__ import annotations

from . import config
from .agent import load_history, stream_text
from .db import DEFAULT_TITLE, make_thread_id


class ChatService:
    def __init__(self, store, agent, checkpointer):
        self.store = store
        self.agent = agent
        self.checkpointer = checkpointer

    def _owned(self, user_id: str, conv_id: str) -> dict:
        conv = self.store.get(user_id, conv_id)
        if not conv:  # no existe o pertenece a otro usuario: mismo mensaje
            raise PermissionError("Conversación no encontrada.")
        return conv

    def conversations(self, user_id: str):
        return self.store.list(user_id)

    def new(self, user_id: str) -> dict:
        return self.store.create(user_id, DEFAULT_TITLE)

    def history(self, user_id: str, conv_id: str):
        self._owned(user_id, conv_id)
        return load_history(self.agent, make_thread_id(user_id, conv_id))

    def stream(self, user_id: str, conv_id: str, text: str):
        conv = self._owned(user_id, conv_id)
        text = (text or "").strip()
        if not text:
            raise ValueError("Escribe una pregunta.")
        text = text[:config.MAX_USER_CHARS]
        if conv["title"] == DEFAULT_TITLE:
            self.store.rename(user_id, conv_id, text[:40])
        self.store.touch(user_id, conv_id)
        yield from stream_text(self.agent, make_thread_id(user_id, conv_id), text)

    def rename(self, user_id: str, conv_id: str, title: str):
        self._owned(user_id, conv_id)
        title = " ".join((title or "").split())[:60]
        if title:
            self.store.rename(user_id, conv_id, title)

    def delete(self, user_id: str, conv_id: str):
        self._owned(user_id, conv_id)
        if self.store.delete(user_id, conv_id):
            self.checkpointer.delete_thread(make_thread_id(user_id, conv_id))
