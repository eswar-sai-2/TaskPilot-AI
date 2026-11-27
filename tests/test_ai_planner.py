import unittest
from unittest.mock import patch

from models.daily_plan import DailyPlan, SavedPlan
from services.ai_api import AIService, AIServiceError
from services.plans_api import PlansApi, PlansApiError


def plan_json(title="Focused Friday"):
    return {
        "title": title,
        "summary": "Complete the nearest deadline and protect a break.",
        "main_objective": "Make steady progress",
        "total_minutes": 120,
        "activities": [
            {
                "title": "Review DBMS",
                "start_time": "08:00",
                "end_time": "09:30",
                "duration": 90,
                "priority": "high",
                "explanation": "It is due soon.",
                "task_id": "task-a",
                "activity_type": "Existing Task",
                "completed": False,
            },
            {
                "title": "Short break",
                "start_time": "09:30",
                "end_time": "09:45",
                "duration": 15,
                "priority": "low",
                "explanation": "Reset attention.",
                "task_id": "",
                "activity_type": "Suggested Break",
                "completed": False,
            },
        ],
        "top_priorities": [
            {
                "task_id": "task-a",
                "title": "Review DBMS",
                "priority": "high",
                "reason": "Nearest deadline",
                "suggested_duration": 90,
            }
        ],
    }


class DailyPlanTests(unittest.TestCase):
    def test_plan_prioritization_and_metrics(self):
        plan = DailyPlan.from_json(plan_json())
        self.assertEqual(plan.task_count, 1)
        self.assertEqual(plan.break_count, 1)
        self.assertEqual(plan.top_priorities[0]["task_id"], "task-a")
        self.assertEqual(plan.completion_percent(), 0)

    def test_completed_activity_updates_completion_percent(self):
        value = plan_json()
        value["activities"][0]["completed"] = True
        value["activities"][1]["completed"] = True
        plan = DailyPlan.from_json(value)
        self.assertEqual(plan.completion_percent(), 100)

    def test_completed_tasks_cannot_be_linked_by_validation(self):
        value = plan_json()
        value["activities"][0]["task_id"] = ""
        plan = DailyPlan.from_json(value)
        self.assertEqual(plan.activities[0]["task_id"], "")

    def test_invalid_ai_response_is_rejected(self):
        invalid = plan_json()
        invalid["activities"][0]["start_time"] = "25:99"
        with self.assertRaises(ValueError):
            DailyPlan.from_json(invalid)

    def test_available_time_limit_is_validated_in_plan_model(self):
        invalid = plan_json()
        invalid["total_minutes"] = 1441
        with self.assertRaises(ValueError):
            DailyPlan.from_json(invalid)

    def test_duplicate_task_links_are_rejected(self):
        invalid = plan_json()
        invalid["activities"].append(dict(invalid["activities"][0]))
        with self.assertRaises(ValueError):
            DailyPlan.from_json(invalid)


class MemoryStore:
    def __init__(self):
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value):
        self.values[key] = value
        return True

    async def remove(self, key):
        existed = key in self.values
        self.values.pop(key, None)
        return existed


class FakeHttpResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.is_error = status_code >= 400
        self.content = b"response"
        self._body = body

    def json(self):
        return self._body


