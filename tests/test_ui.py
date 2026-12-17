"""Prueba de la interfaz Streamlit con un servicio falso (sin Supabase ni Gemini)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from langchain_core.messages import AIMessage  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from src import tools as tools_mod  # noqa: E402
from src.agent import build_agent  # noqa: E402
from src.db import InMemoryConversationStore  # noqa: E402
from src.service import ChatService  # noqa: E402
from test_logic import FakeToolModel, make_vectorstore  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def fake_build_service(respuestas):
    saver = InMemorySaver()
    agent = build_agent(FakeToolModel(messages=list(respuestas)),
                        tools_mod.make_tools(make_vectorstore()), saver)
    return ChatService(InMemoryConversationStore(), agent, saver)


def test_login_se_muestra_sin_sesion():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Iniciar sesión", "Crear cuenta"]


def test_flujo_de_chat_con_citas(monkeypatch):
    import src.bootstrap as bootstrap
    svc = fake_build_service([
        AIMessage(content="", tool_calls=[{"name": "buscar_conocimiento", "args": {"consulta": "SQL"}, "id": "c1"}]),
        AIMessage(content="La inyección SQL mezcla datos y código (Fuente: libro.pdf, p. 2)."),
    ])
    monkeypatch.setattr(bootstrap, "build_service", lambda: svc)

    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["user"] = {"id": "usuario-1", "email": "ana@correo.com"}
    at.run()
    assert not at.exception
    assert any("ana@correo.com" in m.value for m in at.sidebar.markdown)

    at.chat_input[0].set_value("¿Qué es la inyección SQL?").run()
    assert not at.exception
    textos = [m.value for m in at.chat_message[1].markdown] if len(at.chat_message) > 1 else []
    assert any("inyección SQL" in t for t in textos)
    assert any("Fuentes consultadas" in e.label for e in at.expander)
    # la conversación aparece en la barra lateral con el título de la primera pregunta
    assert any("¿Qué es la inyección" in b.label for b in at.sidebar.button)
