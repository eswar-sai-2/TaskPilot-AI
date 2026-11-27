"""AI task extraction with explicit review before Supabase task creation."""

from dataclasses import replace
from datetime import date, datetime, time

import flet as ft

import theme
from components.auth_gate import AuthGate
from models.ai import task_draft_from_ai
from state import StateContext
from task_validation import CATEGORIES, PRIORITIES, validate_task


@ft.component
def PlannerScreen():
    state = ft.use_context(StateContext)
    return AuthGate("AI Planner", _PlannerPanel(state), tab="/planner")


@ft.component
def _PlannerPanel(state):
    today = date.today()
    ft.use_effect(state.load_saved_plans, [state.authenticated])

    # AI daily plan
    generated, set_generated = ft.use_state(None)
    available_minutes, set_available_minutes = ft.use_state(None)
    planner_busy, set_planner_busy = ft.use_state(False)
    planner_error, set_planner_error = ft.use_state("")
    planner_notice, set_planner_notice = ft.use_state("")
    delete_id, set_delete_id = ft.use_state("")
    planner_guard, _ = ft.use_state(lambda: {"active": False})

    async def generate_plan():
        if planner_guard["active"] or planner_busy:
            return
        planner_guard["active"] = True
        set_planner_busy(True)
        set_planner_error("")
        set_planner_notice("")
        try:
            plan = await state.generate_daily_plan(available_minutes)
            set_generated(plan)
            set_planner_notice("Plan generated. Review it, then save it to Supabase.")
        except Exception as exc:
            set_planner_error(str(exc) or "The plan could not be generated.")
        finally:
            planner_guard["active"] = False
            set_planner_busy(False)

    async def save_plan():
        plan = generated or (state.current_plan.plan_data if state.current_plan else None)
        if plan is None or planner_guard["active"] or planner_busy:
            return
        planner_guard["active"] = True
        set_planner_busy(True)
        set_planner_error("")
        try:
            await state.save_daily_plan(plan)
            set_generated(None)
            set_planner_notice("Today's plan saved to Supabase.")
        except Exception as exc:
            set_planner_error(str(exc) or "The plan could not be saved.")
        finally:
            planner_guard["active"] = False
            set_planner_busy(False)

    async def delete_plan():
        if not delete_id:
            return
        set_planner_error("")
        try:
            await state.delete_saved_plan(delete_id)
            set_delete_id("")
            set_generated(None)
            set_planner_notice("Saved plan deleted.")
        except Exception as exc:
            set_delete_id("")
            set_planner_error(str(exc) or "The plan could not be deleted.")

    async def toggle_activity(saved_plan, index):
        if planner_guard["active"] or planner_busy:
            return
        planner_guard["active"] = True
        set_planner_busy(True)
        set_planner_error("")
        try:
            await state.toggle_plan_activity(saved_plan, index)
            set_planner_notice("Activity progress updated.")
        except Exception as exc:
            set_planner_error(str(exc) or "Activity progress could not be updated.")
        finally:
            planner_guard["active"] = False
            set_planner_busy(False)

    ft.use_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text("Delete this saved plan?"),
            content=ft.Text("This plan will be permanently removed from your account."),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_delete_id("")),
                ft.FilledButton(
                    "Delete",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=delete_plan,
                ),
            ],
            on_dismiss=lambda: set_delete_id(""),
        )
        if delete_id
        else None
    )

    # Existing natural-language task extraction
    prompt, set_prompt = ft.use_state("")
    draft, set_draft = ft.use_state(None)
    busy, set_busy = ft.use_state(False)
    error, set_error = ft.use_state("")
    notice, set_notice = ft.use_state("")
    errors, set_errors = ft.use_state({})
    picker_open, set_picker_open = ft.use_state(False)
    request_guard, _ = ft.use_state(lambda: {"active": False})

    async def generate():
        if request_guard["active"] or busy:
            return
        request = prompt.strip()
        set_error("")
        set_notice("")
        set_errors({})
        if not request:
            set_error("Describe the task you want help creating.")
            return
        request_guard["active"] = True
        set_draft(None)
        set_busy(True)
        try:
            result = await state.generate_ai_task(request)
            reviewed = task_draft_from_ai(result)
            set_draft(reviewed)
            set_errors(validate_task(reviewed))
        except Exception as exc:
            set_error(str(exc) or "The task draft couldn't be generated. Please try again.")
        finally:
            request_guard["active"] = False
            set_busy(False)

    async def save_reviewed_task():
        if draft is None or request_guard["active"] or busy:
            return
        current_errors = validate_task(draft)
        set_errors(current_errors)
        if current_errors:
            set_error("Review and correct the highlighted fields before saving.")
            return
        request_guard["active"] = True
        set_busy(True)
        set_error("")
        try:
            await state.create_task(draft)
            await state.load_tasks()
            if state.tasks_status == "error":
                set_notice("Task saved. The refreshed list could not be loaded yet.")
            else:
                set_notice("Task saved to your Supabase account.")
            set_draft(None)
            set_prompt("")
            set_errors({})
        except Exception as exc:
            set_error(str(exc) or "The task couldn't be saved. Please try again.")
        finally:
            request_guard["active"] = False
            set_busy(False)

    def change(field, value):
        set_draft(lambda current: replace(current, **{field: value}) if current else current)
        set_errors(lambda current: {key: item for key, item in current.items() if key != field})

    def date_changed(event):
        selected = event.control.value
        if selected:
            change("due_date", selected.strftime("%Y-%m-%d"))
        set_picker_open(False)

    selected_date = _picker_date(draft.due_date) if draft else date.today()
    date_picker = (
        ft.DatePicker(
            value=datetime.combine(selected_date, time.min),
            first_date=datetime(2000, 1, 1),
            last_date=datetime(2100, 12, 31),
            help_text="Choose a due date",
            on_change=date_changed,
            on_dismiss=lambda: set_picker_open(False),
        )
        if picker_open and draft
        else None
    )
    ft.use_dialog(date_picker)

    def cancel_review():
        set_draft(None)
        set_errors({})
        set_error("")
        set_notice("")

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.L,
        controls=[
            ft.Container(height=theme.Space.S),
            ft.Text(
                "AI Planner",
                theme_style=theme.Text.HEADLINE,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Text(
                "Turn your goals into a focused plan.",
                color=theme.TEXT_MUTED,
            ),
            ft.Text(
                today.strftime("%A, %B %d, %Y"),
                theme_style=theme.Text.LABEL,
                color=theme.ACCENT,
                weight=ft.FontWeight.W_600,
            ),
            _available_time_card(available_minutes, set_available_minutes, planner_busy),
            _planner_actions(planner_busy, generated is not None or state.current_plan is not None, generate_plan, save_plan),
            *([ft.ProgressBar(value=None, color=theme.ACCENT)] if planner_busy else []),
            *([_PlannerMessage(planner_error, is_error=True)] if planner_error else []),
            *([_PlannerMessage(planner_notice)] if planner_notice else []),
            *(
                [
                    _PlanView(
                        generated or state.current_plan.plan_data,
                        state.current_plan if state.current_plan and generated is None else None,
                        toggle_activity,
                        planner_busy,
                        set_delete_id,
                    )
                ]
                if generated or state.current_plan
                else [
                    ft.Container(
                        padding=theme.Space.XL,
                        bgcolor=theme.PANEL,
                        border=ft.Border.all(1, theme.PANEL_RAISED),
                        border_radius=theme.Radius.L,
                        content=_PlannerEmptyState(),
                    )
                ]
            ),
            _SavedPlanHistory(
                state.saved_plans,
                state.planner_status,
                state.planner_error,
                state.load_saved_plans,
                lambda saved: (setattr(state, "current_plan", saved), set_generated(None)),
                set_delete_id,
            ),
            ft.Container(
                height=1,
                bgcolor=theme.PANEL_RAISED,
            ),
            ft.Text(
                "Create a task with AI",
                theme_style=theme.Text.TITLE_LARGE,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Text(
                "Describe what you need to do. Review and edit the AI draft before saving anything.",
                color=theme.TEXT_MUTED,
            ),
            ft.Container(
                padding=theme.Space.M,
                bgcolor=theme.PANEL,
                border=ft.Border.all(1, theme.PANEL_RAISED),
                border_radius=theme.Radius.L,
                content=ft.Column(
                    spacing=theme.Space.S,
                    controls=[
                        ft.Row(
                            spacing=theme.Space.S,
                            controls=[
                                ft.Icon(ft.Icons.AUTO_AWESOME, color=theme.ACCENT),
                                ft.Text(
                                    "Your task idea",
                                    theme_style=theme.Text.TITLE,
                                    weight=ft.FontWeight.W_600,
                                ),
                            ],
                        ),
                        ft.TextField(
                            hint_text="e.g. Study database normalization for two hours before Friday",
                            value=prompt,
                            multiline=True,
                            min_lines=3,
                            max_lines=5,
                            max_length=5000,
                            shift_enter=True,
                            on_change=lambda event: set_prompt(event.control.value),
                            disabled=busy,
                            border=ft.NoInputBorder(),
                            bgcolor=theme.PANEL_RAISED,
                            border_radius=theme.Radius.M,
                            cursor_color=theme.ACCENT,
                            content_padding=theme.Space.M,
                        ),
                        ft.Text(
                            "Include a deadline or duration if you know it. You can change every field in the draft.",
                            theme_style=theme.Text.BODY_SMALL,
                            color=theme.TEXT_MUTED,
                        ),
                    ],
                ),
            ),
            ft.Row(
                controls=[
                    ft.FilledButton(
                        "Working…" if busy else "Generate task draft",
                        icon=ft.Icons.AUTO_AWESOME,
                        on_click=generate,
                        disabled=busy,
                        expand=True,
                        height=52,
                    )
                ]
            ),
            *([ft.ProgressBar(value=None, color=theme.ACCENT)] if busy else []),
            *([_PlannerMessage(error, is_error=True)] if error else []),
            *([_PlannerMessage(notice)] if notice else []),
            *(
                [
                    _TaskReview(
                        draft,
                        errors,
                        busy,
                        change,
                        save_reviewed_task,
                        cancel_review,
                        lambda: set_picker_open(True),
                    )
                ]
                if draft
                else []
            ),
            ft.Container(height=theme.Space.L),
        ],
    )


@ft.component
def _available_time_card(value, set_value, disabled):
    labels = (
        ("60", "1 hour"),
        ("120", "2 hours"),
        ("180", "3 hours"),
        ("240", "4 hours"),
        ("360", "6 hours"),
        ("480", "8 hours"),
    )
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.PANEL,
        border=ft.Border.all(1, theme.PANEL_RAISED),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Text(
                    "AVAILABLE TIME",
                    theme_style=theme.Text.LABEL,
                    color=theme.TEXT_MUTED,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.ResponsiveRow(
                    spacing=theme.Space.S,
                    run_spacing=theme.Space.S,
                    controls=[
                        ft.Dropdown(
                            expand=True,
                            value=str(value) if value is not None else "",
                            options=[
                                ft.DropdownOption(key="", text="Flexible"),
                                *(ft.DropdownOption(key=key, text=label) for key, label in labels),
                            ],
                            on_select=lambda event: set_value(
                                int(event.control.value) if event.control.value else None
                            ),
                            disabled=disabled,
                            col={"xs": 12, "sm": 8},
                        ),
                        ft.Text(
                            "Optional — leave flexible if unsure.",
                            color=theme.TEXT_MUTED,
                            col={"xs": 12, "sm": 4},
                        ),
                        ft.TextField(
                            hint_text="Custom minutes",
                            value="" if value is None else str(value),
                            keyboard_type=ft.KeyboardType.NUMBER,
                            on_change=lambda event: set_value(
                                int(event.control.value)
                                if event.control.value.isdigit()
                                else None
                            ),
                            disabled=disabled,
                            col={"xs": 12, "sm": 12},
                        ),
                    ],
                ),
            ],
        ),
    )


