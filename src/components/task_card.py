"""Compact task card with completion, edit, and confirmed deletion actions."""

import flet as ft

import theme
from components.feedback import show_message
from models.task import Task
from state import StateContext


@ft.component
def TaskCard(task: Task):
    state = ft.use_context(StateContext)
    page = ft.context.page
    confirming, set_confirming = ft.use_state(False)

    async def toggle_status():
        try:
            if task.status == "completed":
                await state.reopen_task(task.id)
                show_message("Task reopened")
            else:
                await state.complete_task(task.id)
                show_message("Task completed")
        except Exception as error:
            show_message(str(error))

    async def delete_task():
        try:
            await state.delete_task(task.id)
            set_confirming(False)
            show_message("Task deleted")
        except Exception as error:
            set_confirming(False)
            show_message(str(error))

    ft.use_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text("Delete this task?"),
            content=ft.Text(f'“{task.title}” will be permanently deleted.'),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_confirming(False)),
                ft.FilledButton("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=delete_task),
            ],
            on_dismiss=lambda: set_confirming(False),
        )
        if confirming
        else None
    )

    return ft.Container(
        padding=theme.Space.L,
        bgcolor=theme.PANEL,
        border=ft.Border.all(1, theme.PANEL_RAISED),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.M,
            controls=[
                _card_header(task, page, toggle_status, lambda: set_confirming(True)),
                _card_metadata(task),
            ],
        ),
    )


def _card_header(task: Task, page, toggle_status, request_delete):
    return ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            ft.IconButton(
                icon=ft.Icons.CHECK_CIRCLE_OUTLINE
                if task.status == "completed"
                else ft.Icons.RADIO_BUTTON_UNCHECKED,
                icon_color=theme.ACCENT if task.status == "completed" else theme.TEXT_MUTED,
                tooltip="Reopen task" if task.status == "completed" else "Mark completed",
                on_click=toggle_status,
            ),
            ft.Column(
                expand=True,
                spacing=theme.Space.XS,
                controls=[
                    ft.Text(
                        task.title,
                        theme_style=theme.Text.TITLE,
                        weight=ft.FontWeight.W_600,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    *(
                        [
                            ft.Text(
                                task.description,
                                theme_style=theme.Text.BODY_SMALL,
                                color=theme.TEXT_MUTED,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            )
                        ]
                        if task.description
                        else []
                    ),
                ],
            ),
            ft.IconButton(
                icon=ft.Icons.EDIT_OUTLINED,
                tooltip="Edit task",
                on_click=lambda: page.navigate(f"/tasks/{task.id}/edit"),
            ),
            ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                tooltip="Delete task",
                on_click=request_delete,
            ),
        ],
    )


def _card_metadata(task: Task):
    priority_color = {
        "high": ft.Colors.ERROR,
        "medium": ft.Colors.PRIMARY,
        "low": ft.Colors.ON_SURFACE_VARIANT,
    }.get(task.priority, ft.Colors.ON_SURFACE_VARIANT)
    deadline = "No deadline"
    if task.due_date:
        deadline = f"{task.due_date:%b} {task.due_date.day}"
        if task.due_time:
            deadline += f" · {task.due_time:%H:%M}"
    return ft.Row(
        wrap=True,
        spacing=theme.Space.S,
        run_spacing=theme.Space.S,
        controls=[
            _Badge(task.category.replace("_", " ").title(), theme.ACCENT_SOFT, theme.ACCENT),
            _Badge(task.priority.title(), theme.PANEL_RAISED, priority_color),
            _Badge(task.status.replace("_", " ").title(), theme.PANEL_RAISED, theme.TEXT_MUTED),
            _MetaItem(ft.Icons.EVENT, deadline),
            _MetaItem(ft.Icons.TIMER_OUTLINED, f"{task.estimated_duration} min"),
        ],
    )


@ft.component
def _MetaItem(icon: ft.IconData, text: str):
    return ft.Row(
        tight=True,
        spacing=theme.Space.XS,
        controls=[
            ft.Icon(icon, size=16, color=theme.TEXT_MUTED),
            ft.Text(text, theme_style=theme.Text.LABEL, color=theme.TEXT_MUTED),
        ],
    )


@ft.component
def _Badge(label: str, background: str, foreground: str):
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=theme.Space.S, vertical=theme.Space.XS),
        bgcolor=background,
        border_radius=theme.Radius.S,
        content=ft.Text(label, theme_style=theme.Text.LABEL, color=foreground),
    )
