"""Design tokens. Views use these names, never raw colours, sizes or paddings."""

import flet as ft

SEED = "#33D6B5"
BACKGROUND = ft.Colors.SURFACE
PANEL = ft.Colors.SURFACE_CONTAINER_LOW
PANEL_RAISED = ft.Colors.SURFACE_CONTAINER_HIGH
TEXT_MUTED = ft.Colors.ON_SURFACE_VARIANT
ACCENT = ft.Colors.PRIMARY
ACCENT_SOFT = ft.Colors.PRIMARY_CONTAINER

_LIGHT_SURFACE = "#F5F8FC"
_LIGHT_PANEL = "#FFFFFF"
_LIGHT_PANEL_RAISED = "#E6EDF4"
_LIGHT_TEXT = "#192638"
_LIGHT_TEXT_MUTED = "#4E5D70"
_LIGHT_OUTLINE = "#68788C"
_LIGHT_OUTLINE_VARIANT = "#D5DEE8"
_LIGHT_ACCENT = "#0B705A"
_LIGHT_ACCENT_ON = "#FFFFFF"
_LIGHT_ACCENT_SOFT = "#CDEFE5"
_LIGHT_ACCENT_SOFT_ON = "#004B3D"

_DARK_SURFACE = "#101827"
_DARK_PANEL = "#182438"
_DARK_PANEL_RAISED = "#202E43"
_DARK_TEXT = "#F5FBFF"
_DARK_TEXT_MUTED = "#AAB7C9"
_DARK_OUTLINE = "#8291A5"
_DARK_OUTLINE_VARIANT = "#3A4A60"
_DARK_ACCENT = "#33D6B5"
_DARK_ACCENT_ON = "#00382E"
_DARK_ACCENT_SOFT = "#173E3B"


class Space:
    XS = 4
    S = 8
    M = 12
    L = 16
    XL = 24
    XXL = 32


class Radius:
    S = 8
    M = 12
    L = 16


class Text:
    DISPLAY = ft.TextThemeStyle.DISPLAY_SMALL
    HEADLINE = ft.TextThemeStyle.HEADLINE_MEDIUM
    TITLE_LARGE = ft.TextThemeStyle.TITLE_LARGE
    TITLE = ft.TextThemeStyle.TITLE_MEDIUM
    BODY = ft.TextThemeStyle.BODY_MEDIUM
    BODY_SMALL = ft.TextThemeStyle.BODY_SMALL
    LABEL = ft.TextThemeStyle.LABEL_MEDIUM


MAX_CONTENT_WIDTH = 720  # content column on wide screens
COMPACT_BREAKPOINT = 600  # below: bottom NavigationBar + FAB; above: NavigationRail


def build_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed=SEED,
        surfaces=ft.ThemeSurfaces.NEUTRAL,
        color_scheme=ft.ColorScheme(
            primary=_LIGHT_ACCENT,
            on_primary=_LIGHT_ACCENT_ON,
            primary_container=_LIGHT_ACCENT_SOFT,
            on_primary_container=_LIGHT_ACCENT_SOFT_ON,
            surface=_LIGHT_SURFACE,
            on_surface=_LIGHT_TEXT,
            on_surface_variant=_LIGHT_TEXT_MUTED,
            outline=_LIGHT_OUTLINE,
            outline_variant=_LIGHT_OUTLINE_VARIANT,
            surface_container_low=_LIGHT_PANEL,
            surface_container=_LIGHT_PANEL,
            surface_container_high=_LIGHT_PANEL_RAISED,
            surface_container_highest=_LIGHT_PANEL_RAISED,
        ),
    )


def build_dark_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme_seed=SEED,
        surfaces=ft.ThemeSurfaces.NEUTRAL,
        color_scheme=ft.ColorScheme(
            primary=_DARK_ACCENT,
            on_primary=_DARK_ACCENT_ON,
            primary_container=_DARK_ACCENT_SOFT,
            on_primary_container=_DARK_ACCENT,
            surface=_DARK_SURFACE,
            on_surface=_DARK_TEXT,
            on_surface_variant=_DARK_TEXT_MUTED,
            outline=_DARK_OUTLINE,
            outline_variant=_DARK_OUTLINE_VARIANT,
            surface_container_low=_DARK_PANEL,
            surface_container=_DARK_PANEL,
            surface_container_high=_DARK_PANEL_RAISED,
            surface_container_highest=_DARK_PANEL_RAISED,
        ),
    )
