#!/usr/bin/env python3
"""Docs lint: keeps the Markdown docs connected and current.

Fails on: broken relative links, backticked repo paths that do not exist, docs missing
from the docs/README.md index, and focused docs without a dated Status header.
Warns (or fails with --strict) when staged code changes come without doc changes.

Usage: python scripts/check_docs.py [--staged] [--strict]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
# Historical records keep their original references; they are not linted for staleness.
HISTORICAL = {DOCS / "AGENT_QUEUE", DOCS / "HANDOFFS"}
# data/ and private/ hold gitignored research and owner material, not repo docs.
SKIP_DIRS = {".git", "node_modules", ".agent-runs", ".venv", "venv", "__pycache__", ".next", "data", "private"}
PRIVATE = {"PROJECT_OWNER_GUIDE.md"}
# Docs exempt from the Status header: indexes, logs, and the long-form source documents.
NO_HEADER = {"README.md", "SPECIFICATION.md", "DECISIONS.md", "DEVELOPMENT_LOG.md"}
# Logs describe the past, so their path mentions are not checked (their links still are).
LOGS = {"DECISIONS.md", "DEVELOPMENT_LOG.md"}
STATUS_RE = re.compile(r"\*\*Status:?\*\*.*Last reviewed:\s*\d{4}-\d{2}-\d{2}", re.I)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
PATH_RE = re.compile(r"`((?:docs|\.agents|\.claude|scripts|\.githooks|backend|frontend)/[^`\s]+|[A-Z_]+\.md)`")
# backend/ and frontend/ refs are checked only when they name a file; a line containing
# "planned" may mention files that do not exist yet.
PLANNED_RE = re.compile(r"\bplanned\b", re.I)
CODE_DIRS = ("backend/", "frontend/")
# Machine-specific paths leak usernames into a public repo; never allow them in docs.
PERSONAL_RE = re.compile(r"[A-Za-z]:[\\/]Users[\\/][^\\/\s`]+|(?<![\w./])/(?:home|Users)/[a-z][^/\s`]*|pytest-of-[A-Za-z0-9_.-]+", re.I)


def md_files() -> list[Path]:
    out = []
    for p in ROOT.rglob("*.md"):
        rel = p.relative_to(ROOT)
        if set(rel.parts) & SKIP_DIRS or p.name in PRIVATE:
            continue
        if any(h in p.parents for h in HISTORICAL):
            continue
        out.append(p)
    return sorted(out)


def strip_code_blocks(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check_links_and_paths(p: Path, text: str) -> list[str]:
    errs = []
    for m in PERSONAL_RE.finditer(text):
        errs.append(f"{p.relative_to(ROOT)}: machine-specific user path (leaks a username) -> {m.group(0)}")
    body = strip_code_blocks(text)
    for target in LINK_RE.findall(body):
        if re.match(r"^[a-z]+:", target) or target.startswith("#") or "{" in target:
            continue
        path = target.split("#", 1)[0]
        if path and not (p.parent / path).resolve().exists():
            errs.append(f"{p.relative_to(ROOT)}: broken link -> {target}")
    if p.name in LOGS and p.parent == DOCS:
        return errs
    refs = [r for line in body.splitlines() if not PLANNED_RE.search(line) for r in PATH_RE.findall(line)]
    for ref in refs:
        if any(c in ref for c in "<>*{}$") or ref.endswith("..."):
            continue
        if ref.startswith(CODE_DIRS) and "." not in ref.rsplit("/", 1)[-1]:
            continue
        candidates = [ROOT / ref.rstrip("/"), p.parent / ref]
        if not any(c.exists() for c in candidates):
            errs.append(f"{p.relative_to(ROOT)}: referenced path not found -> {ref}")
    return errs


def check_index() -> list[str]:
    index = DOCS / "README.md"
    if not index.exists():
        return ["docs/README.md (the docs index) is missing"]
    text = index.read_text(encoding="utf-8")
    errs = []
    for p in sorted(DOCS.iterdir()):
        name = p.name + ("/" if p.is_dir() else "")
        if p.name == "README.md" or (p.is_file() and p.suffix != ".md"):
            continue
        if f"({name}" not in text and f"({p.name})" not in text:
            errs.append(f"docs/README.md: not indexed -> docs/{name}")
    return errs


def check_headers() -> list[str]:
    errs = []
    for p in sorted(DOCS.glob("*.md")):
        if p.name in NO_HEADER:
            continue
        head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:12])
        if not STATUS_RE.search(head):
            errs.append(f"docs/{p.name}: needs a '**Status:** ... Last reviewed: YYYY-MM-DD' line near the top")
    return errs


def staged_code_without_docs() -> list[str]:
    r = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=ROOT, capture_output=True, text=True)
    files = r.stdout.split()
    code = [f for f in files if f.startswith(CODE_DIRS)]
    docs = [f for f in files if f.endswith(".md")]
    if code and not docs:
        return [f"staged code changes ({len(code)} files) with no doc changes: update the relevant doc "
                "or state 'docs: none needed (reason)' in the task's completion report"]
    return []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--staged", action="store_true", help="also check staged code changes have doc changes")
    ap.add_argument("--strict", action="store_true", help="treat the staged-code warning as an error")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    # Hard checks
    errors = check_index() + check_headers()
    for p in md_files():
        errors += check_links_and_paths(p, p.read_text(encoding="utf-8"))

    # Soft check: code without docs
    warnings = staged_code_without_docs() if a.staged else []
    if a.strict:
        errors, warnings = errors + warnings, []

    for w in warnings:
        print(f"warning: {w}")
    if errors:
        print("\n".join(f"error: {e}" for e in errors))
        print(f"docs lint: {len(errors)} error(s)")
        sys.exit(1)
    print(f"docs lint: ok ({len(md_files())} files checked)")


if __name__ == "__main__":
    main()
