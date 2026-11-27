"""Brief in-context feedback for completed or failed actions."""

import flet as ft


def show_message(message: str) -> None:
    ft.context.page.show_dialog(ft.SnackBar(ft.Text(message)))