def _planner_actions(busy, has_plan, generate, save):
    return ft.ResponsiveRow(
        spacing=theme.Space.S,
        run_spacing=theme.Space.S,
        controls=[
            ft.FilledButton(
                "Working…" if busy else ("Regenerate Plan" if has_plan else "Generate My Plan"),
                icon=ft.Icons.AUTO_AWESOME,
                on_click=generate,
                disabled=busy,
                height=52,
                col={"xs": 12, "sm": 6},
            ),
            ft.OutlinedButton(
                "Save Plan",
                icon=ft.Icons.SAVE_OUTLINED,
                on_click=save,
                disabled=busy or not has_plan,
                height=52,
                col={"xs": 12, "sm": 6},
            ),
        ],
    )


@ft.component
def _PlannerEmptyState():
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=theme.Space.M,
        controls=[
            ft.Container(
                width=64,
                height=64,
                alignment=ft.Alignment.CENTER,
                bgcolor=theme.ACCENT_SOFT,
                border_radius=theme.Radius.L,
                content=ft.Icon(ft.Icons.ROUTE, size=30, color=theme.ACCENT),
            ),
            ft.Text(
                "No plan for today yet",
                theme_style=theme.Text.TITLE,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Text(
                "Generate a realistic daily plan from your real unfinished tasks.",
                text_align=ft.TextAlign.CENTER,
                color=theme.TEXT_MUTED,
            ),
        ],
    )


