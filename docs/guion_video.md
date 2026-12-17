# Guion del video (máximo 3 minutos)

**0:00–0:20 — Introducción.** «Soy Cristina Vera. Esta es CiberAsesor IA: un agente LangChain con RAG,
herramientas, memoria y usuarios, desplegado en Render.» Mostrar la URL pública en el navegador.

**0:20–0:50 — Usuarios.** Crear una cuenta (o iniciar sesión). «El registro lo maneja Supabase Auth.»

**0:50–1:40 — RAG con fuentes.** Preguntar algo del libro (ej. «¿Qué tipos de hackers existen?»).
Abrir «Fuentes consultadas» y señalar archivo y página. «El agente buscó en la base vectorial de
Supabase; los fragmentos son de 1000 caracteres con solape de 150.»

**1:40–2:10 — Herramienta externa.** Preguntar «¿Qué se sabe de CVE-2024-3094?» o por noticias
recientes. «El agente decidió usar la API pública de NVD / la búsqueda web.»

**2:10–2:40 — Memoria y aislamiento.** Crear una nueva conversación, volver a la anterior y mostrar que
conserva el historial. Cerrar sesión, entrar con otra cuenta y mostrar que no ve las conversaciones de la primera.

**2:40–3:00 — Cierre.** «Claves en variables de entorno, tablas protegidas con RLS y contenido recuperado
tratado como dato, no como instrucción. Gracias.»

Consejos: graba en 1080p, cierra pestañas con datos personales y no muestres el panel de claves.
