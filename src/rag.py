"""RAG: embeddings, base vectorial persistente (PGVector en Supabase) y chunking."""
from __future__ import annotations

import hashlib

from langchain_text_splitters import RecursiveCharacterTextSplitter

from . import config


def get_embeddings():
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    return GoogleGenerativeAIEmbeddings(
        model=config.EMBED_MODEL,
        google_api_key=config.get("GOOGLE_API_KEY"),
        output_dimensionality=config.EMBED_DIM,
    )


def get_vectorstore(embeddings=None):
    from langchain_postgres import PGVector
    return PGVector(
        embeddings=embeddings or get_embeddings(),
        collection_name=config.COLLECTION,
        connection=config.sqlalchemy_url(),
        embedding_length=config.EMBED_DIM,
        use_jsonb=True,
        create_extension=False,  # la extensión se crea en supabase_schema.sql
    )


def split_documents(docs):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(docs)


def chunk_id(source: str, page, index: int) -> str:
    """ID estable: volver a cargar el mismo documento no duplica fragmentos."""
    return hashlib.sha1(f"{source}|{page}|{index}".encode()).hexdigest()


def search(vectorstore, query: str, k: int = config.TOP_K):
    """Devuelve [(Document, distancia)] ordenado de más a menos parecido."""
    return vectorstore.similarity_search_with_score(query, k=k)
