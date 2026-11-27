"""Parsing and validation helpers for structured AI task suggestions."""

from datetime import date

from models.task import TaskDraft
from task_validation import CATEGORIES, PRIORITIES, validate_task


def task_draft_from_ai(value: dict) -> TaskDraft:
    """Create an editable draft; missing or invalid fields stay visibly invalid."""
    if not isinstance(value, dict):
        raise ValueError("The AI returned malformed task details. Try generating the task again.")

    title = _string(value.get("title"))
    description = _string(value.get("description"))
    category = _choice(value.get("category"), CATEGORIES)
    priority = _choice(value.get("priority"), PRIORITIES)
    due_date = _string(value.get("due_date"))
    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            # Keep the malformed value in the editable field so the user can correct it.
            pass
    duration = value.get("estimated_duration")
    if isinstance(duration, bool) or not isinstance(duration, int):
        duration_text = ""
    else:
        duration_text = str(duration)

    return TaskDraft(
        title=title,
        description=description,
        category=category,
        priority=priority,
        status="pending",
        due_date=due_date,
        due_time="",
        estimated_duration=duration_text,
    )


def validate_ai_task(value: dict) -> dict[str, str]:
    """Validate the response shape and then apply the same rules as manual tasks."""
    draft = task_draft_from_ai(value)
    errors = validate_task(draft)
    if not draft.title.strip():
        errors["title"] = "The AI did not provide a title. Enter one before saving."
    return errors


def _string(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _choice(value, choices: tuple[str, ...]) -> str:
    normalized = _string(value).casefold().replace(" ", "_")
    return normalized if normalized in choices else ""
