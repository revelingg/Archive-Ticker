#!/usr/bin/env python3
"""Tests for sanitize.py line and path checks (stdlib unittest). Run: python scripts/test_sanitize.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sanitize import scan_line, scan_path  # noqa: E402

FAKE_GH = "ghp_" + "a" * 36
FAKE_SK = "sk-ant-" + "b" * 30
FAKE_APIFY = "apify_api_" + "c" * 30


def hits(path: str, line: str, allowed=frozenset()) -> list[str]:
    return scan_line(path, 1, line, set(allowed))


class Secrets(unittest.TestCase):
    def test_tokens_blocked(self):
        for tok in (FAKE_GH, FAKE_SK, FAKE_APIFY, "AKIA" + "ABCDEFGHIJKLMNOP"):
            self.assertTrue(hits("app/x.py", f"t = '{tok}'"), tok[:6])

    def test_password_assignment_blocked_but_placeholders_allowed(self):
        self.assertTrue(hits("app/x.py", "password = 'Sup3rS3cretValue99'"))
        self.assertFalse(hits(".env.example", "SECRET_KEY=replace_with_a_random_secret"))
        self.assertFalse(hits(".env.example", "DATABASE_URL=postgresql+psycopg://app_user:replace_me@localhost:5432/db"))

    def test_credential_in_url_blocked(self):
        self.assertTrue(hits("docs/x.md", "postgresql://app:realPassw0rd@db/x"))


class PersonalData(unittest.TestCase):
    def test_personal_email_blocked_safe_emails_allowed(self):
        self.assertTrue(hits("docs/x.md", "contact jane.doe@gmail.com"))
        self.assertFalse(hits("x.py", "noreply@anthropic.com"))
        self.assertFalse(hits("x.py", "test@example.invalid"))
        self.assertFalse(hits("x.py", "123+someone@users.noreply.github.com"))
        self.assertFalse(hits("x.md", "me@mine.org", allowed={"me@mine.org"}))

    def test_user_paths_blocked_urls_allowed(self):
        self.assertTrue(hits("docs/x.md", r"C:\Users\alice\project"))
        self.assertTrue(hits("docs/x.md", "pytest-of-alice"))
        self.assertFalse(hits("docs/x.md", "https://ads.google.com/home/tools"))


class Destructive(unittest.TestCase):
    def test_blocked_in_executables(self):
        for cmd in ("git push --force origin main", "git reset --hard HEAD~1", "rm -rf /", "DROP DATABASE prod", "codex --sandbox danger-full-access"):
            self.assertTrue(hits("scripts/x.sh", cmd), cmd)

    def test_allowed_in_prose_and_with_marker(self):
        self.assertFalse(hits("AGENTS.md", "Never run git reset --hard or force-push."))
        self.assertFalse(hits("scripts/x.sh", "git push --force  # sanitize: allow history rewrite approved by owner"))
        self.assertFalse(hits("scripts/x.sh", "git push --force-with-lease"))
        self.assertFalse(hits("scripts/x.py", "Sandbox is never `danger-full-access` or the bypass flags."))
        self.assertTrue(hits("scripts/x.py", 'cmd = ["codex", "--sandbox", "danger-full-access"]'))


class Paths(unittest.TestCase):
    def test_private_files_blocked(self):
        for p in (".env", "frontend/.env.local", "PROJECT_OWNER_GUIDE.md", "data/imports/x.csv", "private/notes.md", "keys/server.pem"):
            self.assertTrue(scan_path(p), p)

    def test_normal_files_allowed(self):
        for p in (".env.example", "docs/README.md", "backend/app/main.py"):
            self.assertFalse(scan_path(p), p)


if __name__ == "__main__":
    unittest.main()