@ft.component
def _PlanView(plan, saved_plan, toggle_activity, busy, request_delete):
    completed = plan.completion_percent()
    remaining = len(plan.activities) - sum(
        bool(item.get("completed")) for item in plan.activities
    )
    cards = [
        _plan_stat("Working time", f"{plan.total_minutes} min"),
        _plan_stat("Tasks scheduled", str(plan.task_count)),
        _plan_stat("Breaks", str(plan.break_count)),
        _plan_stat("Progress", f"{completed}%"),
    ]
    return ft.Column(
        spacing=theme.Space.M,
        controls=[
            ft.Container(
                padding=theme.Space.L,
                bgcolor=theme.PANEL,
                border=ft.Border.all(1, theme.PANEL_RAISED),
                border_radius=theme.Radius.L,
                content=ft.Column(
                    spacing=theme.Space.M,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=theme.Space.XS,
                                    controls=[
                                        ft.Text(plan.title, theme_style=theme.Text.TITLE_LARGE, weight=ft.FontWeight.BOLD),
                                        ft.Text(plan.main_objective, color=theme.TEXT_MUTED),
                                    ],
                                ),
                                *(
                                    [
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            tooltip="Delete saved plan",
                                            on_click=lambda: request_delete(saved_plan.id),
                                            disabled=busy,
                                        )
                                    ]
                                    if saved_plan
                                    else []
                                ),
                            ],
                        ),
                        ft.Text(plan.summary),
                        ft.ResponsiveRow(
                            spacing=theme.Space.S,
                            run_spacing=theme.Space.S,
                            controls=[
                                ft.Container(
                                    col={"xs": 6, "sm": 3},
                                    content=card,
                                )
                                for card in cards
                            ],
                        ),
                        ft.ProgressBar(value=max(0, min(100, completed)) / 100, color=theme.ACCENT),
                        ft.Text(
                            f"{remaining} remaining",
                            theme_style=theme.Text.BODY_SMALL,
                            color=theme.TEXT_MUTED,
                        ),
                    ],
                ),
            ),
            ft.Text("Your Top Priorities", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            *(
                [_priority_card(priority) for priority in plan.top_priorities[:3]]
                or [ft.Text("No priority recommendations were returned.", color=theme.TEXT_MUTED)]
            ),
            ft.Text("Daily Timeline", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            ft.Container(
                padding=theme.Space.M,
                bgcolor=theme.PANEL,
                border=ft.Border.all(1, theme.PANEL_RAISED),
                border_radius=theme.Radius.L,
                content=ft.Column(
                    spacing=theme.Space.S,
                    controls=[
                        _activity_card(
                            index,
                            activity,
                            saved_plan,
                            toggle_activity,
                            busy,
                        )
                        for index, activity in enumerate(plan.activities)
                    ],
                ),
            ),
        ],
    )


