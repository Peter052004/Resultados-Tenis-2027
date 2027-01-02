-- Tennis Draw Manager 2027 · shared results
-- Run this in Supabase SQL Editor AFTER creating your admin user.
-- Replace YOUR_SUPABASE_AUTH_USER_UUID below with the User UID shown in Authentication > Users.

create table if not exists public.shared_results (
  id text primary key check (id = 'main'),
  payload jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id)
);

alter table public.shared_results enable row level security;

grant select on public.shared_results to anon, authenticated;
grant insert, update on public.shared_results to authenticated;

drop policy if exists "Anyone can read shared tennis results" on public.shared_results;
create policy "Anyone can read shared tennis results"
  on public.shared_results for select
  to anon, authenticated
  using (true);

drop policy if exists "Only owner can insert shared tennis results" on public.shared_results;
create policy "Only owner can insert shared tennis results"
  on public.shared_results for insert
  to authenticated
  with check (auth.uid() = 'YOUR_SUPABASE_AUTH_USER_UUID'::uuid);

drop policy if exists "Only owner can update shared tennis results" on public.shared_results;
create policy "Only owner can update shared tennis results"
  on public.shared_results for update
  to authenticated
  using (auth.uid() = 'YOUR_SUPABASE_AUTH_USER_UUID'::uuid)
  with check (auth.uid() = 'YOUR_SUPABASE_AUTH_USER_UUID'::uuid);

insert into public.shared_results (id, payload)
values ('main', '{}'::jsonb)
on conflict (id) do nothing;
