# Supabase migrations

`202611260001_create_tasks.sql` initializes the Phase 2 task table, constraints, indexes, updated-at trigger, and per-user RLS policies. The file is source code only; it has **not** been deployed by this project editor.

`202611270002_create_daily_plans.sql` initializes the Phase 4 daily plan table, indexes, updated-at trigger, and per-user RLS policies. It is also source code only and has not been deployed.

Apply it to your own Supabase project using the SQL Editor (paste the complete migration and run it) or your normal Supabase CLI migration workflow. Then sign in to TaskPilot and test creating a task. Never store or expose a service-role key in the client app.
