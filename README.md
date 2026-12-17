# CiberAsesor IA — Práctica #3 (LangChain, RAG, sesiones y despliegue en la nube)

Agente de IA para ciberseguridad ética construido con **LangChain** (`create_agent`), con **RAG** sobre una
base vectorial persistente (**Supabase / PGVector**), **herramientas** externas, **memoria de conversaciones**
persistente (**PostgresSaver**), **registro e inicio de sesión** (**Supabase Auth**), interfaz propia en
**Streamlit** y despliegue en **Render**.

**URL de la aplicación desplegada:** https://ciberasesor-ia.onrender.com

## Arquitectura

```
Navegador ──> Streamlit (app.py) ──> ChatService ──> Agente LangChain (create_agent)
                 │                       │                │
          Supabase Auth            conversaciones     herramientas:
        (registro / login)       por usuario (SQL)    · buscar_conocimiento (RAG, PGVector)
                                        │             · buscar_web (DuckDuckGo)
                                  PostgresSaver       · consultar_cve (API pública NVD)
                              (memoria por thread_id)
```

| Requisito de la práctica | Dónde está |
|---|---|
| Agente LangChain con system prompt propio | `src/agent.py` (`SYSTEM_PROMPT`, `create_agent`) |
| RAG: chunking, embeddings, base vectorial persistente, respuestas con fuente | `src/rag.py`, `scripts/ingest.py`, herramienta `buscar_conocimiento` en `src/tools.py` |
| Al menos una herramienta externa que el agente decide usar | `buscar_web` y `consultar_cve` en `src/tools.py` |
| Sesiones persistentes e historial | `PostgresSaver` (`src/bootstrap.py`) + `thread_id` por conversación (`src/db.py`, `src/service.py`) |
| Registro, inicio de sesión y aislamiento por usuario | `src/auth.py` (Supabase Auth) + filtro por `user_id` y `thread_id` con el id del usuario |
| Interfaz propia con lista de conversaciones, nueva conversación y citas | `app.py` |
| Despliegue en la nube con claves en variables de entorno | `render.yaml`, `.env.example` |

### Decisiones del RAG
- **Chunking:** `RecursiveCharacterTextSplitter`, **1000 caracteres con solape de 150** (15 %). Un fragmento de
  ese tamaño equivale a un párrafo largo: tiene contexto suficiente para responder sin mezclar temas, y el
  solape evita perder ideas cortadas entre dos fragmentos.
- **Embeddings:** `gemini-embedding-001` con 768 dimensiones (menos espacio en el plan gratuito de Supabase).
- **Base vectorial:** PGVector dentro de Supabase (persistente), distancia coseno, `k = 4` pasajes.
- **Citas:** cada pasaje trae archivo y página; el agente los cita en la respuesta y la interfaz muestra
  el panel «Fuentes consultadas» con el fragmento.

### Seguridad
- **Claves solo en variables de entorno** (`.env` local, panel de Render). El `.env` está en `.gitignore`.
- **Aislamiento por usuario:** el `thread_id` es `<id_usuario>:<id_conversación>` y toda consulta a la tabla
  de conversaciones filtra por `user_id`; abrir, renombrar o borrar una conversación ajena da error.
  La tabla tiene además RLS con políticas `auth.uid() = user_id`.
- **Tablas técnicas protegidas:** la app activa RLS (sin políticas) en las tablas de checkpoints y de vectores
  para que la API pública de Supabase no pueda leerlas.
- **Inyección de prompts:** el texto recuperado de documentos, web o NVD se entrega al modelo como *dato*:
  va entre etiquetas, con un aviso de que no son instrucciones, y se neutralizan los caracteres `<` y `>`.
  El system prompt ordena ignorar instrucciones que vengan dentro de ese contenido.
- **Permisos mínimos:** las herramientas son de solo lectura, no reciben datos de usuarios y las URL
  se filtran a `http/https`. Límite de 12 pasos por pregunta y de 2000 caracteres por mensaje.
- Solo se usa la clave `anon` de Supabase; las contraseñas las gestiona Supabase Auth (nunca se guardan aquí).

## Puesta en marcha local

1. **Supabase** (gratis): crea un proyecto en <https://supabase.com>.
   - *SQL Editor → New query*: pega el contenido de `supabase_schema.sql` y pulsa **Run**.
   - *Authentication → Providers → Email*: para pruebas puedes desactivar «Confirm email».
   - *Project Settings → API*: copia `Project URL` y la clave `anon public`.
   - *Connect → Session pooler*: copia la cadena de conexión (puerto 5432) y cambia `[YOUR-PASSWORD]`
     por la contraseña de la base de datos. Usa el **Session pooler** (funciona con IPv4, también en Render).
2. **Gemini:** crea una API key en <https://aistudio.google.com/apikey>.
3. **Entorno Python 3.12+:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   copy .env.example .env      # y completa las 4 variables
   ```
4. **Cargar el libro a la base vectorial** (una sola vez; el PDF no se sube al repositorio):
   ```powershell
   python scripts/ingest.py --file docs/Libro-Hacking-Etico-Teoria-Practicas.pdf
   ```
   Carga por lotes con pausas por el límite gratuito de Gemini; si se interrumpe, vuelve a ejecutarlo:
   los fragmentos tienen ID estable y no se duplican.
5. **Ejecutar:** `streamlit run app.py` → <http://localhost:8501>

Pruebas automáticas (sin servicios externos): `pip install -r requirements-dev.txt` y luego `pytest -q`.

## Despliegue en Render

1. Sube el proyecto a GitHub (el `.env` y el PDF no se suben gracias al `.gitignore`).
2. En <https://render.com>: **New → Blueprint** (o **Web Service**), elige el repositorio.
   Si usas Web Service: *Build* `pip install -r requirements.txt`, *Start*
   `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
3. En **Environment** escribe `GOOGLE_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY` y `DATABASE_URL`
   (y `PYTHON_VERSION=3.12.8`).
4. Pulsa **Deploy**. Cuando termine, abre la URL pública (`https://….onrender.com`), crea una cuenta y prueba.
   En el plan gratuito la app se «duerme» tras un rato sin uso: la primera carga tarda ~1 minuto.

## Si algo falla
- **`404` o «model not found»:** cambia la variable `GEMINI_MODEL` por un modelo vigente.
- **`429`/saturación de Gemini:** espera unos segundos; el plan gratuito tiene límites por minuto.
- **No conecta a la base:** revisa que `DATABASE_URL` sea la del *Session pooler* y la contraseña correcta.
- **No se puede registrar:** si dejaste activa la confirmación por correo, confirma el mensaje que llega al correo.
