"""Profile screen with account details, appearance, and sign-out controls."""

import flet as ft

import theme
from components.auth_gate import AuthGate
from state import StateContext


@ft.component
def ProfileScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    error, set_error = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    async def sign_out():
        set_busy(True)
        try:
            await state.logout()
            page.navigate("/login")
        except Exception as exc:
            set_error(str(exc))
        finally:
            set_busy(False)

    async def change_theme(event):
        set_error("")
        mode = ft.ThemeMode.DARK if event.control.value else ft.ThemeMode.LIGHT
        try:
            await state.set_theme_mode(mode)
        except Exception as exc:
            set_error(f"The theme changed, but its preference could not be saved: {exc}")

    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.L,
        controls=[
            ft.Container(height=theme.Space.M),
            ft.Container(width=76, height=76, alignment=ft.Alignment.CENTER, bgcolor=theme.ACCENT_SOFT, border_radius=theme.Radius.L, content=ft.Icon(ft.Icons.ACCOUNT_CIRCLE, size=40, color=theme.ACCENT)),
            ft.Text("Your profile", theme_style=theme.Text.HEADLINE, weight=ft.FontWeight.BOLD),
            ft.Container(
                padding=theme.Space.L,
                bgcolor=theme.PANEL,
                border_radius=theme.Radius.M,
                content=ft.Column(
                    spacing=theme.Space.M,
                    controls=[
                        ft.Text("FULL NAME", theme_style=theme.Text.LABEL, color=theme.TEXT_MUTED),
                        ft.Text(state.full_name or "Not set", theme_style=theme.Text.BODY),
                        ft.Divider(color=theme.PANEL_RAISED),
                        ft.Text("EMAIL", theme_style=theme.Text.LABEL, color=theme.TEXT_MUTED),
                        ft.Text(state.email or "—", theme_style=theme.Text.BODY),
                    ],
                ),
            ),
            ft.Container(
                padding=theme.Space.L,
                bgcolor=theme.PANEL,
                border_radius=theme.Radius.M,
                content=ft.Column(
                    spacing=theme.Space.M,
                    controls=[
                        ft.Text("PREFERENCES", weight=ft.FontWeight.W_600),
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.DARK_MODE_OUTLINED, color=theme.ACCENT),
                                ft.Text("Appearance", expand=True),
                                ft.Switch(
                                    label="Dark mode",
                                    value=state.theme_mode == ft.ThemeMode.DARK,
                                    active_color=theme.ACCENT,
                                    on_change=change_theme,
                                ),
                            ]
                        ),
                    ],
                ),
            ),
            *([ft.Text(error, color=ft.Colors.ERROR)] if error else []),
            ft.FilledButton("Sign out", icon=ft.Icons.LOGOUT, on_click=sign_out, disabled=busy),
        ],
    )
    return AuthGate("Profile", body, tab="/profile")
