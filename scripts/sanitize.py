#!/usr/bin/env python3
"""Sanitization gate: keeps secrets, personal data, private files and destructive commands out of git.

Modes:
  --staged          scan staged changes (pre-commit hook)
  --all             scan every tracked file
  --push            pre-push hook: reads refs on stdin; checks pushed commits' author/committer
                    emails and scans the pushed tree

Allow a single deliberate line with the marker `sanitize: allow <reason>` on that line.
Personal allowlists (e.g. your own commit email) live in local git config, never in the repo:
  git config sanitize.allowedEmail "you@example.com"   (repeatable via --add)
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOW_MARKER = "sanitize: allow"

# Files that must never be committed
FORBIDDEN_PATHS = [
    re.compile(p)
    for p in (
        r"(^|/)\.env$",
        r"(^|/)\.env\.(?!example$)[^/]+$",
        r"^PROJECT_OWNER_GUIDE\.md$",
        r"^private/",
        r"\.private\.md$",
        r"^data/",
        r"(^|/)\.agent-runs/",
        r"\.(pem|key|p12|pfx)$",
        r"(^|/)id_(rsa|ed25519)(\.pub)?$",
    )
]

# Secrets
SECRET_PATTERNS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("OpenAI/Anthropic-style key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Apify token", re.compile(r"\bapify_api_[A-Za-z0-9]{20,}")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("credential in URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@]+:(?!replace_me@|\$\{|<)[^\s@/]{6,}@")),
    (
        "hard-coded secret",
        re.compile(
            r"""(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|client[_-]?secret)\b\s*[:=]\s*['"]?(?!replace|your_|<|\$|\{|example|changeme|xxx|none|null|true|false\b)[A-Za-z0-9_\-/+=.]{12,}"""
        ),
    ),
]

# Personal data
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SAFE_EMAIL_RE = re.compile(
    r"(@example\.(com|org|net|invalid)$|\.invalid$|@users\.noreply\.github\.com$|^noreply@anthropic\.com$|^git@github\.com$)",
    re.I,
)
USER_PATH_RE = re.compile(
    r"[A-Za-z]:[\\/]Users[\\/][^\\/\s`'\"]+|(?<![\w./])/(?:home|Users)/[a-z][^/\s`'\"]*|pytest-of-[A-Za-z0-9_.-]+",
    re.I,
)

