# TaskPilot AI server-side Gemini integration

The Supabase Edge Function source lives at `supabase/functions/taskpilot-ai/index.ts`; the source file is not deployed merely by being present in this repository. It is the only code that calls the Gemini REST API and reads `GEMINI_API_KEY`; the Python/Flet client contains only the public Supabase project URL/key and the signed-in user's access token.

## Request security

- `supabase/config.toml` sets `verify_jwt = true` for the function gateway.
- The function independently verifies the supplied bearer token with Supabase Auth `/auth/v1/user`; no client-supplied user id is accepted.
- Assistant task context is fetched using the same bearer token and the public anon/publishable key, so the Phase 2 `tasks` RLS policies restrict rows to that user. It does not use the service-role key.
- Task extraction output is checked for required fields, allowed category/priority, valid calendar dates, and duration bounds before returning to the client.
- Task suggestions are never written by the function. The user edits and confirms a draft; only then does the existing Python task service write it to PostgREST under RLS.
- The `generate_plan` action loads only the authenticated user's unfinished tasks and returns a validated schedule. The function never creates, completes, or deletes tasks.
- Assistant requests are advisory only; prompts prohibit task mutation claims. Chat is persisted per authenticated account in the existing local secure store (browser preview uses preferences), never in Supabase.

## Deploy

1. Apply `supabase/migrations/202611260001_create_tasks.sql` to the Supabase project.
2. Add `GEMINI_API_KEY` in Supabase Dashboard → Edge Functions → Secrets. The function reads it from `Deno.env`; `.env.example` keeps the server-only variable blank. Do not add a real value to client files, APK settings, or Git. Real `.env` files are ignored by `.gitignore`.
3. Install/authenticate the Supabase CLI for the project and deploy from the repository root:

   ```bash
   supabase functions deploy taskpilot-ai --project-ref <YOUR_PROJECT_REF>
   ```

4. Keep `supabase/config.toml` in place so the function requires a valid Supabase JWT.

The function uses Google's stable `gemini-3.5-flash-lite` model and the Gemini `generateContent` endpoint. It distinguishes Gemini rate limits, temporary network/service failures, invalid responses, and server-side key configuration errors. The function also uses the Supabase-provided `SUPABASE_URL` and `SUPABASE_ANON_KEY` (with a publishable-key environment fallback where available). No service-role secret is required. If `GEMINI_API_KEY` is not configured, the function returns `ai_not_configured`; the app displays setup guidance and its non-AI functionality remains available.

## Deploy from Flet Studio without downloading the project

Flet Studio cannot run the Supabase CLI or deploy Edge Functions directly. If the project is connected through **Manage → GitHub**, use the included `.github/workflows/deploy-taskpilot-ai.yml` workflow to deploy this function from GitHub Actions; it does not build or modify the Flet app.

First, in the Supabase dashboard, open **Edge Functions → Secrets** and add `GEMINI_API_KEY`. The GitHub workflow does not need the Gemini key and never transfers it.

In the GitHub repository's **Settings → Secrets and variables → Actions**, add:

- Secret `SUPABASE_ACCESS_TOKEN`: a Supabase personal access token authorized to deploy to the project.
- Variable `SUPABASE_PROJECT_REF`: the project's reference from Supabase Project Settings → General.

Then open **Actions → Deploy TaskPilot AI Edge Function → Run workflow**. The workflow deploys `taskpilot-ai` source only. Check the run result and the function in Supabase Dashboard → Edge Functions. It deploys no Flet APK and does not run database migrations or set function secrets.

No function deployment or live Gemini request has been verified from this repository workspace. Check Edge Function logs after deployment.
