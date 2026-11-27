"""Supabase PostgREST tasks client. Ownership is enforced by database RLS."""

import httpx2 as httpx


class TaskApiError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class TasksApi:
    def __init__(self, project_url: str, anon_key: str):
        self.endpoint = f"{project_url.rstrip('/')}/rest/v1/tasks"
        self.anon_key = anon_key

    async def fetch_tasks(self, access_token: str) -> list[dict]:
        data = await self._request("GET", access_token, params={"select": "*"})
        if not isinstance(data, list):
            raise TaskApiError("Supabase returned an unexpected task response.")
        return data

    async def create_task(self, access_token: str, payload: dict) -> dict:
        data = await self._request("POST", access_token, payload=payload)
        return _first_record(data)

    async def update_task(self, access_token: str, task_id: str, payload: dict) -> dict:
        data = await self._request(
            "PATCH",
            access_token,
            payload=payload,
            params={"id": f"eq.{task_id}", "select": "*"},
        )
        return _first_record(data)

    async def delete_task(self, access_token: str, task_id: str) -> None:
        data = await self._request(
            "DELETE",
            access_token,
            params={"id": f"eq.{task_id}", "select": "id"},
        )
        if not isinstance(data, list) or not data:
            raise TaskApiError("Task not found, or it no longer belongs to this account.", 404)

    async def _request(
        self,
        method: str,
        access_token: str,
        *,
        payload: dict | None = None,
        params: dict | None = None,
    ):
        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.request(
                    method,
                    self.endpoint,
                    headers=headers,
                    params=params,
                    json=payload,
                )
        except httpx.HTTPError as error:
            raise TaskApiError(
                "Couldn't reach Supabase. Check your connection and try again."
            ) from error
        try:
            data = response.json() if response.content else []
        except ValueError:
            data = []
        if response.is_error:
            message = (
                data.get("message")
                or data.get("error_description")
                or data.get("hint")
                or "The task request failed. Check that the Phase 2 SQL migration is applied."
                if isinstance(data, dict)
                else "The task request failed. Check that the Phase 2 SQL migration is applied."
            )
            raise TaskApiError(_friendly_error(str(message), response.status_code), response.status_code)
        return data


def _first_record(data) -> dict:
    if not isinstance(data, list) or not data:
        raise TaskApiError("Supabase did not return the saved task.")
    if not isinstance(data[0], dict):
        raise TaskApiError("Supabase returned an unexpected task record.")
    return data[0]


def _friendly_error(message: str, status_code: int) -> str:
    lowered = message.lower()
    if status_code == 401:
        return "Your session needs refreshing. Please try again."
    if status_code == 403 or "row-level security" in lowered or "permission denied" in lowered:
        return "Supabase denied this task operation. Confirm the tasks table RLS migration is applied."
    if status_code == 404 or "does not exist" in lowered or "schema cache" in lowered:
        return "The tasks table is unavailable. Apply the Phase 2 migration in Supabase first."
    if "duplicate key" in lowered or "check constraint" in lowered or "violates" in lowered:
        return "The task values were rejected. Check the title, category, priority, status, and duration."
    return message[:220]