class FakeHttpClient:
    response = None
    error = None
    last_request = None

    def __init__(self, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def request(self, method, url, *, headers, params=None, json=None):
        type(self).last_request = {
            "method": method,
            "url": url,
            "headers": headers,
            "params": params,
            "json": json,
        }
        if type(self).error:
            raise type(self).error
        return type(self).response

    async def post(self, url, *, headers, json):
        type(self).last_request = {"url": url, "headers": headers, "json": json}
        if type(self).error:
            raise type(self).error
        return type(self).response


class AIPlannerAPITests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        FakeHttpClient.response = None
        FakeHttpClient.error = None
        FakeHttpClient.last_request = None
        self.patch = patch("services.ai_api.httpx.AsyncClient", FakeHttpClient)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    async def test_generate_daily_plan_returns_real_ai_data_shape(self):
        FakeHttpClient.response = FakeHttpResponse(200, {"plan": plan_json()})
        service = AIService("https://project.example", "public-key")

        plan = await service.generate_daily_plan(
            "access-token",
            "2026-11-27",
            180,
        )

        self.assertEqual(plan["title"], "Focused Friday")
        self.assertEqual(
            FakeHttpClient.last_request["json"]["action"],
            "generate_plan",
        )
        self.assertEqual(
            FakeHttpClient.last_request["json"]["available_minutes"],
            180,
        )

    async def test_generate_daily_plan_rejects_missing_plan(self):
        FakeHttpClient.response = FakeHttpResponse(200, {})
        service = AIService("https://project.example", "public-key")

        with self.assertRaises(AIServiceError):
            await service.generate_daily_plan(
                "access-token",
                "2026-11-27",
                None,
            )

    async def test_rate_limit_is_mapped_to_user_message(self):
        FakeHttpClient.response = FakeHttpResponse(
            429,
            {"error": "gemini_rate_limited", "message": "Wait"},
        )
        service = AIService("https://project.example", "public-key")

        with self.assertRaises(AIServiceError) as raised:
            await service.generate_daily_plan(
                "access-token",
                "2026-11-27",
                120,
            )
        self.assertIn("rate-limited", str(raised.exception))


class PlansAPITests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        FakeHttpClient.response = None
        FakeHttpClient.error = None
        FakeHttpClient.last_request = None
        self.patch = patch("services.plans_api.httpx.AsyncClient", FakeHttpClient)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    async def test_save_plan_uses_authenticated_postrest_request(self):
        FakeHttpClient.response = FakeHttpResponse(
            201,
            [{
                "id": "plan-a",
                "plan_date": "2026-11-27",
                "title": "Focused Friday",
                "summary": "A real summary",
                "total_minutes": 120,
                "plan_data": plan_json(),
                "created_at": "2026-11-27T10:00:00Z",
            }],
        )
        service = PlansApi("https://project.example", "public-key")

        row = await service.create_plan(
            "access-token",
            {
                "plan_date": "2026-11-27",
                "title": "Focused Friday",
                "summary": "A real summary",
                "total_minutes": 120,
                "plan_data": plan_json(),
            },
        )
        saved = SavedPlan.from_json(row)

        self.assertEqual(saved.id, "plan-a")
        self.assertEqual(
            FakeHttpClient.last_request["headers"]["Authorization"],
            "Bearer access-token",
        )

    async def test_missing_migration_is_mapped(self):
        FakeHttpClient.response = FakeHttpResponse(
            404,
            {"message": "relation public.daily_plans does not exist"},
        )
        service = PlansApi("https://project.example", "public-key")

        with self.assertRaises(PlansApiError) as raised:
            await service.list_plans("access-token")
        self.assertIn("daily_plans", str(raised.exception))

    async def test_load_and_delete_saved_plans(self):
        FakeHttpClient.response = FakeHttpResponse(
            200,
            [{
                "id": "plan-a",
                "plan_date": "2026-11-27",
                "title": "Focused Friday",
                "summary": "A real summary",
                "total_minutes": 120,
                "plan_data": plan_json(),
                "created_at": "2026-11-27T10:00:00Z",
            }],
        )
        service = PlansApi("https://project.example", "public-key")
        loaded = await service.list_plans("access-token")
        self.assertEqual(loaded[0]["id"], "plan-a")

        FakeHttpClient.response = FakeHttpResponse(200, [{"id": "plan-a"}])
        await service.delete_plan("access-token", "plan-a")
        self.assertEqual(
            FakeHttpClient.last_request["params"]["id"],
            "eq.plan-a",
        )


if __name__ == "__main__":
    unittest.main()