def _plan_stat(label, value):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.PANEL_RAISED,
        border_radius=theme.Radius.M,
        content=ft.Column(
            tight=True,
            spacing=theme.Space.XS,
            controls=[
                ft.Text(value, theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                ft.Text(label, theme_style=theme.Text.BODY_SMALL, color=theme.TEXT_MUTED),
            ],
        ),
    )


@ft.component
def _priority_card(priority):
    priority_color = {
        "high": ft.Colors.ERROR,
        "medium": theme.ACCENT,
        "low": theme.TEXT_MUTED,
    }.get(priority["priority"], theme.TEXT_MUTED)
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.PANEL,
        border=ft.Border.all(1, theme.PANEL_RAISED),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.XS,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(priority["title"], expand=True, weight=ft.FontWeight.W_600),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=theme.Space.S, vertical=theme.Space.XS),
                            bgcolor=theme.PANEL_RAISED,
                            border_radius=theme.Radius.S,
                            content=ft.Text(
                                priority["priority"].upper(),
                                theme_style=theme.Text.LABEL,
                                color=priority_color,
                            ),
                        ),
                    ],
                ),
                ft.Text(priority["reason"], color=theme.TEXT_MUTED),
                ft.Text(
                    f"{priority['suggested_duration']} minutes",
                    theme_style=theme.Text.BODY_SMALL,
                    color=theme.TEXT_MUTED,
                ),
            ],
        ),
    )


