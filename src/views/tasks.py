"""Supabase-backed task list with local search, filters, and sorting."""

import flet as ft

import theme
from components.auth_gate import AuthGate
from components.screen import PrimaryAction
from components.states import EmptyState, ErrorState, LoadingState
from components.task_card import TaskCard
from state import StateContext
from task_queries import FILTERS, SORTS, filter_tasks, sort_tasks


@ft.component
def TasksScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    filter_by, set_filter = ft.use_state("all")
    sort_by, set_sort = ft.use_state("due_date")
    search, set_search = ft.use_state("")
    ft.use_effect(state.load_tasks, [state.authenticated])

    def open_new_task():
        page.navigate("/tasks/new")

    body = _task_list_body(state, search, filter_by, sort_by, set_search, set_filter, set_sort, open_new_task)
    return AuthGate(
        "Tasks",
        body,
        tab="/tasks",
        primary=PrimaryAction("New task", ft.Icons.ADD, open_new_task),
    )


def _task_list_body(state, search, filter_by, sort_by, set_search, set_filter, set_sort, open_new_task):
    if state.tasks_status == "loading" and not state.tasks:
        return LoadingState("Loading your tasks…")
    if state.tasks_status == "error" and not state.tasks:
        return ErrorState(state.tasks_error or "Tasks could not be loaded.", state.load_tasks)

    visible_tasks = sort_tasks(
        filter_tasks(state.tasks, filter_by=filter_by, search=search), sort_by
    )
    controls = [_search_row(search, set_search, state.load_tasks), _filter_row(filter_by, sort_by, set_filter, set_sort)]
    if state.tasks_error:
        controls.append(_error_banner(state.tasks_error, state.load_tasks))
    if visible_tasks:
        controls.append(
            ft.Text(
                f"{len(visible_tasks)} task" + ("s" if len(visible_tasks) != 1 else ""),
                theme_style=theme.Text.LABEL,
                color=theme.TEXT_MUTED,
            )
        )
        controls.extend(TaskCard(task, key=task.id) for task in visible_tasks)
    elif not state.tasks:
        controls.append(
            ft.Container(
                height=300,
                content=EmptyState(
                    ft.Icons.CHECKLIST,
                    "A fresh start",
                    "Create your first task and it will be saved to your Supabase account.",
                    ft.FilledButton("Create a task", icon=ft.Icons.ADD, on_click=open_new_task),
                ),
            )
        )
    else:
        controls.append(
            ft.Container(
                height=260,
                content=EmptyState(
                    ft.Icons.SEARCH_OFF,
                    "No matching tasks",
                    "Try another search or filter.",
                    ft.TextButton("Clear search and filters", on_click=lambda: (set_search(""), set_filter("all"))),
                ),
            )
        )
    return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=controls)


def _search_row(search, set_search, reload):
    return ft.Row(
        spacing=theme.Space.S,
        controls=[
            ft.TextField(
                value=search,
                hint_text="Search title or description",
                prefix_icon=ft.Icons.SEARCH,
                on_change=lambda event: set_search(event.control.value),
                expand=True,
            ),
            ft.IconButton(icon=ft.Icons.REFRESH, tooltip="Refresh tasks", on_click=reload),
        ],
    )


def _filter_row(filter_by, sort_by, set_filter, set_sort):
    return ft.ResponsiveRow(
        spacing=theme.Space.S,
        run_spacing=theme.Space.S,
        controls=[
            ft.Dropdown(
                label="Filter",
                value=filter_by,
                options=[ft.DropdownOption(key=value, text=label) for value, label in FILTERS],
                on_select=lambda event: set_filter(event.control.value or "all"),
                col={"xs": 12, "sm": 6},
            ),
            ft.Dropdown(
                label="Sort by",
                value=sort_by,
                options=[ft.DropdownOption(key=value, text=label) for value, label in SORTS],
                on_select=lambda event: set_sort(event.control.value or "due_date"),
                col={"xs": 12, "sm": 6},
            ),
        ],
    )


def _error_banner(message, retry):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.PANEL,
        border_radius=theme.Radius.S,
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR),
                ft.Text(message, color=theme.TEXT_MUTED, expand=True),
                ft.TextButton("Retry", on_click=retry),
            ]
        ),
    )
