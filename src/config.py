"""Configuración central. Todas las claves salen de variables de entorno."""
import os

from dotenv import load_dotenv

load_dotenv()

# --- Parámetros del RAG (justificación en el informe y el README) ---
CHUNK_SIZE = 1000      # ~1 párrafo largo: suficiente contexto sin diluir la búsqueda
CHUNK_OVERLAP = 150    # 15 %: evita cortar ideas en el límite entre fragmentos
TOP_K = 4              # pasajes que se devuelven al agente
COLLECTION = "ciberseguridad"
EMBED_DIM = 768        # dimensiones del embedding (ahorra espacio en Supabase)

# --- Modelos (se pueden cambiar sin tocar el código) ---
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")
CHAT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
# Modelos de respaldo (separados por coma) por si el principal responde 503/429
FALLBACK_MODELS = [m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()]

MAX_USER_CHARS = 2000  # límite de longitud de cada mensaje del usuario


def get(name: str, required: bool = True):
    value = os.getenv(name)
    if required and not value:
        raise RuntimeError(f"Falta la variable de entorno {name}")
    return value


def database_url() -> str:
    """URL 'postgresql://...' que usa psycopg (checkpointer y conversaciones)."""
    url = get("DATABASE_URL")
    url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    return url.replace("postgres://", "postgresql://", 1)


def sqlalchemy_url() -> str:
    """URL 'postgresql+psycopg://...' que usa PGVector (SQLAlchemy)."""
    return database_url().replace("postgresql://", "postgresql+psycopg://", 1)
