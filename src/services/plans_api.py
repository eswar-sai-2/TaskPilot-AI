"""Supabase PostgREST client for user-owned daily plans."""

import httpx2 as httpx


class PlansApiError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class PlansApi:
    def __init__(self, project_url: str, anon_key: str):
        self.endpoint = f"{project_url.rstrip('/')}/rest/v1/daily_plans"
        self.anon_key = anon_key

    async def list_plans(self, access_token: str) -> list[dict]:
        data = await self._request(
            "GET",
            access_token,
            params={
                "select": "id,plan_date,title,summary,total_minutes,plan_data,created_at",
                "order": "plan_date.desc,created_at.desc",
                "limit": "100",
            },
        )
        return data if isinstance(data, list) else []

    async def get_plan(self, access_token: str, plan_date: str) -> dict | None:
        data = await self._request(
            "GET",
            access_token,
            params={
                "select": "id,plan_date,title,summary,total_minutes,plan_data,created_at",
                "plan_date": f"eq.{plan_date}",
                "order": "created_at.desc",
                "limit": "1",
            },
        )
        return data[0] if isinstance(data, list) and data else None

    async def create_plan(self, access_token: str, payload: dict) -> dict:
        data = await self._request(
            "POST",
            access_token,
            payload=payload,
            params={"select": "id,plan_date,title,summary,total_minutes,plan_data,created_at"},
        )
        return _first_record(data)

    async def update_plan(self, access_token: str, plan_id: str, payload: dict) -> dict:
        data = await self._request(
            "PATCH",
            access_token,
            payload=payload,
            params={
                "id": f"eq.{plan_id}",
                "select": "id,plan_date,title,summary,total_minutes,plan_data,created_at",
            },
        )
        return _first_record(data)

    async def delete_plan(self, access_token: str, plan_id: str) -> None:
        data = await self._request(
            "DELETE",
            access_token,
            payload=None,
            params={"id": f"eq.{plan_id}", "select": "id"},
        )
        if not isinstance(data, list) or not data:
            raise PlansApiError(
                "Plan not found, or it no longer belongs to this account.",
                404,
            )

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
            raise PlansApiError(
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
                or "The saved plan request failed."
                if isinstance(data, dict)
                else "The saved plan request failed."
            )
            raise PlansApiError(_friendly_error(str(message), response.status_code), response.status_code)
        return data


def _first_record(data) -> dict:
    if not isinstance(data, list) or not data:
        raise PlansApiError("Supabase did not return the saved plan.")
    if not isinstance(data[0], dict):
        raise PlansApiError("Supabase returned an unexpected plan record.")
    return data[0]


def _friendly_error(message: str, status_code: int) -> str:
    lowered = message.lower()
    if status_code == 401:
        return "Your session needs refreshing. Please try again."
    if status_code == 403 or "row-level security" in lowered or "permission denied" in lowered:
        return "Supabase denied this plan operation. Confirm the daily_plans migration and RLS policies."
    if status_code == 404 or "does not exist" in lowered or "schema cache" in lowered:
        return "The daily_plans table is unavailable. Apply the Phase 4 migration in Supabase first."
    if "duplicate key" in lowered or "unique" in lowered:
        return "A plan already exists for this date. Refresh it or open the saved plan."
    return message[:220]
