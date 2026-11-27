"""Application composition: shared state, responsive navigation, and routes."""

import logging

import flet as ft

import theme
from components.screen import CompactContext
from state import AppState, StateContext
from views.auth import (
    ForgotPasswordScreen,
    LoginScreen,
    ResetPasswordScreen,
    SignUpScreen,
)
from views.assistant import AssistantScreen
from views.home import HomeScreen
from views.planner import PlannerScreen
from views.profile import ProfileScreen
from views.tasks import TasksScreen
from views.task_form import TaskFormScreen

log = logging.getLogger(f"app.{__name__}")

ROUTES = [
    ft.Route(component=HomeScreen),
    ft.Route(path="login", component=LoginScreen),
    ft.Route(path="signup", component=SignUpScreen),
    ft.Route(path="forgot-password", component=ForgotPasswordScreen),
    ft.Route(path="reset-password", component=ResetPasswordScreen),
    ft.Route(
        path="tasks",
        component=TasksScreen,
        children=[
            ft.Route(path="new", component=TaskFormScreen, modal=True),
            ft.Route(path=":id/edit", component=TaskFormScreen, modal=True),
        ],
    ),
    ft.Route(path="planner", component=PlannerScreen),
    ft.Route(path="assistant", component=AssistantScreen),
    ft.Route(path="profile", component=ProfileScreen),
]


def is_compact(width) -> bool:
    return not width or width < theme.COMPACT_BREAKPOINT


def _stores(page):
    preferences = ft.SharedPreferences()
    if page.web:
        session_store = preferences
    else:
        from flet_secure_storage import SecureStorage

        session_store = SecureStorage()
    return preferences, session_store


@ft.component
def App():
    page = ft.context.page
    compact, set_compact = ft.use_state(lambda: is_compact(page.width))
    stores, _ = ft.use_state(lambda: _stores(page))
    state, _ = ft.use_state(lambda: AppState(*stores))

    def sync_theme_mode():
        page.theme_mode = state.theme_mode
        page.update()

    def watch_width():
        def on_resize(e):
            set_compact(is_compact(e.width))

        page.on_resize = on_resize
        return lambda: setattr(page, "on_resize", None)

    ft.use_effect(watch_width, [])
    ft.use_effect(state.initialize, [])
    ft.use_effect(sync_theme_mode, [state.theme_mode])
    return StateContext(
        state,
        lambda: CompactContext(compact, lambda: ft.Router(ROUTES, manage_views=True)),
    )
