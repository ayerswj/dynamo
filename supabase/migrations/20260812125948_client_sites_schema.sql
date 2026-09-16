-- Client sites schema (matches linked Supabase project)
-- Tables: clients, client_members, site_leads, site_events, review_requests,
--         reviews_cache, support_requests, call_events, client_secrets, rate_limits
-- Plus: storage bucket client-assets + public.create_client_secret / revoke_client_secret
--
-- Already applied on the linked project. Safe for greenfield / local `supabase db reset`.
-- Requires Auth (auth.users). Secrets live in Vault; public.client_secrets holds metadata only.

create extension if not exists "pgcrypto";
create extension if not exists "supabase_vault" with schema vault;

-- ---------------------------------------------------------------------------
-- clients
-- ---------------------------------------------------------------------------

create table if not exists public.clients (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  business_name text not null,
  support_slug text not null,
  tier text not null default 'growth'
    check (tier = any (array['starter'::text, 'growth'::text, 'enterprise'::text])),
  stripe_customer_id text,
  live_site_url text,
  hosting_status boolean not null default true,
  avg_job_value numeric,
  notification_phone text,
  google_review_url text,
  draft_slug text,
  constraint clients_support_slug_key unique (support_slug),
  constraint clients_stripe_customer_id_key unique (stripe_customer_id)
);

create unique index if not exists clients_draft_slug_uidx
  on public.clients (draft_slug)
  where draft_slug is not null;

-- ---------------------------------------------------------------------------
-- client_members
-- ---------------------------------------------------------------------------

create table if not exists public.client_members (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  role text not null default 'member'
    check (role = any (array['member'::text, 'owner'::text])),
  constraint client_members_client_id_user_id_key unique (client_id, user_id)
);

create index if not exists client_members_client_id_idx
  on public.client_members (client_id);
create index if not exists client_members_user_id_idx
  on public.client_members (user_id);

-- ---------------------------------------------------------------------------
-- site_leads
-- ---------------------------------------------------------------------------

create table if not exists public.site_leads (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  source text not null default 'estimator',
  name text not null,
  phone text not null,
  email text,
  payload jsonb not null default '{}'::jsonb,
  est_low numeric,
  est_high numeric,
  contacted_at timestamptz,
  status text not null default 'new'
    check (status = any (array['new'::text, 'contacted'::text, 'won'::text, 'lost'::text])),
  status_changed_at timestamptz,
  portal_note text
);

create index if not exists site_leads_client_created_idx
  on public.site_leads (client_id, created_at desc);
create index if not exists site_leads_client_status_idx
  on public.site_leads (client_id, status, created_at desc);

-- ---------------------------------------------------------------------------
-- site_events
-- ---------------------------------------------------------------------------

create table if not exists public.site_events (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  event_type text not null,
  path text,
  session_hash text,
  meta jsonb not null default '{}'::jsonb
);

create index if not exists site_events_client_created_idx
  on public.site_events (client_id, created_at desc);
create index if not exists site_events_client_type_idx
  on public.site_events (client_id, event_type, created_at desc);

-- ---------------------------------------------------------------------------
-- review_requests
-- ---------------------------------------------------------------------------

create table if not exists public.review_requests (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  lead_id uuid references public.site_leads (id) on delete set null,
  name text not null,
  phone text not null,
  status text not null default 'sent'
    check (status = any (array['sent'::text, 'failed'::text]))
);

create index if not exists review_requests_client_created_idx
  on public.review_requests (client_id, created_at desc);

-- ---------------------------------------------------------------------------
-- reviews_cache (1 row per client)
-- ---------------------------------------------------------------------------

