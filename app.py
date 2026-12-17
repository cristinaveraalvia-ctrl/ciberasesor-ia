"""CiberAsesor IA - interfaz Streamlit (login, conversaciones, chat con citas)."""
import logging

import streamlit as st

from src import auth

log = logging.getLogger("ciberasesor")

st.set_page_config(page_title="CiberAsesor IA", page_icon="🛡️", layout="wide")


@st.cache_resource(show_spinner="Conectando con la base de datos...")
def get_service():
    from src.bootstrap import build_service
    return build_service()


# - login
def login_view():
    st.title(" CiberAsesor IA")
    st.caption("Asesor de ciberseguridad ética con LangChain, RAG y memoria de conversaciones.")
    tab_in, tab_up = st.tabs(["Iniciar sesión", "Crear cuenta"])
    with tab_in:
        with st.form("login"):
            email = st.text_input("Correo", key="li_email")
            password = st.text_input("Contraseña", type="password", key="li_pass")
            if st.form_submit_button("Entrar", type="primary"):
                try:
                    st.session_state.user = auth.sign_in(email, password)
                    st.rerun()
                except auth.AuthError as exc:
                    st.error(str(exc))
    with tab_up:
        with st.form("signup"):
            email = st.text_input("Correo", key="su_email")
            password = st.text_input("Contraseña (mínimo 8 caracteres)", type="password", key="su_pass")
            if st.form_submit_button("Registrarme"):
                try:
                    res = auth.sign_up(email, password)
                    if res["user"]:
                        st.session_state.user = res["user"]
                        st.rerun()
                    st.success(res["message"])
                except auth.AuthError as exc:
                    st.error(str(exc))


# - fuentes
def render_sources(sources):
    if not sources:
        return
    with st.expander(f"📚 Fuentes consultadas ({len(sources)})"):
        for s in sources:
            kind = s.get("type")
            if kind == "doc":
                st.markdown(f"**{s['source']}**, p. {s['page']}  ·  relevancia {s.get('relevance', '?')}")
                st.caption(s.get("snippet", ""))
            elif kind == "web":
                st.markdown(f"🌐 [{s['title']}]({s['url']})")
                st.caption(s.get("snippet", ""))
            elif kind == "cve":
                st.markdown(f"🛑 [{s['id']}]({s['url']}) · CVSS {s.get('score')} ({s.get('severity')})")


# - chat
def chat_view(svc):
    user = st.session_state.user
    uid = user["id"]
    conv_id = st.session_state.get("conv_id")

    # -barra lateral: usuario, nueva conversación y lista
    with st.sidebar:
        st.markdown(f"👤 **{user['email']}**")
        if st.button("➕ Nueva conversación", use_container_width=True, type="primary"):
            st.session_state.conv_id = svc.new(uid)["id"]
            st.rerun()
        st.divider()
        convs = svc.conversations(uid)
        if not convs:
            st.caption("Aún no tienes conversaciones.")
        for c in convs:
            active = c["id"] == conv_id
            label = ("▶ " if active else "") + c["title"]
            if st.button(label, key=f"conv_{c['id']}", use_container_width=True):
                st.session_state.conv_id = c["id"]
                st.session_state.pop("confirm_delete", None)
                st.rerun()
        if conv_id and any(c["id"] == conv_id for c in convs):
            with st.expander("Opciones de la conversación"):
                new_title = st.text_input("Nuevo nombre", key=f"rn_{conv_id}")
                if st.button("Renombrar", key=f"rnb_{conv_id}"):
                    svc.rename(uid, conv_id, new_title)
                    st.rerun()
                if not st.session_state.get("confirm_delete"):
                    if st.button("🗑️ Eliminar", key=f"del_{conv_id}"):
                        st.session_state.confirm_delete = True
                        st.rerun()
                else:
                    st.warning("¿Eliminar esta conversación y su historial?")
                    if st.button("Sí, eliminar", key=f"delok_{conv_id}", type="primary"):
                        svc.delete(uid, conv_id)
                        st.session_state.pop("conv_id", None)
                        st.session_state.pop("confirm_delete", None)
                        st.rerun()
                    if st.button("Cancelar", key=f"delno_{conv_id}"):
                        st.session_state.pop("confirm_delete", None)
                        st.rerun()
        st.divider()
        if st.button("Cerrar sesión", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    # -historial de la conversación abierta
    st.title("🛡️ CiberAsesor IA")
    if conv_id and not any(c["id"] == conv_id for c in convs):
        st.session_state.pop("conv_id", None)  # la conversación ya no existe
        conv_id = None
    if conv_id:
        for msg in svc.history(uid, conv_id):
            with st.chat_message(msg["role"]):
                st.markdown(msg["text"])
                if msg["role"] == "assistant":
                    render_sources(msg["sources"])
    else:
        st.info("Crea una conversación nueva o escribe tu primera pregunta abajo. "
                "Puedes preguntar por conceptos de hacking ético, noticias recientes o una vulnerabilidad (CVE).")

    # - nueva pregunta
    question = st.chat_input("Pregunta sobre ciberseguridad...")
    if question:
        if not conv_id:
            conv_id = svc.new(uid)["id"]
            st.session_state.conv_id = conv_id
        with st.chat_message("user"):
            st.markdown(question[:2000])
        with st.chat_message("assistant"):
            try:
                st.write_stream(svc.stream(uid, conv_id, question))
            except Exception:
                log.exception("Error al consultar al agente")
                st.error("El servicio de IA no respondió. Espera unos segundos e intenta de nuevo.")
                return
        st.rerun()  # vuelve a dibujar con el título actualizado y las fuentes


def main():
    if "user" not in st.session_state:
        login_view()
        return
    try:
        svc = get_service()
    except Exception:
        log.exception("No se pudo iniciar el servicio")
        st.error("No se pudo conectar con los servicios. Revisa la configuración e intenta de nuevo.")
        return
    chat_view(svc)


main()
