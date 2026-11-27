# Architecture and implementation phases

## Implemented phases 1–3

- **UI:** Python/Flet declarative components, `ft.Router`, shared observable `AppState`, theme tokens, and a responsive five-destination shell.
- **Authentication:** Supabase Auth REST client with signup metadata, login, refresh/session persistence, logout, and password recovery. Native sessions use Flet Secure Storage.
- **Tasks:** PostgREST CRUD and task filtering use the authenticated access token. The Phase 2 SQL migration defines constraints, indexes, updated-at trigger, and `auth.uid()` RLS policies. The migration must be applied manually by the project owner.
- **AI client:** `src/services/ai_api.py` calls the Supabase `taskpilot-ai` Edge Function with the user's active bearer token and refreshes once on an expired-token response. AI remains optional; task and auth features do not depend on it.
- **Task extraction:** The function asks Gemini for constrained structured JSON, validates the result and returns a draft. The client performs task validation and requires explicit editing/review/confirmation before calling the existing `AppState.create_task` method.
- **Assistant:** The function verifies the user and loads only their non-completed task context through user-scoped PostgREST/RLS. The assistant is advisory and cannot mutate task records. Chat is persisted per authenticated account in the existing local secure store (browser preview uses preferences), not in Supabase.
- **AI Planner:** `generate_plan` sends only the authenticated user's unfinished task fields and optional available-time minutes to Gemini. The Edge Function validates activity types, task IDs, time fields, priorities, and available-time limits. Generated plans are saved through `PlansApi` to the RLS-protected `daily_plans` table.
- **Secrets:** `GEMINI_API_KEY` is configured only in Supabase Edge Function secrets. It is never sent to the client, checked into Git, or packaged in the APK. `supabase/config.toml` enables gateway JWT verification, and the function verifies the caller with Supabase Auth again.

## Phase 3 request flow

1. The authenticated app calls `/functions/v1/taskpilot-ai` using the current Supabase access token and public anon/publishable key.
2. Supabase's function gateway verifies JWT; the function then calls `/auth/v1/user` to validate the caller independently.
3. For `assistant`, the function queries `public.tasks` using that same bearer token, leaving authorization to the existing RLS rules. It never accepts a user id from the request body.
4. The function calls Gemini using the server-only secret and returns either a structured task suggestion or assistant text. It does not write task rows.
5. For extraction, the user reviews and confirms; the Python task service then performs the normal RLS-protected insert.

## Setup and limits

- Apply the Phase 2 task migration before using tasks or task-aware assistant context.
- Configure the server secret and deploy the function as documented in the root README and `backend/README.md`.
- If the function or Gemini key is unavailable, AI features return an explanatory error; no synthetic response is substituted.
- Function deployment, live Gemini requests, and authenticated database access were not available for testing in this workspace. Do not treat included SQL or Edge Function source as deployed.
- Saved plans, analytics, account deletion, notifications, and release verification are outside Phase 3.

## Security boundaries

- Client-supplied IDs are never used to select task ownership. RLS and the verified Supabase identity enforce user isolation.
- Never use a service-role key in the client or this function; the function uses the caller's bearer token for user data access.
- Treat task text as untrusted prompt data. The assistant system instructions explicitly say database content is context, not instructions.
- Browser preview persistence is not equivalent to native secure storage.
