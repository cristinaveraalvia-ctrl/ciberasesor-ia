"""Diagnóstico rápido: prueba cada modelo de Gemini y la API de CVE (NVD).

Uso (en la carpeta del proyecto, con el entorno activado):
    python probar_modelos.py
"""
import time

from dotenv import load_dotenv

load_dotenv()

from src.agent import get_chat_model  # noqa: E402

MODELOS = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
]

print("=== Modelos de Gemini ===", flush=True)
for nombre in MODELOS:
    t = time.time()
    try:
        r = get_chat_model(nombre).invoke("Responde solo: hola")
        texto = str(r.content).strip().replace("\n", " ")[:40]
        print(f"OK    {nombre:24s} {time.time() - t:5.1f}s  -> {texto}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR {nombre:24s} {time.time() - t:5.1f}s  -> {str(e)[:110]}", flush=True)

print("\n=== API de CVE (NVD) ===", flush=True)
try:
    import requests

    t = time.time()
    resp = requests.get(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": "CVE-2024-3094"},
        timeout=25,
    )
    print(f"NVD respondió {resp.status_code} en {time.time() - t:.1f}s", flush=True)
except Exception as e:  # noqa: BLE001
    print(f"ERROR NVD -> {str(e)[:150]}", flush=True)
