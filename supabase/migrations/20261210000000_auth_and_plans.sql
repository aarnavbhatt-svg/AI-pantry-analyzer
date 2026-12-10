-- NutriCraft account profiles and per-user saved plans.
-- Run this migration in a Supabase project before enabling account UI.

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text not null,
  created_at timestamptz not null default now(),
  constraint profiles_username_format check (username ~ '^[A-Za-z0-9_]{3,24}$')
);

create unique index if not exists profiles_username_lower_idx
  on public.profiles (lower(username));

create table if not exists public.plans (
  id text not null,
  user_id uuid not null references auth.users(id) on delete cascade,
  payload jsonb not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint plans_id_length check (char_length(id) between 1 and 100),
  constraint plans_payload_object check (jsonb_typeof(payload) = 'object'),
  primary key (user_id, id)
);

create index if not exists plans_user_created_idx
  on public.plans (user_id, created_at desc);

alter table public.profiles enable row level security;
alter table public.plans enable row level security;

drop policy if exists "Users can read their profile" on public.profiles;
create policy "Users can read their profile"
  on public.profiles for select
  to authenticated
  using ((select auth.uid()) = id);

drop policy if exists "Users can update their profile" on public.profiles;
create policy "Users can update their profile"
  on public.profiles for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

drop policy if exists "Users can read their plans" on public.plans;
create policy "Users can read their plans"
  on public.plans for select
  to authenticated
  using ((select auth.uid()) = user_id);

drop policy if exists "Users can create their plans" on public.plans;
create policy "Users can create their plans"
  on public.plans for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can update their plans" on public.plans;
create policy "Users can update their plans"
  on public.plans for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Users can delete their plans" on public.plans;
create policy "Users can delete their plans"
  on public.plans for delete
  to authenticated
  using ((select auth.uid()) = user_id);

create or replace function public.is_username_available(candidate text)
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select candidate ~ '^[A-Za-z0-9_]{3,24}$'
    and not exists (
      select 1 from public.profiles where lower(username) = lower(candidate)
    );
$$;

revoke all on function public.is_username_available(text) from public;
grant execute on function public.is_username_available(text) to anon, authenticated;

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
  requested_username text;
begin
  requested_username := new.raw_user_meta_data ->> 'username';
  if requested_username is null or requested_username !~ '^[A-Za-z0-9_]{3,24}$' then
    requested_username := 'cook_' || substr(replace(new.id::text, '-', ''), 1, 8);
  end if;

  insert into public.profiles (id, username)
  values (new.id, requested_username);
  return new;
exception
  when unique_violation then
    insert into public.profiles (id, username)
    values (new.id, 'cook_' || substr(replace(new.id::text, '-', ''), 1, 8));
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

create or replace function public.touch_plan_updated_at()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists plans_touch_updated_at on public.plans;
create trigger plans_touch_updated_at
  before update on public.plans
  for each row execute procedure public.touch_plan_updated_at();

grant select, update on public.profiles to authenticated;
grant select, insert, update, delete on public.plans to authenticated;

