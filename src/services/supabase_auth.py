"""Supabase Auth REST client. The app uses only the public anon/publishable key."""

import httpx2 as httpx


class AuthError(Exception):
    """A safe, user-facing Supabase authentication error."""


class AuthService:
    def __init__(self, project_url: str, anon_key: str):
        self.base_url = project_url.rstrip("/")
        self.anon_key = anon_key

    async def login(self, email: str, password: str) -> dict:
        return await self._request(
            "POST", "/token?grant_type=password", {"email": email, "password": password}
        )

    async def signup(self, full_name: str, email: str, password: str) -> dict:
        return await self._request(
            "POST",
            "/signup",
            {
                "email": email,
                "password": password,
                "data": {"full_name": full_name.strip()},
            },
        )

    async def refresh(self, refresh_token: str) -> dict:
        if not refresh_token:
            raise AuthError("Your session expired. Please sign in again.")
        return await self._request(
            "POST", "/token?grant_type=refresh_token", {"refresh_token": refresh_token}
        )

    async def logout(self, access_token: str) -> None:
        await self._request("POST", "/logout", {}, access_token=access_token)

    async def request_password_reset(self, email: str) -> None:
        await self._request("POST", "/recover", {"email": email})

    async def reset_password(self, email: str, token: str, password: str) -> dict:
        session = await self._request(
            "POST",
            "/verify",
            {"email": email, "token": token, "type": "recovery"},
        )
        access_token = session.get("access_token")
        if not access_token:
            raise AuthError("The recovery code was not accepted. Request a new one.")
        await self._request(
            "PUT", "/user", {"password": password}, access_token=access_token
        )
        return session

    async def _request(
        self, method: str, endpoint: str, payload: dict, access_token: str | None = None
    ) -> dict:
        headers = {"apikey": self.anon_key, "Content-Type": "application/json"}
        headers["Authorization"] = f"Bearer {access_token or self.anon_key}"
        url = f"{self.base_url}/auth/v1{endpoint}"
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.request(method, url, headers=headers, json=payload)
        except httpx.HTTPError as error:
            raise AuthError(
                "Couldn't reach Supabase. Check your internet connection and project URL."
            ) from error
        try:
            data = response.json() if response.content else {}
        except ValueError:
            data = {}
        if response.is_error:
            message = (
                data.get("msg")
                or data.get("message")
                or data.get("error_description")
                or data.get("error")
                or "Authentication request failed."
            )
            raise AuthError(_friendly_message(str(message), response.status_code))
        return data if isinstance(data, dict) else {}


def _friendly_message(message: str, status: int) -> str:
    lowered = message.lower()
    if "invalid login credentials" in lowered:
        return "Email or password is incorrect."
    if "already registered" in lowered or "already been registered" in lowered:
        return "An account with this email already exists."
    if "password should be" in lowered or "at least" in lowered and "character" in lowered:
        return "Choose a stronger password (at least 8 characters)."
    if "email not confirmed" in lowered:
        return "Confirm your email from the link we sent before signing in."
    if "rate limit" in lowered or status == 429:
        return "Too many attempts. Wait a little, then try again."
    if status in (400, 422) and "token" in lowered:
        return "That recovery code is invalid or expired. Request a new one."
    return message[:180]
