"""Task records and editable raw form drafts."""

from dataclasses import dataclass
from datetime import date, datetime, time


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    due_date: date | None
    due_time: time | None
    estimated_duration: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_json(cls, data: dict) -> "Task":
        due_date = date.fromisoformat(data["due_date"]) if data.get("due_date") else None
        due_time = time.fromisoformat(data["due_time"]) if data.get("due_time") else None
        return cls(
            id=str(data["id"]),
            title=str(data["title"]),
            description=str(data.get("description") or ""),
            category=str(data["category"]),
            priority=str(data["priority"]),
            status=str(data["status"]),
            due_date=due_date,
            due_time=due_time,
            estimated_duration=int(data.get("estimated_duration") or 30),
            created_at=_parse_datetime(data.get("created_at")),
            updated_at=_parse_datetime(data.get("updated_at")),
        )


@dataclass(frozen=True)
class TaskDraft:
    title: str = ""
    description: str = ""
    category: str = "personal"
    priority: str = "medium"
    status: str = "pending"
    due_date: str = ""
    due_time: str = ""
    estimated_duration: str = "30"


def _parse_datetime(value: str | None) -> datetime:
    if not value:
        return datetime.now().astimezone()
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