@ft.component
def _activity_card(index, activity, saved_plan, toggle_activity, busy):
    is_completed = bool(activity.get("completed"))
    priority_color = {
        "high": ft.Colors.ERROR,
        "medium": theme.ACCENT,
        "low": theme.TEXT_MUTED,
    }.get(activity["priority"], theme.TEXT_MUTED)
    return ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            ft.IconButton(
                icon=ft.Icons.CHECK_CIRCLE
                if is_completed
                else ft.Icons.RADIO_BUTTON_UNCHECKED,
                icon_color=theme.ACCENT if is_completed else theme.TEXT_MUTED,
                tooltip="Mark incomplete" if is_completed else "Mark completed",
                disabled=busy or saved_plan is None,
                on_click=lambda: toggle_activity(saved_plan, index)
                if saved_plan
                else None,
            ),
            ft.Column(
                expand=True,
                spacing=theme.Space.XS,
                controls=[
                    ft.Text(
                        f"{activity['start_time']} – {activity['end_time']}  ·  {activity['duration']} min",
                        theme_style=theme.Text.LABEL,
                        color=theme.TEXT_MUTED,
                    ),
                    ft.Text(
                        activity["title"],
                        weight=ft.FontWeight.W_600,
                        italic=is_completed,
                    ),
                    ft.Row(
                        wrap=True,
                        spacing=theme.Space.S,
                        controls=[
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=theme.Space.S, vertical=theme.Space.XS),
                                bgcolor=theme.PANEL_RAISED,
                                border_radius=theme.Radius.S,
                                content=ft.Text(
                                    activity["activity_type"],
                                    theme_style=theme.Text.LABEL,
                                ),
                            ),
                            ft.Text(
                                activity["priority"].upper(),
                                theme_style=theme.Text.LABEL,
                                color=priority_color,
                            ),
                        ],
                    ),
                    ft.Text(
                        activity["explanation"],
                        theme_style=theme.Text.BODY_SMALL,
                        color=theme.TEXT_MUTED,
                    ),
                ],
            ),
        ],
    )


@ft.component
def _SavedPlanHistory(plans, status, error, reload, open_plan, request_delete):
    controls = [
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Text("Plan History", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh saved plans", on_click=reload),
            ],
        )
    ]
    if status == "loading" and not plans:
        controls.append(ft.ProgressBar(value=None, color=theme.ACCENT))
    if status == "error":
        controls.append(_PlannerMessage(error or "Saved plans could not be loaded.", is_error=True))
    if plans:
        for plan in plans:
            controls.append(
                ft.Container(
                    padding=theme.Space.M,
                    bgcolor=theme.PANEL,
                    border=ft.Border.all(1, theme.PANEL_RAISED),
                    border_radius=theme.Radius.M,
                    content=ft.Row(
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=theme.Space.XS,
                                controls=[
                                    ft.Text(plan.title, weight=ft.FontWeight.W_600),
                                    ft.Text(
                                        f"{plan.plan_date:%b %d, %Y} · {plan.total_minutes} min",
                                        theme_style=theme.Text.BODY_SMALL,
                                        color=theme.TEXT_MUTED,
                                    ),
                                ],
                            ),
                            ft.TextButton(
                                "Open",
                                on_click=lambda _event, saved=plan: open_plan(saved),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                tooltip="Delete plan",
                                on_click=lambda _event, plan_id=plan.id: request_delete(plan_id),
                            ),
                        ],
                    ),
                )
            )
    elif status == "ready":
        controls.append(ft.Text("No saved plans yet.", color=theme.TEXT_MUTED))
    return ft.Column(spacing=theme.Space.M, controls=controls)


