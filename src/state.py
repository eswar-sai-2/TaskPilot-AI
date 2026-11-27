"""Shared authentication, task, preference, and assistant chat state."""

import json
import logging
import time
from datetime import date

import flet as ft

from config import SUPABASE_PROJECT_URL, SUPABASE_PUBLISHABLE_KEY
from models.task import Task, TaskDraft
from models.daily_plan import DailyPlan, SavedPlan
from services.ai_api import AIService, AIServiceError
from services.plans_api import PlansApi, PlansApiError
from services.supabase_auth import AuthService
from services.tasks_api import TaskApiError, TasksApi
from task_validation import task_payload

log = logging.getLogger(f"app.{__name__}")

SESSION_KEY = "taskpilot.auth_session"
THEME_MODE_KEY = "taskpilot.theme_mode"
ASSISTANT_HISTORY_KEY = "taskpilot.assistant_history"
MAX_ASSISTANT_HISTORY_MESSAGES = 100
MAX_ASSISTANT_MESSAGE_LENGTH = 8000


@ft.observable
class AppState:
    def __init__(self, preferences: ft.SharedPreferences, session_store):
        self._preferences = preferences
        self._session_store = session_store
        self._auth: AuthService | None = None
        self._tasks_api: TasksApi | None = None
        self._plans_api: PlansApi | None = None
        self._ai_api: AIService | None = None
        self.status = "loading"
        self.configured = False
        self.supabase_url = ""
        self.anon_key = ""
        self.authenticated = False
        self.email = ""
        self.full_name = ""
        self.recovery_email = ""
        self.notice = ""
        self.tasks: list[Task] = []
        self.tasks_status = "idle"
        self.tasks_error = ""
        self.theme_mode = ft.ThemeMode.DARK
        self.assistant_messages: list[dict[str, str]] = []
        self._assistant_history_user_id: str | None = None
        self.saved_plans: list[SavedPlan] = []
        self.current_plan: SavedPlan | None = None
        self.planner_status = "idle"
        self.planner_error = ""

    async def initialize(self) -> None:
        try:
            saved_theme_mode = await self._preferences.get(THEME_MODE_KEY)
        except Exception:
            log.warning("Could not load saved theme preference; using dark mode", exc_info=True)
        else:
            if saved_theme_mode in (ft.ThemeMode.LIGHT.value, ft.ThemeMode.DARK.value):
                self.theme_mode = ft.ThemeMode(saved_theme_mode)
            elif saved_theme_mode is not None:
                log.warning("Ignoring invalid saved theme preference")

        try:
            self.supabase_url = SUPABASE_PROJECT_URL.strip().rstrip("/")
            self.anon_key = SUPABASE_PUBLISHABLE_KEY.strip()
            self.configured = bool(self.supabase_url and self.anon_key)
            if self.configured:
                self._auth = AuthService(self.supabase_url, self.anon_key)
                self._tasks_api = TasksApi(self.supabase_url, self.anon_key)
                self._plans_api = PlansApi(self.supabase_url, self.anon_key)
                self._ai_api = AIService(self.supabase_url, self.anon_key)
                raw_session = await self._session_store.get(SESSION_KEY)
                if raw_session:
                    session = json.loads(raw_session)
                    refreshed = await self._auth.refresh(session.get("refresh_token", ""))
                    if not refreshed.get("user") and session.get("user"):
                        refreshed["user"] = session["user"]
                    await self._accept_session(refreshed)
        except Exception:
            # An expired/revoked token should lead to login, not a broken app.
            log.info("No reusable Supabase session; showing sign in")
            await self._clear_session()
        self.status = "ready"

    async def set_theme_mode(self, mode: ft.ThemeMode) -> None:
        if mode not in (ft.ThemeMode.LIGHT, ft.ThemeMode.DARK):
            raise ValueError("Choose either light mode or dark mode.")
        self.theme_mode = mode
        saved = await self._preferences.set(THEME_MODE_KEY, mode.value)
        if not saved:
            raise RuntimeError("The theme preference could not be saved.")

    async def login(self, email: str, password: str) -> None:
        result = await self._require_auth().login(email, password)
        await self._accept_session(result)

    async def signup(self, full_name: str, email: str, password: str) -> bool:
        result = await self._require_auth().signup(full_name, email, password)
        if result.get("access_token"):
            await self._accept_session(result)
            return True
        return False

    async def generate_ai_task(self, prompt: str, current_date: str | None = None) -> dict:
        request_date = current_date or date.today().isoformat()
        return await self._ai_request(
            lambda token: self._require_ai_api().extract_task(token, prompt, request_date)
        )

    async def ask_ai_assistant(
        self, prompt: str, history: list[dict], current_date: str | None = None
    ) -> str:
        request_date = current_date or date.today().isoformat()
        return await self._ai_request(
            lambda token: self._require_ai_api().assistant_reply(
                token, prompt, request_date, history
            )
        )

    async def generate_daily_plan(
        self,
        available_minutes: int | None = None,
        plan_date: str | None = None,
    ) -> DailyPlan:
        request_date = plan_date or date.today().isoformat()
        if available_minutes is not None and (
            isinstance(available_minutes, bool)
            or available_minutes < 15
            or available_minutes > 1440
        ):
            raise ValueError("Choose a valid available duration.")
        await self.load_tasks()
        if self.tasks_status == "error":
            raise RuntimeError(self.tasks_error or "Tasks could not be loaded.")
        result = await self._ai_request(
            lambda token: self._require_ai_api().generate_daily_plan(
                token,
                request_date,
                available_minutes,
            )
        )
        plan = DailyPlan.from_json(result)
        allowed_task_ids = {
            task.id
            for task in self.tasks
            if task.status != "completed"
        }
        for activity in plan.activities:
            if activity["activity_type"] == "Existing Task":
                if activity["task_id"] not in allowed_task_ids:
                    activity["activity_type"] = "Optional Activity"
                    activity["task_id"] = ""
        for recommendation in plan.top_priorities:
            if recommendation["task_id"] not in allowed_task_ids:
                recommendation["task_id"] = ""
        return plan

    async def load_saved_plans(self) -> list[SavedPlan]:
        if not self.authenticated:
            self.saved_plans = []
            return []
        self.planner_status = "loading"
        self.planner_error = ""
        try:
            rows = await self._plan_request(
                lambda token: self._require_plans_api().list_plans(token)
            )
            plans = [SavedPlan.from_json(row) for row in rows]
            self.saved_plans = plans
            today = date.today()
            self.current_plan = next(
                (plan for plan in plans if plan.plan_date == today),
                None,
            )
            self.planner_status = "ready"
            return plans
        except Exception as error:
            log.exception("Could not load saved daily plans")
            self.planner_error = str(error)
            self.planner_status = "error"
            return []

    async def save_daily_plan(
        self,
        plan: DailyPlan,
        plan_date: str | None = None,
    ) -> SavedPlan:
        request_date = plan_date or date.today().isoformat()
        payload = {
            "plan_date": request_date,
            "title": plan.title,
            "summary": plan.summary,
            "total_minutes": plan.total_minutes,
            "plan_data": plan.to_json(),
        }
        existing = await self._plan_request(
            lambda token: self._require_plans_api().get_plan(token, request_date)
        )
        row = (
            await self._plan_request(
                lambda token: self._require_plans_api().update_plan(
                    token,
                    existing["id"],
                    payload,
                )
            )
            if existing
            else await self._plan_request(
                lambda token: self._require_plans_api().create_plan(
                    token,
                    payload,
                )
            )
        )
        saved = SavedPlan.from_json(row)
        self.saved_plans = [
            saved if item.id == saved.id else item
            for item in self.saved_plans
        ]
        if saved not in self.saved_plans:
            self.saved_plans = [saved, *self.saved_plans]
        if saved.plan_date == date.today():
            self.current_plan = saved
        self.planner_status = "ready"
        self.planner_error = ""
        return saved

    async def delete_saved_plan(self, plan_id: str) -> None:
        await self._plan_request(
            lambda token: self._require_plans_api().delete_plan(token, plan_id)
        )
        self.saved_plans = [
            plan for plan in self.saved_plans if plan.id != plan_id
        ]
        if self.current_plan and self.current_plan.id == plan_id:
            self.current_plan = None

    async def toggle_plan_activity(
        self,
        plan: SavedPlan,
        activity_index: int,
    ) -> SavedPlan:
        if activity_index < 0 or activity_index >= len(plan.plan_data.activities):
            raise ValueError("The planned activity is no longer available.")
        plan_data = plan.plan_data.to_json()
        activities = plan_data["activities"]
        activity = activities[activity_index]
        completed = not bool(activity.get("completed"))

        task_id = activity.get("task_id") if activity["activity_type"] == "Existing Task" else ""
        if task_id:
            await self.set_task_status(
                task_id,
                "completed" if completed else "pending",
            )
        activity["completed"] = completed
        updated = DailyPlan.from_json(plan_data)
        row = await self._plan_request(
            lambda token: self._require_plans_api().update_plan(
                token,
                plan.id,
                {
                    "plan_data": updated.to_json(),
                    "summary": updated.summary,
                    "total_minutes": updated.total_minutes,
                },
            )
        )
        saved = SavedPlan.from_json(row)
        self.saved_plans = [
            saved if item.id == saved.id else item
            for item in self.saved_plans
        ]
        if self.current_plan and self.current_plan.id == saved.id:
            self.current_plan = saved
        return saved

    async def save_assistant_history(
        self, messages: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        user_id = self._assistant_history_user_id
        if not self.authenticated or not user_id:
            raise RuntimeError("Sign in again before saving chat history.")
        clean_messages = _normalize_assistant_messages(messages)
        saved = await self._session_store.set(
            _assistant_history_key(user_id),
            json.dumps(clean_messages, ensure_ascii=False),
        )
        if saved is False:
            raise RuntimeError("Chat history could not be saved on this device.")
        self.assistant_messages = clean_messages
        return clean_messages

    async def clear_assistant_history(self) -> None:
        user_id = self._assistant_history_user_id
        if user_id:
            key = _assistant_history_key(user_id)
            removed = await self._session_store.remove(key)
            if removed is False and await self._session_store.get(key) is not None:
                raise RuntimeError("Saved chat history could not be cleared.")
        self.assistant_messages = []

    async def load_tasks(self) -> None:
        if not self.authenticated:
            self.tasks_status = "idle"
            return
        if self.tasks_status == "loading":
            return
        self.tasks_status = "loading"
        self.tasks_error = ""
        try:
            rows = await self._task_request(lambda token: self._require_tasks_api().fetch_tasks(token))
            self.tasks = [Task.from_json(row) for row in rows]
            self.tasks_status = "ready"
        except Exception as error:
            log.exception("Could not load user's tasks")
            self.tasks_error = str(error)
            self.tasks_status = "error"

    async def create_task(self, draft: TaskDraft) -> Task:
        payload = task_payload(draft)
        row = await self._task_request(
            lambda token: self._require_tasks_api().create_task(token, payload)
        )
        task = Task.from_json(row)
        self.tasks = [task, *self.tasks]
        self.tasks_status = "ready"
        return task

    async def update_task(self, task_id: str, draft: TaskDraft) -> Task:
        payload = task_payload(draft)
        row = await self._task_request(
            lambda token: self._require_tasks_api().update_task(token, task_id, payload)
        )
        task = Task.from_json(row)
        self.tasks = [task if item.id == task_id else item for item in self.tasks]
        return task

    async def set_task_status(self, task_id: str, status: str) -> Task:
        if status not in ("pending", "in_progress", "completed"):
            raise ValueError("Choose a valid task status.")
        row = await self._task_request(
            lambda token: self._require_tasks_api().update_task(
                token, task_id, {"status": status}
            )
        )
        task = Task.from_json(row)
        self.tasks = [task if item.id == task_id else item for item in self.tasks]
        return task

    async def complete_task(self, task_id: str) -> Task:
        return await self.set_task_status(task_id, "completed")

    async def reopen_task(self, task_id: str) -> Task:
        return await self.set_task_status(task_id, "pending")

    async def delete_task(self, task_id: str) -> None:
        await self._task_request(
            lambda token: self._require_tasks_api().delete_task(token, task_id)
        )
        self.tasks = [item for item in self.tasks if item.id != task_id]

    async def request_password_reset(self, email: str) -> None:
        await self._require_auth().request_password_reset(email)
        self.recovery_email = email.strip()

    async def reset_password(self, email: str, token: str, password: str) -> None:
        result = await self._require_auth().reset_password(email, token, password)
        if result.get("access_token"):
            await self._accept_session(result)
        else:
            self.notice = "Password updated. Sign in with your new password."

    async def logout(self) -> None:
        session = await self._read_session()
        if self._auth and session and session.get("access_token"):
            try:
                await self._auth.logout(session["access_token"])
            except Exception:
                log.info("Remote logout could not complete; clearing local session")
        await self._clear_session()
        self.authenticated = False
        self.email = ""
        self.notice = "You have been signed out."

    def _require_auth(self) -> AuthService:
        if not self._auth:
            raise RuntimeError("Connect a Supabase project before signing in.")
        return self._auth

    def _require_tasks_api(self) -> TasksApi:
        if not self._tasks_api:
            raise RuntimeError("Connect a Supabase project before loading tasks.")
        return self._tasks_api

    def _require_plans_api(self) -> PlansApi:
        if not self._plans_api:
            raise RuntimeError("Connect a Supabase project before loading plans.")
        return self._plans_api

    def _require_ai_api(self) -> AIService:
        if not self._ai_api:
            raise RuntimeError("Connect a Supabase project before using AI features.")
        return self._ai_api

    async def get_access_token(self, force_refresh: bool = False) -> str:
        session = await self._read_session()
        if not session or not session.get("refresh_token"):
            await self._clear_session()
            raise RuntimeError("Your session expired. Please sign in again.")
        expires_at = session.get("expires_at")
        if not force_refresh and session.get("access_token"):
            if not expires_at or float(expires_at) > time.time() + 45:
                return session["access_token"]
        try:
            refreshed = await self._require_auth().refresh(session["refresh_token"])
        except Exception as error:
            if force_refresh and "couldn't reach supabase" not in str(error).lower():
                await self._clear_session()
                raise RuntimeError("Your session expired. Please sign in again.") from error
            raise
        if not refreshed.get("user") and session.get("user"):
            refreshed["user"] = session["user"]
        await self._accept_session(refreshed)
        return refreshed["access_token"]

    async def _task_request(self, request):
        token = await self.get_access_token()
        try:
            return await request(token)
        except TaskApiError as error:
            if error.status_code != 401:
                raise
            token = await self.get_access_token(force_refresh=True)
            return await request(token)

    async def _ai_request(self, request):
        token = await self.get_access_token()
        try:
            return await request(token)
        except AIServiceError as error:
            if error.status_code != 401:
                raise
            token = await self.get_access_token(force_refresh=True)
            return await request(token)

    async def _plan_request(self, request):
        token = await self.get_access_token()
        try:
            return await request(token)
        except PlansApiError as error:
            if error.status_code != 401:
                raise
            token = await self.get_access_token(force_refresh=True)
            return await request(token)

    async def _read_session(self) -> dict | None:
        raw = await self._session_store.get(SESSION_KEY)
        return json.loads(raw) if raw else None

    async def _accept_session(self, session: dict) -> None:
        user = session.get("user") or {}
        if not session.get("access_token"):
            raise RuntimeError("Supabase did not return a valid session.")
        previous = await self._read_session()
        previous_user = (previous or {}).get("user") or {}
        user_id = user.get("id")
        load_assistant_history = self._assistant_history_user_id != user_id
        if previous_user.get("id") and user_id and previous_user["id"] != user_id:
            self.tasks = []
            self.tasks_status = "idle"
            self.tasks_error = ""
            self.saved_plans = []
            self.current_plan = None
            self.planner_status = "idle"
            self.planner_error = ""
        if load_assistant_history:
            self.assistant_messages = []
            self._assistant_history_user_id = None
            self.saved_plans = []
            self.current_plan = None
            self.planner_status = "idle"
            self.planner_error = ""
        await self._session_store.set(SESSION_KEY, json.dumps(session))
        self.authenticated = True
        self.email = user.get("email", "")
        metadata = user.get("user_metadata") or {}
        self.full_name = str(metadata.get("full_name") or "").strip()
        self.notice = ""
        if load_assistant_history and isinstance(user_id, str) and user_id:
            await self._load_assistant_history(user_id)

    async def _clear_session(self) -> None:
        try:
            await self._session_store.remove(SESSION_KEY)
        except Exception:
            log.exception("Could not clear stored auth session")
        self.authenticated = False
        self.email = ""
        self.full_name = ""
        self.tasks = []
        self.tasks_status = "idle"
        self.tasks_error = ""
        self.assistant_messages = []
        self._assistant_history_user_id = None

    async def _load_assistant_history(self, user_id: str) -> None:
        self._assistant_history_user_id = user_id
        try:
            raw = await self._session_store.get(_assistant_history_key(user_id))
        except Exception:
            log.warning("Could not load saved assistant chat history", exc_info=True)
            self.assistant_messages = []
            return
        if not raw:
            self.assistant_messages = []
            return
        try:
            self.assistant_messages = _normalize_assistant_messages(json.loads(raw))
        except (json.JSONDecodeError, TypeError, ValueError):
            log.warning("Ignoring invalid saved assistant chat history")
            self.assistant_messages = []


def _assistant_history_key(user_id: str) -> str:
    return f"{ASSISTANT_HISTORY_KEY}.{user_id}"


def _normalize_assistant_messages(messages: object) -> list[dict[str, str]]:
    if not isinstance(messages, list):
        raise ValueError("Chat history must be a list of messages.")
    normalized = []
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("Chat history contains an invalid message.")
        role = message.get("role")
        text = message.get("text")
        if (
            role not in ("user", "assistant")
            or not isinstance(text, str)
            or not text.strip()
            or len(text) > MAX_ASSISTANT_MESSAGE_LENGTH
        ):
            raise ValueError("Chat history contains an invalid message.")
        normalized.append({"role": role, "text": text})
    return normalized[-MAX_ASSISTANT_HISTORY_MESSAGES:]


StateContext = ft.create_context(None)
