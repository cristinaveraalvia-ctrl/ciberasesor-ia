"""Carga documentos (PDF, TXT, MD) a la base vectorial de Supabase.

Uso:
    python scripts/ingest.py --file docs/Libro-Hacking-Etico-Teoria-Practicas.pdf

Es repetible: cada fragmento tiene un ID estable, así que volver a ejecutarlo no duplica
datos. Respeta los límites gratuitos de Gemini cargando por lotes con pausas y reintentos.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config  # noqa: E402
from src.rag import chunk_id, get_vectorstore, split_documents  # noqa: E402


def load(path: Path):
    from langchain_community.document_loaders import PyPDFLoader, TextLoader
    if path.suffix.lower() == ".pdf":
        docs = PyPDFLoader(str(path)).load()
    elif path.suffix.lower() in (".txt", ".md"):
        docs = TextLoader(str(path), encoding="utf-8").load()
    else:
        sys.exit("Formato no soportado (usa PDF, TXT o MD).")
    for d in docs:
        d.metadata["source"] = path.name   # solo el nombre del archivo, sin rutas del equipo
    return docs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True, help="Ruta del documento")
    ap.add_argument("--batch", type=int, default=20, help="Fragmentos por lote")
    ap.add_argument("--pause", type=float, default=20, help="Segundos entre lotes")
    ap.add_argument("--retries", type=int, default=5)
    args = ap.parse_args()

    path = Path(args.file)
    if not path.exists():
        sys.exit(f"No existe el archivo: {path}")

    docs = load(path)
    chunks = split_documents(docs)
    counters = {}
    ids = []
    for c in chunks:
        key = (c.metadata["source"], c.metadata.get("page"))
        counters[key] = counters.get(key, -1) + 1
        ids.append(chunk_id(c.metadata["source"], c.metadata.get("page"), counters[key]))

    print(f"{path.name}: {len(docs)} páginas -> {len(chunks)} fragmentos "
          f"(tamaño {config.CHUNK_SIZE}, solape {config.CHUNK_OVERLAP})")
    vs = get_vectorstore()

    total = len(chunks)
    for start in range(0, total, args.batch):
        batch, batch_ids = chunks[start:start + args.batch], ids[start:start + args.batch]
        for attempt in range(1, args.retries + 1):
            try:
                vs.add_documents(batch, ids=batch_ids)
                break
            except Exception as exc:  # límite de cuota u error temporal
                wait = args.pause * attempt
                print(f"  lote {start // args.batch + 1}: error ({type(exc).__name__}), "
                      f"reintento {attempt}/{args.retries} en {wait:.0f}s")
                time.sleep(wait)
        else:
            sys.exit("No se pudo cargar el lote tras varios intentos. Vuelve a ejecutar el script: "
                     "continuará sin duplicar.")
        print(f"  cargados {min(start + args.batch, total)}/{total}")
        if start + args.batch < total:
            time.sleep(args.pause)
    print("Listo. Documento cargado en la base vectorial.")


if __name__ == "__main__":
    main()
