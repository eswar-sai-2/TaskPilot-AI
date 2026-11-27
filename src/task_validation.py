"""Pure task form validation and request payload parsing."""

from datetime import date, time

from models.task import TaskDraft

CATEGORIES = ("study", "work", "personal", "projects", "health", "other")
PRIORITIES = ("high", "medium", "low")
STATUSES = ("pending", "in_progress", "completed")


def validate_task(draft: TaskDraft) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not draft.title.strip():
        errors["title"] = "Enter a task title."
    elif len(draft.title.strip()) > 200:
        errors["title"] = "Title must be 200 characters or fewer."
    if len(draft.description) > 4000:
        errors["description"] = "Description must be 4,000 characters or fewer."
    if draft.category not in CATEGORIES:
        errors["category"] = "Choose a category."
    if draft.priority not in PRIORITIES:
        errors["priority"] = "Choose a priority."
    if draft.status not in STATUSES:
        errors["status"] = "Choose a status."

    try:
        duration = int(draft.estimated_duration)
        if duration < 1 or duration > 1440:
            errors["estimated_duration"] = "Enter a duration from 1 to 1,440 minutes."
    except (TypeError, ValueError):
        errors["estimated_duration"] = "Enter an estimated duration in minutes."

    if draft.due_date:
        try:
            date.fromisoformat(draft.due_date)
        except ValueError:
            errors["due_date"] = "Choose a valid due date."
    if draft.due_time:
        try:
            time.fromisoformat(draft.due_time)
        except ValueError:
            errors["due_time"] = "Choose a valid due time."
        if not draft.due_date:
            errors["due_time"] = "Choose a due date before setting a time."
    return errors


def task_payload(draft: TaskDraft) -> dict:
    errors = validate_task(draft)
    if errors:
        raise ValueError("Please correct the highlighted task fields.")
    return {
        "title": draft.title.strip(),
        "description": draft.description.strip(),
        "category": draft.category,
        "priority": draft.priority,
        "status": draft.status,
        "due_date": draft.due_date or None,
        "due_time": draft.due_time or None,
        "estimated_duration": int(draft.estimated_duration),
    }
