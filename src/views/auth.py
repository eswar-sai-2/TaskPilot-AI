"""Email/password authentication screens."""

import theme

import flet as ft

from auth_validation import validate_signup
from components.screen import Screen
from components.states import LoadingState
from state import StateContext


@ft.component
def _AuthPanel(heading: str, detail: str, controls: list[ft.Control]):
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Container(height=theme.Space.XL),
            ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[ft.Image(src="icon.svg", width=62, height=62)],
            ),
            ft.Text("TaskPilot AI", theme_style=theme.Text.HEADLINE, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
            ft.Text(detail, color=theme.TEXT_MUTED, text_align=ft.TextAlign.CENTER),
            ft.Container(height=theme.Space.S),
            ft.Container(
                padding=theme.Space.XL,
                bgcolor=theme.PANEL,
                border_radius=theme.Radius.L,
                content=ft.Column(
                    spacing=theme.Space.L,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text(heading, theme_style=theme.Text.TITLE_LARGE, weight=ft.FontWeight.W_600),
                        *controls,
                    ],
                ),
            ),
            ft.Container(height=theme.Space.XXL),
        ],
    )


def _error(text: str):
    return ft.Text(text, color=ft.Colors.ERROR, selectable=True)


@ft.component
def LoginScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    email, set_email = ft.use_state("")
    password, set_password = ft.use_state("")
    error, set_error = ft.use_state("")
    message, set_message = ft.use_state(state.notice)

    def redirect_if_ready():
        if state.status != "ready":
            return
        if state.authenticated:
            page.navigate("/")

    ft.use_effect(redirect_if_ready, [state.status, state.authenticated])
    busy, set_busy = ft.use_state(False)

    async def login():
        set_error("")
        set_message("")
        if not email.strip() or "@" not in email:
            set_error("Enter a valid email address.")
            return
        if not password:
            set_error("Enter your password.")
            return
        set_busy(True)
        try:
            await state.login(email.strip(), password)
            page.navigate("/")
        except Exception as exc:
            set_error(str(exc))
        finally:
            set_busy(False)

    if state.status == "loading":
        return Screen("Sign in", LoadingState())
    if not state.configured:
        return Screen("Sign in", LoadingState())

    controls = [
        ft.TextField(label="Email", value=email, keyboard_type=ft.KeyboardType.EMAIL, autofocus=True, on_change=lambda e: set_email(e.control.value), on_submit=lambda e: login()),
        ft.TextField(label="Password", value=password, password=True, can_reveal_password=True, on_change=lambda e: set_password(e.control.value), on_submit=lambda e: login()),
        *([_error(error)] if error else []),
        *([ft.Text(message, color=theme.ACCENT)] if message else []),
        ft.FilledButton("Sign in", icon=ft.Icons.LOGIN, on_click=login, disabled=busy),
        ft.TextButton("Forgot password?", on_click=lambda: page.navigate("/forgot-password")),
        ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Text("New to TaskPilot?"), ft.TextButton("Create account", on_click=lambda: page.navigate("/signup"))]),
    ]
    return Screen("Sign in", _AuthPanel("Welcome back", "Sign in to continue your day.", controls))


