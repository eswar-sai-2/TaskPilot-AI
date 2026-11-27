"""Locally persisted productivity chat backed by the authenticated AI function."""

import flet as ft

import theme
from components.auth_gate import AuthGate
from state import StateContext


@ft.component
def AssistantScreen():
    state = ft.use_context(StateContext)
    return AuthGate("AI Assistant", _AssistantPanel(state), tab="/assistant")


@ft.component
def _AssistantPanel(state):
    messages = state.assistant_messages
    entry, set_entry = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    error, set_error = ft.use_state("")
    request_guard, _ = ft.use_state(lambda: {"active": False})

    async def send_message():
        prompt = entry.strip()
        if request_guard["active"] or busy or not prompt:
            return
        history = _completed_history(messages)
        user_message = {"role": "user", "text": prompt}
        request_guard["active"] = True
        state.assistant_messages = [*state.assistant_messages, user_message]
        set_error("")
        set_busy(True)
        try:
            answer = await state.ask_ai_assistant(prompt, history)
        except Exception as exc:
            if (
                state.assistant_messages
                and state.assistant_messages[-1] == user_message
            ):
                state.assistant_messages = state.assistant_messages[:-1]
            set_error(str(exc) or "The assistant couldn't reply. Please try again.")
        else:
            completed_messages = [
                *state.assistant_messages,
                {"role": "assistant", "text": answer},
            ]
            state.assistant_messages = completed_messages
            set_entry("")
            try:
                await state.save_assistant_history(completed_messages)
            except Exception as exc:
                set_error(
                    "The reply arrived, but chat history couldn't be saved locally. "
                    f"{exc}"
                )
        finally:
            request_guard["active"] = False
            set_busy(False)

    async def clear_conversation():
        if not busy and not request_guard["active"]:
            set_error("")
            try:
                await state.clear_assistant_history()
            except Exception as exc:
                set_error(f"Saved chat history couldn't be cleared. {exc}")

    message_controls = [
        _ChatBubble(item["role"], item["text"], message_key=str(index))
        for index, item in enumerate(messages)
    ]
    if busy:
        message_controls.append(_AssistantTyping())
    message_area = (
        ft.ListView(
            expand=True,
            spacing=theme.Space.M,
            auto_scroll=True,
            controls=message_controls,
        )
        if messages
        else ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=_ChatWelcome(),
        )
    )

    return ft.Column(
        expand=True,
        spacing=theme.Space.M,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                wrap=True,
                controls=[
                    ft.Text("Your task-aware productivity partner", color=theme.TEXT_MUTED),
                    ft.TextButton(
                        "Clear chat",
                        icon=ft.Icons.DELETE_SWEEP,
                        on_click=clear_conversation,
                        disabled=busy,
                    ),
                ],
            ),
            message_area,
            *(
                [
                    ft.Container(
                        padding=theme.Space.M,
                        bgcolor=theme.PANEL,
                        border_radius=theme.Radius.M,
                        content=ft.Row(
                            spacing=theme.Space.S,
                            controls=[
                                ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.ERROR),
                                ft.Text(error, color=ft.Colors.ERROR, expand=True),
                            ],
                        ),
                    )
                ]
                if error
                else []
            ),
            ft.Container(
                padding=ft.Padding.symmetric(
                    horizontal=theme.Space.S, vertical=theme.Space.XS
                ),
                bgcolor=theme.PANEL,
                border=ft.Border.all(1, theme.PANEL_RAISED),
                border_radius=theme.Radius.L,
                content=ft.Row(
                    spacing=theme.Space.S,
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    controls=[
                        ft.TextField(
                            expand=True,
                            hint_text="Message TaskPilot…",
                            value=entry,
                            multiline=True,
                            min_lines=1,
                            max_lines=4,
                            max_length=4000,
                            shift_enter=True,
                            on_change=lambda event: set_entry(event.control.value),
                            on_submit=lambda _: send_message(),
                            disabled=busy,
                            border=ft.NoInputBorder(),
                            bgcolor=ft.Colors.TRANSPARENT,
                            cursor_color=theme.ACCENT,
                            content_padding=ft.Padding.symmetric(
                                horizontal=theme.Space.S, vertical=theme.Space.S
                            ),
                        ),
                        ft.Container(
                            width=48,
                            height=48,
                            alignment=ft.Alignment.CENTER,
                            bgcolor=theme.ACCENT_SOFT
                            if busy or not entry.strip()
                            else theme.ACCENT,
                            border_radius=theme.Radius.M,
                            content=(
                                ft.ProgressRing(
                                    width=20, height=20, color=theme.ACCENT
                                )
                                if busy
                                else ft.IconButton(
                                    icon=ft.Icons.SEND,
                                    icon_color=theme.BACKGROUND,
                                    tooltip="Send message",
                                    on_click=lambda _: send_message(),
                                    disabled=not entry.strip(),
                                    width=48,
                                    height=48,
                                )
                            ),
                        ),
                    ],
                ),
            ),
        ],
    )


def _completed_history(messages):
    pairs = []
    index = 0
    while index + 1 < len(messages):
        user_message, answer = messages[index], messages[index + 1]
        if user_message["role"] == "user" and answer["role"] == "assistant":
            pairs.append((user_message, answer))
            index += 2
        else:
            index += 1
    return [
        {"role": message["role"], "text": message["text"][:4000]}
        for pair in pairs[-10:]
        for message in pair
    ]


def _ChatWelcome():
    return ft.Container(
        alignment=ft.Alignment.CENTER,
        padding=theme.Space.XL,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=theme.Space.M,
            controls=[
                ft.Container(
                    width=64,
                    height=64,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=theme.ACCENT_SOFT,
                    border_radius=theme.Radius.L,
                    content=ft.Icon(ft.Icons.SMART_TOY, size=30, color=theme.ACCENT),
                ),
                ft.Text("A thoughtful work partner", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Ask about your real pending tasks, prioritization, study plans, or breaking a project into smaller steps.",
                    color=theme.TEXT_MUTED,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    "Chat is saved on this device for your account and is never added to your task database.",
                    color=theme.TEXT_MUTED,
                    text_align=ft.TextAlign.CENTER,
                    theme_style=theme.Text.BODY_SMALL,
                ),
            ],
        ),
    )


@ft.component
def _ChatBubble(role, text, message_key: str):
    is_user = role == "user"
    page_width = ft.context.page.width or 360
    bubble_width = min(560, max(160, int(page_width - 64)))
    return ft.Row(
        key=message_key,
        alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START,
        controls=[
            ft.Container(
                width=bubble_width,
                padding=theme.Space.M,
                bgcolor=theme.ACCENT_SOFT if is_user else theme.PANEL,
                border=ft.Border.all(1, theme.PANEL_RAISED),
                border_radius=theme.Radius.L,
                content=ft.Column(
                    tight=True,
                    spacing=theme.Space.XS,
                    controls=[
                        ft.Text("You" if is_user else "TaskPilot", theme_style=theme.Text.LABEL,
                                color=theme.ACCENT if is_user else theme.TEXT_MUTED, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            text,
                            selectable=True,
                            theme_style=theme.Text.BODY,
                        ),
                    ],
                ),
            ),
        ],
    )


@ft.component
def _AssistantTyping():
    return ft.Row(
        spacing=theme.Space.S,
        controls=[ft.ProgressRing(width=18, height=18, color=theme.ACCENT), ft.Text("Thinking…", color=theme.TEXT_MUTED)],
    )
