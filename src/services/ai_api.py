"""Authenticated client for the Supabase TaskPilot AI Edge Function."""

import httpx2 as httpx


class AIServiceError(Exception):
    def __init__(self, message: str, status_code: int | None = None, code: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class AIService:
    def __init__(self, project_url: str, anon_key: str):
        self.endpoint = f"{project_url.rstrip('/')}/functions/v1/taskpilot-ai"
        self.anon_key = anon_key

    async def extract_task(self, access_token: str, prompt: str, current_date: str) -> dict:
        data = await self._request(
            access_token,
            {"action": "extract_task", "prompt": prompt, "current_date": current_date},
        )
        task = data.get("task")
        if not isinstance(task, dict):
            raise AIServiceError("The AI response did not contain task details.")
        return task

    async def assistant_reply(
        self, access_token: str, prompt: str, current_date: str, history: list[dict]
    ) -> str:
        data = await self._request(
            access_token,
            {
                "action": "assistant",
                "prompt": prompt,
                "current_date": current_date,
                "history": history,
            },
        )
        reply = data.get("reply")
        if not isinstance(reply, str) or not reply.strip():
            raise AIServiceError("The AI returned an empty response. Please try again.")
        return reply.strip()

    async def generate_daily_plan(
        self,
        access_token: str,
        current_date: str,
        available_minutes: int | None,
    ) -> dict:
        data = await self._request(
            access_token,
            {
                "action": "generate_plan",
                "prompt": "Generate a realistic personalized plan for today.",
                "current_date": current_date,
                "available_minutes": available_minutes,
            },
        )
        plan = data.get("plan")
        if not isinstance(plan, dict):
            raise AIServiceError("The AI response did not contain a daily plan.")
        return plan

    async def _request(self, access_token: str, payload: dict) -> dict:
        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                response = await client.post(self.endpoint, headers=headers, json=payload)
        except httpx.HTTPError as error:
            raise AIServiceError(
                "Couldn't reach the AI service. Check your connection and try again."
            ) from error

        try:
            body = response.json()
        except (ValueError, TypeError):
            body = {}
        if response.is_error:
            code = body.get("error", "") if isinstance(body, dict) else ""
            message = body.get("message", "") if isinstance(body, dict) else ""
            if not isinstance(code, str):
                code = ""
            if not isinstance(message, str):
                message = ""
            raise AIServiceError(_friendly_error(response.status_code, code, message), response.status_code, code)
        if not isinstance(body, dict):
            raise AIServiceError("The AI service returned an unexpected response.")
        return body


def _friendly_error(status: int, code: str, message: str) -> str:
    if status == 401 or code == "unauthorized":
        return "Your session expired. Sign in again, then retry your AI request."
    if code == "ai_not_configured":
        return "Gemini isn't configured yet. Set GEMINI_API_KEY in Supabase Edge Function secrets and deploy taskpilot-ai."
    if code == "task_context_unavailable":
        return "Your task context couldn't be loaded. Check that the Phase 2 tasks migration is applied, then retry."
    if code == "gemini_rate_limited" or status == 429:
        return "Gemini is rate-limited right now. Wait a moment, then try again."
    if code == "gemini_unavailable":
        return "Gemini is temporarily unavailable. Please try again shortly."
    if code == "gemini_invalid_response":
        return "Gemini returned a response TaskPilot couldn't use. Please rephrase and try again."
    if code == "gemini_configuration_error":
        return "Gemini couldn't authenticate this request. Check the Edge Function's Gemini configuration."
    if status == 404:
        return "The TaskPilot AI Edge Function isn't deployed. Follow the Supabase deployment steps in README.md."
    if status >= 500:
        return message or "Gemini couldn't complete this request. Check the Edge Function logs and try again."
    return message or "The AI request was rejected. Check your input and try again."