create table if not exists public.reviews_cache (
  client_id uuid primary key references public.clients (id) on delete cascade,
  provider text not null default 'mock',
  place_id text,
  rating numeric,
  review_count integer,
  reviews jsonb not null default '[]'::jsonb,
  profile_url text,
  fetched_at timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- support_requests
-- ---------------------------------------------------------------------------

create table if not exists public.support_requests (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  subject text not null,
  message text not null,
  priority text,
  crm_system text,
  attachments text[] not null default '{}'::text[],
  status text not null default 'requested'
    check (status = any (array['requested'::text, 'in_progress'::text, 'done'::text]))
);

create index if not exists support_requests_client_created_idx
  on public.support_requests (client_id, created_at desc);
create index if not exists support_requests_client_status_idx
  on public.support_requests (client_id, status);

-- ---------------------------------------------------------------------------
-- call_events
-- ---------------------------------------------------------------------------

create table if not exists public.call_events (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  client_id uuid not null references public.clients (id) on delete cascade,
  call_sid text,
  from_number text,
  to_number text,
  duration_seconds integer,
  status text,
  meta jsonb not null default '{}'::jsonb
);

create index if not exists call_events_client_created_idx
  on public.call_events (client_id, created_at desc);

-- ---------------------------------------------------------------------------
-- client_secrets (metadata; plaintext in vault.secrets)
-- ---------------------------------------------------------------------------

create table if not exists public.client_secrets (
  id uuid primary key default gen_random_uuid(),
  client_id uuid not null references public.clients (id) on delete cascade,
  label text not null,
  kind text not null
    check (kind = any (array[
      'domain'::text, 'google_business'::text, 'social'::text, 'api_key'::text, 'other'::text
    ])),
  vault_secret_id uuid not null,
  preview text not null,
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create index if not exists client_secrets_client_created_idx
  on public.client_secrets (client_id, created_at desc);

-- ---------------------------------------------------------------------------
-- rate_limits (append-only window rows)
-- ---------------------------------------------------------------------------

create table if not exists public.rate_limits (
  id bigint generated always as identity primary key,
  bucket text not null,
  identifier_hash text not null,
  created_at timestamptz not null default now()
);

create index if not exists rate_limits_bucket_id_created_idx
  on public.rate_limits (bucket, identifier_hash, created_at desc);
create index if not exists rate_limits_created_at_idx
  on public.rate_limits (created_at);

-- ---------------------------------------------------------------------------
-- RLS (member portal policies; ingest via service_role)
-- ---------------------------------------------------------------------------

alter table public.clients enable row level security;
alter table public.client_members enable row level security;
alter table public.site_leads enable row level security;
alter table public.site_events enable row level security;
alter table public.review_requests enable row level security;
alter table public.reviews_cache enable row level security;
alter table public.support_requests enable row level security;
alter table public.call_events enable row level security;
alter table public.client_secrets enable row level security;
alter table public.rate_limits enable row level security;

drop policy if exists "members select own client" on public.clients;
create policy "members select own client"
  on public.clients
  for select
  to authenticated
  using (
    exists (
      select 1
      from public.client_members m
      where m.client_id = clients.id
        and m.user_id = (select auth.uid())
    )
  );

drop policy if exists "members select own membership" on public.client_members;
create policy "members select own membership"
  on public.client_members
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists "members select own support_requests" on public.support_requests;
create policy "members select own support_requests"
  on public.support_requests
  for select
  to authenticated
  using (
    exists (
      select 1
      from public.client_members m
      where m.client_id = support_requests.client_id
        and m.user_id = (select auth.uid())
    )
  );

drop policy if exists "members insert own support_requests" on public.support_requests;
create policy "members insert own support_requests"
  on public.support_requests
  for insert
  to authenticated
  with check (
    exists (
      select 1
      from public.client_members m
      where m.client_id = support_requests.client_id
        and m.user_id = (select auth.uid())
    )
  );

-- ---------------------------------------------------------------------------
-- Vault helpers (service_role only)
-- ---------------------------------------------------------------------------

create or replace function public.create_client_secret(
  p_client_id uuid,
  p_label text,
  p_kind text,
  p_value text,
  p_preview text
)
returns uuid
language plpgsql
security definer
set search_path to 'public', 'vault'
as $$
declare
  v_secret_id uuid;
  v_row_id uuid;
begin
  if p_label is null or length(trim(p_label)) < 2 or length(p_label) > 80 then
    raise exception 'invalid label';
  end if;
  if p_value is null or length(p_value) < 1 or length(p_value) > 5000 then
    raise exception 'invalid value';
  end if;
  if p_kind not in ('domain', 'google_business', 'social', 'api_key', 'other') then
    raise exception 'invalid kind';
  end if;

  v_secret_id := vault.create_secret(
    p_value,
    'client_secret:' || p_client_id::text || ':' || gen_random_uuid()::text,
    p_label
  );

  insert into public.client_secrets (
    client_id, label, kind, vault_secret_id, preview
  ) values (
    p_client_id, trim(p_label), p_kind, v_secret_id, left(coalesce(p_preview, '••••'), 16)
  )
  returning id into v_row_id;

  return v_row_id;
end;
$$;

create or replace function public.revoke_client_secret(
  p_secret_id uuid,
  p_client_id uuid
)
returns boolean
language plpgsql
security definer
set search_path to 'public', 'vault'
as $$
declare
  v_vault_id uuid;
begin
  select vault_secret_id into v_vault_id
  from public.client_secrets
  where id = p_secret_id
    and client_id = p_client_id
    and revoked_at is null;

  if v_vault_id is null then
    return false;
  end if;

  delete from vault.secrets where id = v_vault_id;

  update public.client_secrets
  set revoked_at = now()
  where id = p_secret_id
    and client_id = p_client_id;

  return true;
end;
$$;

revoke all on function public.create_client_secret(uuid, text, text, text, text) from public;
revoke all on function public.revoke_client_secret(uuid, uuid) from public;
grant execute on function public.create_client_secret(uuid, text, text, text, text) to service_role;
grant execute on function public.revoke_client_secret(uuid, uuid) to service_role;

-- ---------------------------------------------------------------------------
-- Storage: client-assets
-- ---------------------------------------------------------------------------

insert into storage.buckets (id, name, public)
values ('client-assets', 'client-assets', true)
on conflict (id) do update
set name = excluded.name,
    public = excluded.public;

drop policy if exists "anon upload intake client-assets" on storage.objects;
create policy "anon upload intake client-assets"
  on storage.objects
  for insert
  to anon
  with check (
    bucket_id = 'client-assets'
    and (storage.foldername(name))[1] = 'intake'
    and lower(storage.extension(name)) = any (
      array['jpg', 'jpeg', 'png', 'webp', 'gif', 'heic', 'heif']
    )
  );

drop policy if exists "authenticated upload support client-assets" on storage.objects;
create policy "authenticated upload support client-assets"
  on storage.objects
  for insert
  to authenticated
  with check (
    bucket_id = 'client-assets'
    and (storage.foldername(name))[1] = 'support'
  );
