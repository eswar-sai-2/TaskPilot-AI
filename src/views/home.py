"""Personal dashboard calculated exclusively from the signed-in user's tasks."""

from datetime import datetime

import flet as ft

import theme
from components.auth_gate import AuthGate
from components.screen import PrimaryAction
from components.states import ErrorState, LoadingState
from components.task_card import TaskCard
from state import StateContext
from task_queries import dashboard_summary


@ft.component
def HomeScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    now = datetime.now()
    greeting = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 18 else "Good evening"
    first_name = state.full_name.split()[0] if state.full_name else "there"
    ft.use_effect(state.load_tasks, [state.authenticated])

    def open_new_task():
        page.navigate("/tasks/new")

    if state.tasks_status == "loading" and not state.tasks:
        dashboard = LoadingState("Loading your dashboard…")
    elif state.tasks_status == "error" and not state.tasks:
        dashboard = ErrorState(state.tasks_error or "Your tasks could not be loaded.", state.load_tasks)
    else:
        dashboard = _dashboard_content(state, now, greeting, first_name, open_new_task)
    return AuthGate(
        "Home",
        dashboard,
        tab="/",
        primary=PrimaryAction("New task", ft.Icons.ADD, open_new_task),
    )


def _dashboard_content(state, now, greeting, first_name, open_new_task):
    summary = dashboard_summary(state.tasks, today=now.date())
    completed = sorted(
        (task for task in state.tasks if task.status == "completed"),
        key=lambda task: task.created_at,
        reverse=True,
    )[:3]
    progress = summary["today_completed"] / summary["today_total"] if summary["today_total"] else 0
    controls = [
        ft.Container(height=theme.Space.S),
        ft.Text(f"{greeting}, {first_name}!", theme_style=theme.Text.HEADLINE, weight=ft.FontWeight.BOLD),
        ft.Text(f"{now:%A}, {now:%B} {now.day}", color=theme.TEXT_MUTED),
        _ProgressCard(summary, progress, open_new_task),
        ft.ResponsiveRow(
            spacing=theme.Space.M,
            run_spacing=theme.Space.M,
            controls=[
                ft.Container(
                    col={"xs": 6, "sm": 4},
                    content=_MetricTile("Pending", str(summary["pending_count"]), ft.Icons.SCHEDULE),
                ),
                ft.Container(
                    col={"xs": 6, "sm": 4},
                    content=_MetricTile("Total tasks", str(summary["total_count"]), ft.Icons.CHECKLIST),
                ),
                ft.Container(
                    col={"xs": 6, "sm": 4},
                    content=_MetricTile("Completed", str(summary["completed_count"]), ft.Icons.TASK_ALT),
                ),
            ],
        ),
    ]
    if state.tasks_error:
        controls.append(ft.Text(state.tasks_error, color=ft.Colors.ERROR))
    controls.extend(_task_section("Overdue", "Needs attention", ft.Colors.ERROR, summary["overdue_tasks"]))
    controls.extend(
        _task_section(
            "Today",
            "Your scheduled tasks",
            theme.ACCENT,
            summary["today_tasks"][:4],
            empty_title="Nothing scheduled for today",
            empty_description="Add a deadline to a task to see it in today's list.",
        )
    )
    if summary["upcoming_tasks"]:
        controls.extend(_task_section("Coming up", "Upcoming deadlines", theme.ACCENT, summary["upcoming_tasks"]))
    controls.append(_SectionHeader("Completed", f"{summary['completed_count']} completed overall", theme.ACCENT))
    if completed:
        controls.extend(TaskCard(task, key=task.id) for task in completed)
    else:
        controls.append(_NoticeCard("Your wins will show here", "Complete a task to start building your progress."))
    if not state.tasks:
        controls.append(_NoticeCard("Start with one task", "Use Add a task to begin; your dashboard will update from your records."))
    return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=controls)


def _task_section(title, subtitle, color, tasks, empty_title="", empty_description=""):
    controls = [_SectionHeader(title, subtitle, color)]
    if tasks:
        controls.extend(TaskCard(task, key=task.id) for task in tasks)
    elif empty_title:
        controls.append(_NoticeCard(empty_title, empty_description))
    return controls


@ft.component
def _ProgressCard(summary: dict, progress: float, open_new_task):
    return ft.Container(
        padding=theme.Space.L,
        border_radius=theme.Radius.L,
        bgcolor=theme.PANEL,
        content=ft.Column(
            spacing=theme.Space.M,
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            expand=True,
                            spacing=theme.Space.XS,
                            controls=[
                                ft.Text("Today's progress", theme_style=theme.Text.TITLE, weight=ft.FontWeight.W_600),
                                ft.Text(f"{summary['today_completed']} of {summary['today_total']} tasks completed", color=theme.TEXT_MUTED),
                            ],
                        ),
                        ft.Text(f"{summary['completion_percent']}%", theme_style=theme.Text.TITLE_LARGE, weight=ft.FontWeight.BOLD, color=theme.ACCENT),
                    ]
                ),
                ft.ProgressBar(
                    value=progress,
                    color=theme.ACCENT,
                    bgcolor=theme.PANEL_RAISED,
                    semantics_label="Today's task completion",
                ),
                ft.FilledButton("Add a task", icon=ft.Icons.ADD, on_click=open_new_task),
            ],
        ),
    )


@ft.component
def _MetricTile(label: str, value: str, icon: ft.IconData):
    return ft.Container(
        padding=theme.Space.L,
        bgcolor=theme.PANEL,
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Icon(icon, color=theme.ACCENT),
                ft.Text(value, theme_style=theme.Text.HEADLINE, weight=ft.FontWeight.BOLD),
                ft.Text(label, theme_style=theme.Text.BODY_SMALL, color=theme.TEXT_MUTED),
            ],
        ),
    )


@ft.component
def _SectionHeader(title: str, subtitle: str, color: str):
    return ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.END,
        controls=[
            ft.Text(title, theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD, color=color),
            ft.Text(subtitle, theme_style=theme.Text.BODY_SMALL, color=theme.TEXT_MUTED),
        ],
    )


@ft.component
def _NoticeCard(title: str, description: str):
    return ft.Container(
        padding=theme.Space.L,
        bgcolor=theme.PANEL,
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.XS,
            controls=[
                ft.Text(title, weight=ft.FontWeight.W_600),
                ft.Text(description, theme_style=theme.Text.BODY_SMALL, color=theme.TEXT_MUTED),
            ],
        ),
    )
