"""Pure filtering, sorting, and dashboard calculations over fetched tasks."""

from datetime import date

from models.task import Task

FILTERS = (
    ("all", "All"),
    ("today", "Today"),
    ("upcoming", "Upcoming"),
    ("overdue", "Overdue"),
    ("pending", "Pending"),
    ("in_progress", "In Progress"),
    ("completed", "Completed"),
)
SORTS = (
    ("due_date", "Due date"),
    ("priority", "Priority"),
    ("created_at", "Creation date"),
    ("status", "Status"),
)


def filter_tasks(
    tasks: list[Task], filter_by: str = "all", search: str = "", today: date | None = None
) -> list[Task]:
    today = today or date.today()
    query = search.strip().casefold()

    def matches(task: Task) -> bool:
        if query and query not in task.title.casefold() and query not in task.description.casefold():
            return False
        if filter_by == "today":
            return task.due_date == today
        if filter_by == "upcoming":
            return task.due_date is not None and task.due_date > today and task.status != "completed"
        if filter_by == "overdue":
            return task.due_date is not None and task.due_date < today and task.status != "completed"
        if filter_by in ("pending", "in_progress", "completed"):
            return task.status == filter_by
        return True

    return [task for task in tasks if matches(task)]


def sort_tasks(tasks: list[Task], sort_by: str = "due_date") -> list[Task]:
    priority_rank = {"high": 0, "medium": 1, "low": 2}
    status_rank = {"pending": 0, "in_progress": 1, "completed": 2}
    if sort_by == "priority":
        key = lambda task: (priority_rank.get(task.priority, 3), task.due_date or date.max, task.title.casefold())
    elif sort_by == "created_at":
        key = lambda task: (task.created_at.timestamp(),)
        return sorted(tasks, key=key, reverse=True)
    elif sort_by == "status":
        key = lambda task: (status_rank.get(task.status, 3), task.due_date or date.max)
    else:
        key = lambda task: (task.due_date is None, task.due_date or date.max, task.due_time or _end_of_day())
    return sorted(tasks, key=key)


def dashboard_summary(tasks: list[Task], today: date | None = None) -> dict:
    today = today or date.today()
    today_tasks = [task for task in tasks if task.due_date == today]
    upcoming = [
        task for task in tasks
        if task.due_date is not None and task.due_date > today and task.status != "completed"
    ]
    overdue = [
        task for task in tasks
        if task.due_date is not None and task.due_date < today and task.status != "completed"
    ]
    completed_today = sum(task.status == "completed" for task in today_tasks)
    total_today = len(today_tasks)
    return {
        "today_tasks": sort_tasks(today_tasks),
        "upcoming_tasks": sort_tasks(upcoming)[:4],
        "overdue_tasks": sort_tasks(overdue)[:4],
        "completed_count": sum(task.status == "completed" for task in tasks),
        "pending_count": sum(task.status == "pending" for task in tasks),
        "total_count": len(tasks),
        "today_completed": completed_today,
        "today_total": total_today,
        "completion_percent": round(completed_today * 100 / total_today) if total_today else 0,
    }


def _end_of_day():
    from datetime import time

    return time.max
