"""Create and edit tasks using validated drafts and Supabase-backed state."""

from dataclasses import replace
from datetime import date, datetime, time

import flet as ft

import theme
from components.screen import Screen
from components.states import ErrorState, LoadingState
from models.task import Task, TaskDraft
from state import StateContext
from task_validation import CATEGORIES, PRIORITIES, STATUSES, validate_task


@ft.component
def TaskFormScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    task_id = ft.use_route_params().get("id")
    existing = next((task for task in state.tasks if task.id == task_id), None)
    draft, set_draft = ft.use_state(lambda: TaskDraft(**_draft_values(existing)) if existing else TaskDraft())
    hydrated, set_hydrated = ft.use_state(existing.id if existing else "")
    errors, set_errors = ft.use_state({})
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    picker_type, set_picker_type = ft.use_state("")

    def ensure_loaded():
        if task_id and state.authenticated and state.tasks_status == "idle":
            return state.load_tasks()

    def hydrate():
        if existing and hydrated != existing.id:
            set_draft(TaskDraft(**_draft_values(existing)))
            set_hydrated(existing.id)

    def redirect():
        if state.status == "ready" and not state.authenticated:
            page.navigate("/login")

    ft.use_effect(ensure_loaded, [task_id, state.authenticated, state.tasks_status])
    ft.use_effect(hydrate, [existing, hydrated])
    ft.use_effect(redirect, [state.status, state.authenticated])

    def change(field, value):
        set_draft(lambda current: replace(current, **{field: value}))
        if field in errors:
            set_errors({key: error for key, error in errors.items() if key != field})

    def date_changed(event):
        selected = event.control.value
        if selected:
            set_draft(lambda current: replace(current, due_date=selected.astimezone().date().isoformat()))
        set_picker_type("")

    def time_changed(event):
        selected = event.control.value
        if selected:
            set_draft(lambda current: replace(current, due_time=selected.strftime("%H:%M")))
        set_picker_type("")

    selected_date = date.fromisoformat(draft.due_date) if draft.due_date else date.today()
    selected_time = time.fromisoformat(draft.due_time) if draft.due_time else time(9, 0)
    picker = _picker(picker_type, selected_date, selected_time, date_changed, time_changed, lambda: set_picker_type(""))
    ft.use_dialog(picker)

    async def save_task():
        current_errors = validate_task(draft)
        set_errors(current_errors)
        set_message("Review the highlighted fields before saving." if current_errors else "")
        if current_errors:
            return
        set_busy(True)
        try:
            if task_id:
                await state.update_task(task_id, draft)
            else:
                await state.create_task(draft)
            page.navigate("/tasks")
        except Exception as error:
            set_message(str(error))
        finally:
            set_busy(False)

    body = _form_state(state, task_id, existing, draft, errors, message, busy, change, set_draft, set_message, set_picker_type, save_task, page)
    return Screen("Edit task" if task_id else "New task", body, modal=True)


def _picker(kind, selected_date, selected_time, date_changed, time_changed, dismiss):
    if kind == "date":
        return ft.DatePicker(
            value=datetime.combine(selected_date, time.min).astimezone(),
            first_date=datetime(2000, 1, 1),
            last_date=datetime(2100, 12, 31),
            on_change=date_changed,
            on_dismiss=dismiss,
        )
    if kind == "time":
        return ft.TimePicker(value=selected_time, on_change=time_changed, on_dismiss=dismiss)
    return None


def _form_state(state, task_id, existing, draft, errors, message, busy, change, set_draft, set_message, set_picker_type, save_task, page):
    if state.status != "ready" or not state.configured or not state.authenticated:
        return LoadingState("Preparing your secure workspace…")
    if task_id and not existing and state.tasks_status in ("idle", "loading"):
        return LoadingState("Loading task…")
    if task_id and not existing and state.tasks_status == "error":
        return ErrorState(state.tasks_error or "This task could not be loaded.", state.load_tasks)
    if task_id and not existing:
        return ErrorState("This task could not be found in your account.", lambda: page.navigate("/tasks"))
    return _TaskEditor(draft, errors, message, busy, task_id, change, set_draft, set_message, set_picker_type, save_task, page)


