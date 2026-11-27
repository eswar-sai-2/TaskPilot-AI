import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from services.supabase_auth import _friendly_message
import theme


class SecurityAndConfigurationTests(unittest.TestCase):
    def test_no_real_secret_values_in_example_or_source(self):
        secret_markers = (
            "GEMINI_API_KEY=",
            "TASKPILOT_SUPABASE_ANON_KEY=",
            "TASKPILOT_SUPABASE_URL=",
        )
        for path in (ROOT / ".env.example",):
            content = path.read_text(encoding="utf-8")
            for marker in secret_markers:
                if marker in content:
                    remainder = content.split(marker, 1)[1].strip()
                    lines = remainder.splitlines()
                    if marker != "GEMINI_API_KEY=" and lines:
                        suffix = lines[0]
                        self.assertIn("YOUR_", suffix)

        for path in (ROOT / "src").rglob("*"):
            if path.is_file() and path.suffix in (".py", ".toml"):
                content = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotRegex(
                    content,
                    r"(?i)(service_role\s*[=:]\s*[\"'][^\"']+)",
                )

    def test_real_env_files_are_ignored(self):
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", gitignore)
        self.assertIn(".env.*", gitignore)
        self.assertIn("!.env.example", gitignore)

    def test_android_package_identifier_is_explicit(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('bundle_id = "dev.eswars.taskpilot"', pyproject)

    def test_auth_errors_are_user_friendly(self):
        self.assertIn("incorrect", _friendly_message("Invalid login credentials", 400))
        self.assertIn("Wait", _friendly_message("Too many requests", 429))
        self.assertIn("recovery code", _friendly_message("Invalid token", 400))

    def test_light_and_dark_theme_contrast_tokens_exist(self):
        light = theme.build_theme()
        dark = theme.build_dark_theme()
        self.assertIsNotNone(light.color_scheme)
        self.assertIsNotNone(dark.color_scheme)
        self.assertIn("F5F8FC", light.color_scheme.surface)
        self.assertIn("101827", dark.color_scheme.surface)


if __name__ == "__main__":
    unittest.main()