@ft.component
def SignUpScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    full_name, set_full_name = ft.use_state("")
    email, set_email = ft.use_state("")
    password, set_password = ft.use_state("")
    confirm_password, set_confirm_password = ft.use_state("")
    submitted, set_submitted = ft.use_state(False)
    error, set_error = ft.use_state("")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    field_errors = (
        validate_signup(full_name, email, password, confirm_password) if submitted else {}
    )

    async def signup():
        set_submitted(True)
        set_error("")
        set_message("")
        if validate_signup(full_name, email, password, confirm_password):
            return
        set_busy(True)
        try:
            authenticated = await state.signup(full_name.strip(), email.strip(), password)
            if authenticated:
                page.navigate("/")
            else:
                set_message("Account created. Check your email for Supabase's confirmation link, then sign in.")
        except Exception as exc:
            set_error(str(exc))
        finally:
            set_busy(False)

    controls = [
        ft.TextField(label="Full Name", value=full_name, max_length=80, autofocus=True, error=field_errors.get("full_name"), on_change=lambda e: set_full_name(e.control.value), on_submit=lambda e: signup()),
        ft.TextField(label="Email", value=email, keyboard_type=ft.KeyboardType.EMAIL, error=field_errors.get("email"), on_change=lambda e: set_email(e.control.value), on_submit=lambda e: signup()),
        ft.TextField(label="Password", value=password, password=True, can_reveal_password=True, helper="At least 8 characters, including a letter and a number", helper_max_lines=2, error=field_errors.get("password"), on_change=lambda e: set_password(e.control.value), on_submit=lambda e: signup()),
        ft.TextField(label="Confirm Password", value=confirm_password, password=True, can_reveal_password=True, error=field_errors.get("confirm_password"), on_change=lambda e: set_confirm_password(e.control.value), on_submit=lambda e: signup()),
        *([_error(error)] if error else []),
        *([ft.Text(message, color=theme.ACCENT)] if message else []),
        ft.FilledButton("Create account", icon=ft.Icons.PERSON_ADD_ALT_1, on_click=signup, disabled=busy),
        ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Text("Already have an account?"), ft.TextButton("Sign in", on_click=lambda: page.navigate("/login"))]),
    ]
    return Screen("Create account", _AuthPanel("Start with TaskPilot", "One account for your tasks and plans.", controls))


@ft.component
def ForgotPasswordScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    email, set_email = ft.use_state("")
    error, set_error = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    async def send_code():
        set_error("")
        if "@" not in email:
            set_error("Enter the email address for your account.")
            return
        set_busy(True)
        try:
            await state.request_password_reset(email.strip())
            page.navigate("/reset-password")
        except Exception as exc:
            set_error(str(exc))
        finally:
            set_busy(False)

    controls = [
        ft.Text("We’ll request a recovery email from Supabase. If your project uses email confirmation codes, enter the recovery code on the next screen.", color=theme.TEXT_MUTED),
        ft.TextField(label="Account email", value=email, keyboard_type=ft.KeyboardType.EMAIL, autofocus=True, on_change=lambda e: set_email(e.control.value), on_submit=lambda e: send_code()),
        *([_error(error)] if error else []),
        ft.FilledButton("Send recovery email", icon=ft.Icons.MAIL_OUTLINE, on_click=send_code, disabled=busy),
        ft.TextButton("Back to sign in", on_click=lambda: page.navigate("/login")),
    ]
    return Screen("Password recovery", _AuthPanel("Recover your account", "We’ll help you get back in securely.", controls))


@ft.component
def ResetPasswordScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    email, set_email = ft.use_state(state.recovery_email)
    token, set_token = ft.use_state("")
    password, set_password = ft.use_state("")
    error, set_error = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    async def reset_password():
        set_error("")
        if "@" not in email:
            set_error("Enter the email address for your account.")
            return
        if not token.strip():
            set_error("Enter the recovery code from your email.")
            return
        if len(password) < 8:
            set_error("Use a new password with at least 8 characters.")
            return
        set_busy(True)
        try:
            await state.reset_password(email.strip(), token.strip(), password)
            page.navigate("/") if state.authenticated else page.navigate("/login")
        except Exception as exc:
            set_error(str(exc))
        finally:
            set_busy(False)

    controls = [
        ft.Text("For code-based recovery, the Supabase recovery email template must include {{ .Token }}. See README.md for setup.", color=theme.TEXT_MUTED),
        ft.TextField(label="Account email", value=email, keyboard_type=ft.KeyboardType.EMAIL, on_change=lambda e: set_email(e.control.value)),
        ft.TextField(label="Recovery code", value=token, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_token(e.control.value)),
        ft.TextField(label="New password", value=password, password=True, can_reveal_password=True, on_change=lambda e: set_password(e.control.value)),
        *([_error(error)] if error else []),
        ft.FilledButton("Set new password", icon=ft.Icons.LOCK_RESET, on_click=reset_password, disabled=busy),
        ft.TextButton("Request another code", on_click=lambda: page.navigate("/forgot-password")),
    ]
    return Screen("Reset password", _AuthPanel("Choose a new password", "Use the recovery email code to verify your account.", controls))
