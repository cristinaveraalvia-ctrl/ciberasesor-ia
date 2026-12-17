-- Ejecutar UNA vez en Supabase: SQL Editor -> New query -> pegar y Run.

-- 1) Extensión de vectores (para el RAG)
create extension if not exists vector with schema extensions;

-- 2) Conversaciones: cada fila pertenece a un usuario de Supabase Auth
create table if not exists public.conversations (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  title       text not null default 'Nueva conversación',
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index if not exists conversations_user_idx
  on public.conversations (user_id, updated_at desc);

-- 3) Seguridad: la API pública solo deja ver a cada usuario sus propias filas.
--    (La app se conecta con el rol postgres y además filtra siempre por user_id.)
alter table public.conversations enable row level security;
drop policy if exists "ver propias"      on public.conversations;
drop policy if exists "crear propias"    on public.conversations;
drop policy if exists "editar propias"   on public.conversations;
drop policy if exists "borrar propias"   on public.conversations;
create policy "ver propias"    on public.conversations for select using (auth.uid() = user_id);
create policy "crear propias"  on public.conversations for insert with check (auth.uid() = user_id);
create policy "editar propias" on public.conversations for update using (auth.uid() = user_id);
create policy "borrar propias" on public.conversations for delete using (auth.uid() = user_id);

-- Las tablas de checkpoints y de vectores las crea la app al arrancar y ella misma
-- les activa RLS (sin políticas) para que nadie pueda leerlas desde la API pública.
