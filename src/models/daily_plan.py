"""Validation and parsing helpers for AI-generated daily plans."""

from dataclasses import dataclass
from datetime import date
from typing import Any


ACTIVITY_TYPES = ("Existing Task", "Suggested Break", "Optional Activity")
PRIORITIES = ("high", "medium", "low")


@dataclass(frozen=True)
class DailyPlan:
    title: str
    summary: str
    main_objective: str
    total_minutes: int
    task_count: int
    break_count: int
    activities: list[dict[str, Any]]
    top_priorities: list[dict[str, Any]]

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "DailyPlan":
        if not isinstance(value, dict):
            raise ValueError("The AI returned malformed plan data.")

        title = _text(value.get("title"), 160) or "Today's focused plan"
        summary = _text(value.get("summary"), 2000)
        main_objective = _text(value.get("main_objective"), 500)
        raw_total = value.get("total_minutes")
        if (
            isinstance(raw_total, bool)
            or not isinstance(raw_total, int)
            or raw_total < 0
            or raw_total > 1440
        ):
            raise ValueError("The AI plan has an invalid total duration.")
        total_minutes = raw_total
        activities = value.get("activities")
        priorities = value.get("top_priorities")
        if not isinstance(activities, list) or not activities:
            raise ValueError("The AI plan did not include any activities.")
        if not isinstance(priorities, list):
            priorities = []

        clean_activities = []
        seen_links = set()
        for item in activities[:40]:
            if not isinstance(item, dict):
                raise ValueError("The AI plan contains an invalid activity.")
            activity_type = _choice(
                item.get("activity_type"),
                ACTIVITY_TYPES,
            )
            activity_title = _text(item.get("title"), 240)
            start_time = _clock(item.get("start_time"))
            end_time = _clock(item.get("end_time"))
            duration = _bounded_int(item.get("duration"), 1, 1440)
            if not activity_title or not start_time or not end_time:
                raise ValueError("The AI plan contains an incomplete activity.")
            if activity_type not in ACTIVITY_TYPES:
                activity_type = "Optional Activity"
            start_delta = _clock_minutes(end_time) - _clock_minutes(start_time)
            if start_delta <= 0 or start_delta != duration:
                raise ValueError("The AI plan contains an invalid activity time range.")
            priority = _choice(item.get("priority"), PRIORITIES, "low")
            task_id = _text(item.get("task_id"), 80)
            if task_id:
                if task_id in seen_links:
                    raise ValueError("The AI plan repeats an existing task.")
                seen_links.add(task_id)
            if activity_type != "Existing Task":
                task_id = ""
            completed = bool(item.get("completed")) if activity_type != "Existing Task" else bool(item.get("completed"))
            clean_activities.append({
                "title": activity_title,
                "start_time": start_time,
                "end_time": end_time,
                "duration": duration,
                "priority": priority,
                "explanation": _text(item.get("explanation"), 1000),
                "task_id": task_id,
                "activity_type": activity_type,
                "completed": completed,
            })

        clean_priorities = []
        for item in priorities[:3]:
            if not isinstance(item, dict):
                continue
            title = _text(item.get("title"), 240)
            if not title:
                continue
            clean_priorities.append({
                "task_id": _text(item.get("task_id"), 80),
                "title": title,
                "priority": _choice(item.get("priority"), PRIORITIES, "medium"),
                "reason": _text(item.get("reason"), 1000),
                "suggested_duration": _bounded_int(
                    item.get("suggested_duration"), 1, 1440
                ),
            })

        break_count = sum(
            item["activity_type"] == "Suggested Break"
            for item in clean_activities
        )
        task_count = sum(
            item["activity_type"] == "Existing Task"
            for item in clean_activities
        )
        if not clean_activities:
            raise ValueError("The AI plan did not contain usable activities.")

        return cls(
            title=title,
            summary=summary,
            main_objective=main_objective,
            total_minutes=total_minutes,
            task_count=task_count,
            break_count=break_count,
            activities=clean_activities,
            top_priorities=clean_priorities,
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "summary": self.summary,
            "main_objective": self.main_objective,
            "total_minutes": self.total_minutes,
            "task_count": self.task_count,
            "break_count": self.break_count,
            "activities": self.activities,
            "top_priorities": self.top_priorities,
        }

    def completion_percent(self) -> int:
        if not self.activities:
            return 0
        completed = sum(bool(item.get("completed")) for item in self.activities)
        return round(completed * 100 / len(self.activities))


@dataclass(frozen=True)
class SavedPlan:
    id: str
    plan_date: date
    title: str
    summary: str
    total_minutes: int
    plan_data: DailyPlan
    created_at: str

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "SavedPlan":
        plan_date = date.fromisoformat(str(value["plan_date"]))
        plan_data = DailyPlan.from_json(value.get("plan_data") if isinstance(value.get("plan_data"), dict) else {})
        return cls(
            id=str(value["id"]),
            plan_date=plan_date,
            title=str(value.get("title") or plan_data.title),
            summary=str(value.get("summary") or plan_data.summary),
            total_minutes=_bounded_int(value.get("total_minutes"), 0, 1440),
            plan_data=plan_data,
            created_at=str(value.get("created_at") or ""),
        )


def _text(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _bounded_int(value: Any, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return minimum
    return max(minimum, min(maximum, value))


def _choice(value: Any, choices: tuple[str, ...], default: str = "") -> str:
    if isinstance(value, str):
        normalized = value.strip()
        if normalized in choices:
            return normalized
    return default


def _clock(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    candidate = value.strip()
    if len(candidate) != 5 or candidate[2] != ":":
        return ""
    hour, minute = candidate[:2], candidate[3:]
    if not (hour.isdigit() and minute.isdigit()):
        return ""
    if int(hour) > 23 or int(minute) > 59:
        return ""
    return candidate


def _clock_minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)
