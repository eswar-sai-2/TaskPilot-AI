"""Pure validation for account registration fields."""

import re

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_signup(
    full_name: str, email: str, password: str, confirm_password: str
) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not full_name.strip():
        errors["full_name"] = "Enter your full name."
    elif len(full_name.strip()) > 80:
        errors["full_name"] = "Name must be 80 characters or fewer."

    if not EMAIL_PATTERN.fullmatch(email.strip()):
        errors["email"] = "Enter a valid email address."

    if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors["password"] = "Use at least 8 characters with a letter and a number."

    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."
    return errors