@ft.component
def _TaskEditor(draft, errors, message, busy, task_id, change, set_draft, set_message, set_picker_type, save_task, page):
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.L,
        controls=[
            ft.Text("Add the details that will help you stay on track.", color=theme.TEXT_MUTED),
            ft.TextField(label="Task title", value=draft.title, max_length=200, autofocus=True,
                         on_change=lambda event: change("title", event.control.value), error=errors.get("title")),
            ft.TextField(label="Description (optional)", value=draft.description, multiline=True,
                         min_lines=2, max_lines=5, on_change=lambda event: change("description", event.control.value),
                         error=errors.get("description")),
            _dropdown("Category", draft.category, CATEGORIES, lambda value: change("category", value), errors.get("category")),
            _dropdown("Priority", draft.priority, PRIORITIES, lambda value: change("priority", value), errors.get("priority")),
            _dropdown("Status", draft.status, STATUSES, lambda value: change("status", value), errors.get("status")),
            _DeadlineFields(draft, errors, set_draft, set_message, set_picker_type),
            ft.TextField(label="Estimated duration (minutes)", value=draft.estimated_duration,
                         keyboard_type=ft.KeyboardType.NUMBER,
                         on_change=lambda event: change("estimated_duration", event.control.value),
                         error=errors.get("estimated_duration")),
            *([ft.Text(message, color=ft.Colors.ERROR)] if message else []),
            ft.FilledButton("Save changes" if task_id else "Create task",
                            icon=ft.Icons.SAVE_OUTLINED if task_id else ft.Icons.ADD,
                            on_click=save_task, disabled=busy, width=440),
            ft.TextButton("Cancel", on_click=lambda: page.navigate("/tasks")),
            ft.Container(height=theme.Space.L),
        ],
    )


def _dropdown(label, value, options, on_select, error):
    return ft.Dropdown(
        label=label,
        value=value,
        options=[ft.DropdownOption(key=item, text=item.replace("_", " ").title()) for item in options],
        on_select=lambda event: on_select(event.control.value or value),
        error_text=error,
    )


@ft.component
def _DeadlineFields(draft, errors, set_draft, set_message, set_picker_type):
    date_label = date.fromisoformat(draft.due_date).strftime("%a, %b %d, %Y") if draft.due_date else "No date selected"
    time_label = time.fromisoformat(draft.due_time).strftime("%H:%M") if draft.due_time else "No time selected"

    def set_date(value):
        set_draft(lambda current: replace(current, due_date=value, due_time=current.due_time if value else ""))

    def open_time():
        if draft.due_date:
            set_picker_type("time")
        else:
            set_message("Choose a due date before setting a time.")

    return ft.Column(
        spacing=theme.Space.S,
        controls=[
            ft.Text("DEADLINE", theme_style=theme.Text.LABEL, color=theme.TEXT_MUTED, weight=ft.FontWeight.BOLD),
            ft.Row(wrap=True, spacing=theme.Space.S, controls=[
                ft.OutlinedButton(content=ft.Row(tight=True, controls=[ft.Icon(ft.Icons.CALENDAR_MONTH), ft.Text(date_label)]),
                                  on_click=lambda: set_picker_type("date")),
                *([ft.TextButton("Clear date", on_click=lambda: set_date(""))] if draft.due_date else []),
            ]),
            *([ft.Text(errors["due_date"], color=ft.Colors.ERROR)] if errors.get("due_date") else []),
            ft.Row(wrap=True, spacing=theme.Space.S, controls=[
                ft.OutlinedButton(content=ft.Row(tight=True, controls=[ft.Icon(ft.Icons.ACCESS_TIME), ft.Text(time_label)]),
                                  on_click=open_time),
                *([ft.TextButton("Clear time", on_click=lambda: set_draft(lambda current: replace(current, due_time="")))] if draft.due_time else []),
            ]),
            *([ft.Text(errors["due_time"], color=ft.Colors.ERROR)] if errors.get("due_time") else []),
        ],
    )


def _draft_values(task: Task) -> dict:
    return {
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "priority": task.priority,
        "status": task.status,
        "due_date": task.due_date.isoformat() if task.due_date else "",
        "due_time": task.due_time.strftime("%H:%M") if task.due_time else "",
        "estimated_duration": str(task.estimated_duration),
    }
