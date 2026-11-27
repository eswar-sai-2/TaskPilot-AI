-- TaskPilot AI Phase 2: authenticated, user-owned tasks.
-- Apply through the Supabase SQL Editor or Supabase CLI. This file only defines
-- the migration; it does not deploy itself.

create extension if not exists pgcrypto;

create table if not exists public.tasks (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid()
        references auth.users (id) on delete cascade,
    title text not null check (char_length(btrim(title)) between 1 and 200),
    description text not null default '' check (char_length(description) <= 4000),
    category text not null default 'personal'
        check (category in ('study', 'work', 'personal', 'projects', 'health', 'other')),
    priority text not null default 'medium'
        check (priority in ('high', 'medium', 'low')),
    status text not null default 'pending'
        check (status in ('pending', 'in_progress', 'completed')),
    due_date date,
    due_time time,
    estimated_duration integer not null default 30
        check (estimated_duration between 1 and 1440),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint tasks_time_requires_date check (due_time is null or due_date is not null)
);

create index if not exists tasks_user_due_date_idx
    on public.tasks (user_id, due_date);
create index if not exists tasks_user_status_idx
    on public.tasks (user_id, status);
create index if not exists tasks_user_created_at_idx
    on public.tasks (user_id, created_at desc);
create index if not exists tasks_user_priority_idx
    on public.tasks (user_id, priority);

create or replace function public.set_task_updated_at()
returns trigger
language plpgsql
set search_path = public
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists tasks_set_updated_at on public.tasks;
create trigger tasks_set_updated_at
before update on public.tasks
for each row execute function public.set_task_updated_at();

alter table public.tasks enable row level security;

revoke all on table public.tasks from anon;
grant select, insert, update, delete on public.tasks to authenticated;

drop policy if exists "Users can read their own tasks" on public.tasks;
drop policy if exists "Users can create their own tasks" on public.tasks;
drop policy if exists "Users can update their own tasks" on public.tasks;
drop policy if exists "Users can delete their own tasks" on public.tasks;

create policy "Users can read their own tasks"
    on public.tasks for select to authenticated
    using (auth.uid() = user_id);

create policy "Users can create their own tasks"
    on public.tasks for insert to authenticated
    with check (auth.uid() = user_id);

create policy "Users can update their own tasks"
    on public.tasks for update to authenticated
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "Users can delete their own tasks"
    on public.tasks for delete to authenticated
    using (auth.uid() = user_id);
