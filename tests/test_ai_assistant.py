import unittest
from unittest.mock import patch

from services.ai_api import AIService, AIServiceError, httpx
from state import ASSISTANT_HISTORY_KEY, AppState


class MemoryStore:
    def __init__(self):
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value):
        self.values[key] = value

    async def remove(self, key):
        self.values.pop(key, None)


def _session(user_id):
    return {
        "access_token": "local-test-token",
        "refresh_token": "local-test-refresh",
        "user": {"id": user_id, "email": "not-sent@example.test"},
    }


class AssistantHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_restores_for_its_account_and_can_be_cleared(self):
        store = MemoryStore()
        state = AppState(store, store)
        await state._accept_session(_session("user-a"))
        await state.save_assistant_history(
            [
                {"role": "user", "text": "Help me plan my study week."},
                {"role": "assistant", "text": "Start with your nearest deadline."},
            ]
        )

        reopened = AppState(store, store)
        await reopened._accept_session(_session("user-a"))
        self.assertEqual(reopened.assistant_messages, state.assistant_messages)

        await reopened.clear_assistant_history()
        self.assertEqual(reopened.assistant_messages, [])
        self.assertNotIn(f"{ASSISTANT_HISTORY_KEY}.user-a", store.values)

    async def test_history_is_not_shared_between_accounts(self):
        store = MemoryStore()
        state = AppState(store, store)
        await state._accept_session(_session("user-a"))
        await state.save_assistant_history(
            [{"role": "user", "text": "Private conversation for user A."}]
        )

        other_user = AppState(store, store)
        await other_user._accept_session(_session("user-b"))
        self.assertEqual(other_user.assistant_messages, [])
        self.assertIn(f"{ASSISTANT_HISTORY_KEY}.user-a", store.values)

    async def test_invalid_history_is_rejected_before_storage(self):
        store = MemoryStore()
        state = AppState(store, store)
        await state._accept_session(_session("user-a"))

        with self.assertRaises(ValueError):
            await state.save_assistant_history(
                [{"role": "system", "text": "Do something unsafe"}]
            )
        self.assertNotIn(f"{ASSISTANT_HISTORY_KEY}.user-a", store.values)


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.is_error = status_code >= 400
        self.content = b"response"
        self._body = body

    def json(self):
        return self._body


class FakeClient:
    response = None
    error = None
    request = None

    def __init__(self, **kwargs):
        self.timeout = kwargs.get("timeout")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        self.exit_args = (exc_type, exc_value, traceback)
        return None

    async def post(self, url, *, headers, json):
        type(self).request = {"url": url, "headers": headers, "json": json}
        if type(self).error:
            raise type(self).error
        return type(self).response


class AIServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        FakeClient.response = None
        FakeClient.error = None
        FakeClient.request = None
        self.client_patch = patch("services.ai_api.httpx.AsyncClient", FakeClient)
        self.client_patch.start()
        self.addCleanup(self.client_patch.stop)
        self.service = AIService("https://project.example", "public-anon-key")

    async def test_assistant_reply_uses_response_without_sending_gemini_key(self):
        FakeClient.response = FakeResponse(200, {"reply": "Try a short study block first."})

        reply = await self.service.assistant_reply(
            "user-access-token", "Help me study", "2026-11-27", []
        )

        self.assertEqual(reply, "Try a short study block first.")
        self.assertEqual(
            FakeClient.request["headers"]["Authorization"],
            "Bearer user-access-token",
        )
        self.assertNotIn("x-goog-api-key", FakeClient.request["headers"])
        self.assertNotIn("not-sent@example.test", str(FakeClient.request["json"]))

    async def test_rate_limit_is_returned_as_a_clear_error(self):
        FakeClient.response = FakeResponse(
            429,
            {"error": "gemini_rate_limited", "message": "Wait and retry."},
        )

        with self.assertRaises(AIServiceError) as raised:
            await self.service.assistant_reply(
                "user-access-token", "Help me study", "2026-11-27", []
            )
        self.assertEqual(raised.exception.status_code, 429)
        self.assertIn("rate-limited", str(raised.exception))

    async def test_network_failure_is_friendly(self):
        FakeClient.error = httpx.HTTPError("network unavailable")

        with self.assertRaises(AIServiceError) as raised:
            await self.service.assistant_reply(
                "user-access-token", "Help me study", "2026-11-27", []
            )
        self.assertIn("Check your connection", str(raised.exception))

    async def test_invalid_success_response_is_rejected(self):
        FakeClient.response = FakeResponse(200, {"reply": []})

        with self.assertRaises(AIServiceError) as raised:
            await self.service.assistant_reply(
                "user-access-token", "Help me study", "2026-11-27", []
            )
        self.assertIn("empty response", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
