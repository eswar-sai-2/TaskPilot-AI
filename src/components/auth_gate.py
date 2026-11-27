"""Redirect signed-out visitors to sign-in."""

import flet as ft

from components.screen import PrimaryAction, Screen
from components.states import LoadingState
from state import StateContext


@ft.component
def AuthGate(
    title: str,
    body: ft.Control,
    *,
    tab: str,
    primary: PrimaryAction | None = None,
):
    state = ft.use_context(StateContext)
    page = ft.context.page

    def redirect():
        if state.status == "ready" and not state.authenticated:
            page.navigate("/login")

    ft.use_effect(redirect, [state.status, state.authenticated])
    if state.status != "ready" or not state.authenticated:
        return Screen(title, LoadingState("Preparing your workspace…"), tab=tab)
    return Screen(title, body, tab=tab, primary=primary)