# Destructive commands: blocked in executable/config files, allowed in prose (docs describe prohibitions)
DESTRUCTIVE_PATTERNS = [
    ("force push", re.compile(r"\bgit\s+push\b[^\n]*\s(--force(?!-with-lease)|-f)\b")),
    ("hard reset", re.compile(r"\bgit\s+reset\s+--hard\b")),
    ("git clean -fdx", re.compile(r"\bgit\s+clean\s+-[a-z]*f[a-z]*d")),
    ("broad rm -rf", re.compile(r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+(/|~|\$HOME|\*|\.\s|\.$)")),
    ("drop database/schema", re.compile(r"(?i)\bDROP\s+(DATABASE|SCHEMA\s+public)\b")),
    ("sandbox bypass", re.compile(r"--dangerously-bypass|danger-full-access|--yolo\b")),
    ("disk wipe", re.compile(r"(?i)\b(format\s+[a-z]:|mkfs\.|dd\s+if=/dev/zero)")),
]
EXECUTABLE_SUFFIXES = {".py", ".sh", ".ps1", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".yml", ".yaml", ".toml", ".json", ".cfg", ".ini"}
EXECUTABLE_NAMES = {"Dockerfile", "Makefile", "pre-commit", "pre-push"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".lock", ".svg"}
SELF = "scripts/sanitize.py"
SELF_TEST = "scripts/test_sanitize.py"


def git(*args: str, input_text: str | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", input=input_text)
    if r.returncode != 0:
        sys.exit(f"sanitize: git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def local_allowed_emails() -> set[str]:
    r = subprocess.run(["git", "config", "--get-all", "sanitize.allowedEmail"], cwd=ROOT, capture_output=True, text=True)
    return {e.strip().lower() for e in r.stdout.splitlines() if e.strip()}


def is_executable(path: str) -> bool:
    p = Path(path)
    return p.suffix in EXECUTABLE_SUFFIXES or p.name in EXECUTABLE_NAMES or path.startswith(".githooks/")


def scan_line(path: str, lineno: int, line: str, allowed_emails: set[str]) -> list[str]:
    if ALLOW_MARKER in line or path in (SELF, SELF_TEST):
        return []
    where = f"{path}:{lineno}"
    found = []
    for name, rx in SECRET_PATTERNS:
        if rx.search(line):
            found.append(f"{where}: possible {name}")
    for m in EMAIL_RE.finditer(line):
        email = m.group(0).lower()
        if not SAFE_EMAIL_RE.search(email) and email not in allowed_emails:
            found.append(f"{where}: personal email address")
    if USER_PATH_RE.search(line):
        found.append(f"{where}: machine-specific user path (leaks a username)")
    if is_executable(path):
        code = re.sub(r"`[^`]*`", "", line)  # backtick-quoted text is documentation, not a command
        for name, rx in DESTRUCTIVE_PATTERNS:
            if rx.search(code):
                found.append(f"{where}: destructive command ({name}); add '{ALLOW_MARKER} <reason>' if deliberate")
    return found


def scan_path(path: str) -> list[str]:
    return [f"{path}: private/sensitive file must not be committed" for rx in FORBIDDEN_PATHS if rx.search(path)][:1]


def scan_staged() -> list[str]:
    errors: list[str] = []
    allowed = local_allowed_emails()
    for path in git("diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines():
        errors += scan_path(path)
    diff = git("diff", "--cached", "--unified=0", "--no-color", "--diff-filter=ACMR")
    path, lineno = "", 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else ""
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) if m else 0
        elif raw.startswith("+") and not raw.startswith("+++") and path:
            if Path(path).suffix not in SKIP_SUFFIXES:
                errors += scan_line(path, lineno, raw[1:], allowed)
            lineno += 1
    return errors


def scan_tree(rev: str = "HEAD") -> list[str]:
    errors: list[str] = []
    allowed = local_allowed_emails()
    files = git("ls-tree", "-r", "--name-only", rev).splitlines()
    for path in files:
        errors += scan_path(path)
        if Path(path).suffix in SKIP_SUFFIXES or path.endswith("package-lock.json"):
            continue
        r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True)
        try:
            text = r.stdout.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            errors += scan_line(path, i, line, allowed)
    return errors


def scan_push(stdin: str) -> list[str]:
    errors: list[str] = []
    allowed = local_allowed_emails()
    zero = "0" * 40
    for line in stdin.splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[1] == zero:
            continue
        local_sha, remote_sha = parts[1], parts[3]
        known = remote_sha != zero and subprocess.run(
            ["git", "cat-file", "-e", f"{remote_sha}^{{commit}}"], cwd=ROOT, capture_output=True
        ).returncode == 0
        # New branch, or remote history unknown locally (e.g. after a rewrite): scan all pushed commits.
        rng = f"{remote_sha}..{local_sha}" if known else local_sha
        for row in git("log", "--format=%h%x09%ae%x09%ce", rng).splitlines():
            sha, author, committer = row.split("\t")
            for email in {author.lower(), committer.lower()}:
                if not SAFE_EMAIL_RE.search(email) and email not in allowed:
                    errors.append(f"commit {sha}: author/committer email is not private (use your GitHub noreply address)")
        errors += scan_tree(local_sha)
    return errors


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--push", action="store_true")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    errors = scan_staged() if a.staged else scan_tree() if a.all else scan_push(sys.stdin.read())
    if errors:
        print("\n".join(f"sanitize: {e}" for e in dict.fromkeys(errors)))
        print(f"sanitize: BLOCKED ({len(set(errors))} finding(s)). Remove the data, or mark a deliberate line with '{ALLOW_MARKER} <reason>'.")
        sys.exit(1)
    print("sanitize: ok")


if __name__ == "__main__":
    main()
