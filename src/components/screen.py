"""Responsive Flet shell with a five-destination mobile navigation bar."""

from collections.abc import Callable
from dataclasses import dataclass

import theme

import flet as ft

CompactContext = ft.create_context(True)


@dataclass(frozen=True)
class Tab:
    path: str
    label: str
    icon: ft.IconData
    selected_icon: ft.IconData


TABS = [
    Tab("/", "Home", ft.Icons.HOME_OUTLINED, ft.Icons.HOME),
    Tab("/tasks", "Tasks", ft.Icons.CHECKLIST_OUTLINED, ft.Icons.CHECKLIST),
    Tab("/planner", "Planner", ft.Icons.CALENDAR_TODAY_OUTLINED, ft.Icons.CALENDAR_TODAY),
    Tab("/assistant", "Assistant", ft.Icons.SMART_TOY_OUTLINED, ft.Icons.SMART_TOY),
    Tab("/profile", "Profile", ft.Icons.PERSON_OUTLINE, ft.Icons.PERSON),
]


@dataclass(frozen=True)
class PrimaryAction:
    label: str
    icon: ft.IconData
    on_click: Callable


@ft.component
def Screen(
    title: str,
    body: ft.Control,
    *,
    tab: str | None = None,
    actions: list[ft.Control] | None = None,
    primary: PrimaryAction | None = None,
    modal: bool = False,
):
    compact = ft.use_context(CompactContext)
    page = ft.context.page
    tab_index = next((i for i, item in enumerate(TABS) if item.path == tab), None)
    show_tabs = tab_index is not None and len(TABS) > 1

    def go_to_tab(e):
        page.navigate(TABS[e.control.selected_index].path)

    async def back_to_home(e):
        await e.control.confirm_pop(False)
        page.navigate(TABS[0].path)

    content = ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            alignment=ft.Alignment.TOP_CENTER,
            padding=ft.Padding.symmetric(horizontal=theme.Space.L),
            content=ft.Container(
                content=body, max_width=theme.MAX_CONTENT_WIDTH, expand=True
            ),
        ),
    )
    if show_tabs and not compact:
        content = ft.Row(
            expand=True,
            spacing=0,
            controls=[
                ft.NavigationRail(
                    selected_index=tab_index,
                    label_type=ft.NavigationRailLabelType.ALL,
                    destinations=[
                        ft.NavigationRailDestination(
                            icon=item.icon,
                            selected_icon=item.selected_icon,
                            label=item.label,
                        )
                        for item in TABS
                    ],
                    on_change=go_to_tab,
                ),
                ft.VerticalDivider(width=1),
                content,
            ],
        )

    bar_actions = list(actions or [])
    if primary and not compact:
        bar_actions.append(
            ft.FilledButton(primary.label, icon=primary.icon, on_click=primary.on_click)
        )
    if bar_actions:
        bar_actions.append(ft.Container(width=theme.Space.S))

    return ft.View(
        route="/" if tab_index is not None else ft.use_view_path(),
        can_pop=not tab_index,
        on_confirm_pop=back_to_home if tab_index else None,
        fullscreen_dialog=modal,
        padding=0,
        spacing=0,
        bgcolor=theme.BACKGROUND,
        appbar=ft.AppBar(title=ft.Text(title), actions=bar_actions),
        navigation_bar=ft.NavigationBar(
            selected_index=tab_index,
            destinations=[
                ft.NavigationBarDestination(
                    icon=item.icon, selected_icon=item.selected_icon, label=item.label
                )
                for item in TABS
            ],
            on_change=go_to_tab,
        )
        if show_tabs and compact
        else None,
        floating_action_button=(
            ft.FloatingActionButton(
                icon=primary.icon, tooltip=primary.label, on_click=primary.on_click
            )
            if primary and compact
            else None
        ),
        controls=[content],
    )
