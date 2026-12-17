# Checklist de entrega — Práctica #3

## Antes de grabar
- [ ] Proyecto en Supabase creado y `supabase_schema.sql` ejecutado
- [ ] `.env` completo (GOOGLE_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY, DATABASE_URL)
- [ ] `python scripts/ingest.py --file docs/Libro-Hacking-Etico-Teoria-Practicas.pdf` terminado
- [ ] Probado en local: `streamlit run app.py`
- [ ] Repositorio en GitHub (sin `.env` ni PDF) y desplegado en Render
- [ ] URL pública de Render anotada y pegada en el README

## Capturas para el informe (de la app DESPLEGADA, con la URL visible en el navegador)
1. Pantalla de inicio de sesión / registro
2. Chat con una pregunta del libro y el panel «Fuentes consultadas» abierto (RAG con cita)
3. Respuesta que use la web o consultar_cve (herramienta externa)
4. Lista de conversaciones en la barra lateral (2 o más)
5. Una conversación anterior reabierta con su historial
6. Otra cuenta distinta: solo ve sus propias conversaciones (aislamiento)
7. Panel de Render con el servicio «Live» y las variables de entorno (SIN mostrar los valores)
8. Tablas en Supabase (Table Editor): conversations, checkpoints, langchain_pg_embedding
9. Salida de `pytest -q` con las pruebas en verde
10. Repositorio de GitHub (lista de archivos; que NO aparezca .env)