@ft.component
def _TaskReview(draft, errors, busy, change, save_task, cancel_review, open_date_picker):
    return ft.Container(
        padding=theme.Space.L,
        bgcolor=theme.PANEL,
        border=ft.Border.all(1, theme.PANEL_RAISED),
        border_radius=theme.Radius.L,
        content=ft.Column(
            spacing=theme.Space.M,
            controls=[
                ft.Row(
                    spacing=theme.Space.S,
                    controls=[
                        ft.Icon(ft.Icons.EDIT_OUTLINED, color=theme.ACCENT),
                        ft.Text(
                            "Review your task",
                            theme_style=theme.Text.TITLE,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                ),
                ft.Text(
                    "This is an editable suggestion. Nothing is saved until you confirm.",
                    color=theme.TEXT_MUTED,
                ),
                ft.TextField(
                    label="Title",
                    value=draft.title,
                    max_length=200,
                    on_change=lambda event: change("title", event.control.value),
                    error=errors.get("title"),
                ),
                ft.TextField(
                    label="Description",
                    value=draft.description,
                    multiline=True,
                    min_lines=2,
                    max_lines=4,
                    on_change=lambda event: change("description", event.control.value),
                    error=errors.get("description"),
                ),
                _choice_field("Category", draft.category, CATEGORIES, "category", change, errors),
                _choice_field("Priority", draft.priority, PRIORITIES, "priority", change, errors),
                _DueDateField(
                    draft.due_date,
                    errors.get("due_date"),
                    busy,
                    open_date_picker,
                    lambda: change("due_date", ""),
                ),
                ft.TextField(
                    label="Estimated duration (minutes)",
                    value=draft.estimated_duration,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda event: change(
                        "estimated_duration", event.control.value
                    ),
                    error=errors.get("estimated_duration"),
                ),
                _review_actions(busy, save_task, cancel_review),
            ],
        ),
    )


def _review_actions(busy, save_task, cancel_review):
    cancel_button = ft.OutlinedButton(
        "Cancel",
        on_click=cancel_review,
        disabled=busy,
        expand=True,
        height=48,
    )
    save_button = ft.FilledButton(
        content=(
            ft.Row(
                tight=True,
                spacing=theme.Space.S,
                controls=[
                    ft.ProgressRing(width=18, height=18, color=theme.BACKGROUND),
                    ft.Text("Saving…"),
                ],
            )
            if busy
            else "Confirm and save"
        ),
        icon=None if busy else ft.Icons.SAVE_OUTLINED,
        on_click=save_task,
        disabled=busy,
        expand=True,
        height=48,
    )
    if (ft.context.page.width or 0) < 420:
        return ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Row(controls=[cancel_button]),
                ft.Row(controls=[save_button]),
            ],
        )
    return ft.Row(
        spacing=theme.Space.S,
        controls=[cancel_button, save_button],
    )


@ft.component
def _DueDateField(value, error, disabled, open_picker, clear_date):
    try:
        date_label = date.fromisoformat(value).strftime("%a, %b %d, %Y") if value else "No due date"
    except ValueError:
        date_label = value
    return ft.Column(
        spacing=theme.Space.S,
        controls=[
            ft.Text(
                "DUE DATE",
                theme_style=theme.Text.LABEL,
                color=theme.TEXT_MUTED,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Row(
                wrap=True,
                spacing=theme.Space.S,
                controls=[
                    ft.OutlinedButton(
                        content=ft.Row(
                            tight=True,
                            spacing=theme.Space.S,
                            controls=[
                                ft.Icon(ft.Icons.CALENDAR_MONTH),
                                ft.Text(date_label),
                            ],
                        ),
                        on_click=open_picker,
                        disabled=disabled,
                        height=48,
                    ),
                    *(
                        [
                            ft.TextButton(
                                "Clear date",
                                on_click=clear_date,
                                disabled=disabled,
                            )
                        ]
                        if value
                        else []
                    ),
                ],
            ),
            *([ft.Text(error, color=ft.Colors.ERROR)] if error else []),
        ],
    )


@ft.component
def _PlannerMessage(message, is_error=False):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.PANEL,
        border=ft.Border.all(
            1, ft.Colors.ERROR if is_error else theme.ACCENT_SOFT
        ),
        border_radius=theme.Radius.M,
        content=ft.Row(
            spacing=theme.Space.S,
            controls=[
                ft.Icon(
                    ft.Icons.ERROR_OUTLINE if is_error else ft.Icons.CHECK_CIRCLE_OUTLINE,
                    color=ft.Colors.ERROR if is_error else theme.ACCENT,
                ),
                ft.Text(
                    message,
                    color=ft.Colors.ERROR if is_error else theme.ACCENT,
                    expand=True,
                ),
            ],
        ),
    )


def _choice_field(label, value, choices, field, change, errors):
    options = [ft.DropdownOption(key="", text="Choose one")] + [
        ft.DropdownOption(key=item, text=item.replace("_", " ").title()) for item in choices
    ]
    return ft.Dropdown(
        label=label,
        value=value,
        options=options,
        on_select=lambda event: change(field, event.control.value or ""),
        error_text=errors.get(field),
    )


def _picker_date(value):
    try:
        return date.fromisoformat(value) if value else date.today()
    except ValueError:
        return date.today()
