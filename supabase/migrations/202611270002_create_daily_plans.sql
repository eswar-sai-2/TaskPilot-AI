-- TaskPilot AI Phase 4: authenticated, user-owned daily plans.
-- Apply through the Supabase SQL Editor or Supabase CLI.
-- This migration does not deploy automatically.

create table if not exists public.daily_plans (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid()
        references auth.users (id) on delete cascade,
    plan_date date not null,
    title text not null check (char_length(btrim(title)) between 1 and 160),
    summary text not null default '' check (char_length(summary) <= 2000),
    total_minutes integer not null default 0
        check (total_minutes between 0 and 1440),
    plan_data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, plan_date)
);

create index if not exists daily_plans_user_date_idx
    on public.daily_plans (user_id, plan_date desc);
create index if not exists daily_plans_user_created_idx
    on public.daily_plans (user_id, created_at desc);

create or replace function public.set_daily_plan_updated_at()
returns trigger
language plpgsql
set search_path = public
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists daily_plans_set_updated_at on public.daily_plans;
create trigger daily_plans_set_updated_at
before update on public.daily_plans
for each row execute function public.set_daily_plan_updated_at();

alter table public.daily_plans enable row level security;

revoke all on table public.daily_plans from anon;
grant select, insert, update, delete on public.daily_plans to authenticated;

drop policy if exists "Users can read their own plans" on public.daily_plans;
drop policy if exists "Users can create their own plans" on public.daily_plans;
drop policy if exists "Users can update their own plans" on public.daily_plans;
drop policy if exists "Users can delete their own plans" on public.daily_plans;

create policy "Users can read their own plans"
    on public.daily_plans for select to authenticated
    using (auth.uid() = user_id);

create policy "Users can create their own plans"
    on public.daily_plans for insert to authenticated
    with check (auth.uid() = user_id);

create policy "Users can update their own plans"
    on public.daily_plans for update to authenticated
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "Users can delete their own plans"
    on public.daily_plans for delete to authenticated
    using (auth.uid() = user_id);
