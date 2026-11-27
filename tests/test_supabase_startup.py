import unittest

from config import SUPABASE_PROJECT_URL, SUPABASE_PUBLISHABLE_KEY
from state import AppState


class MemoryStore:
    def __init__(self):
        self.values = {
            "taskpilot.supabase_url": "https://old-project.supabase.co",
            "taskpilot.supabase_anon_key": "old-project-client-key",
        }

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value):
        self.values[key] = value
        return True

    async def remove(self, key):
        self.values.pop(key, None)
        return True


class SupabaseStartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_bundled_project_config_initializes_without_setup_screen_values(self):
        store = MemoryStore()
        state = AppState(store, store)

        await state.initialize()

        self.assertEqual(state.status, "ready")
        self.assertTrue(state.configured)
        self.assertEqual(state.supabase_url, SUPABASE_PROJECT_URL)
        self.assertEqual(state.anon_key, SUPABASE_PUBLISHABLE_KEY)
        self.assertIsNotNone(state._auth)
        self.assertIsNotNone(state._tasks_api)
        self.assertIsNotNone(state._plans_api)
        self.assertIsNotNone(state._ai_api)

    def test_bundled_key_is_client_publishable_not_service_role(self):
        self.assertTrue(SUPABASE_PUBLISHABLE_KEY.startswith("sb_publishable_"))
        self.assertNotIn("service_role", SUPABASE_PUBLISHABLE_KEY.lower())


if __name__ == "__main__":
    unittest.main()
