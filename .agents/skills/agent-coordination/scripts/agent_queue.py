#!/usr/bin/env python3
"""Repository-backed task queue helper for Claude Code <-> Codex coordination.

Uses only the Python standard library. Run it from the repository root (it also
works from subdirectories, because it locates the root via .git).

Task cards:     docs/AGENT_QUEUE/<ID>.md   (frontmatter = state, body = append-only log)
Handoff thread: docs/HANDOFFS/<ID>-<slug>.md

The lifecycle and the rule for who may move what are defined in
references/protocol.md. TRANSITIONS below must stay in sync with that table.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

AGENTS = ("claude", "codex")
ACTORS = AGENTS + ("user",)
STATUSES = (
    "proposed", "awaiting_approval", "ready", "assigned", "acknowledged",
    "plan_proposed", "in_progress", "blocked", "review_requested",
    "under_review", "changes_requested", "accepted", "completed", "cancelled",
)
TERMINAL = ("completed", "cancelled")
ACTIVE = tuple(s for s in STATUSES if s not in TERMINAL)
STALE_DAYS = 3

# (from, to) -> roles allowed. Roles: requester, owner, reviewer, user.
TRANSITIONS: dict[tuple[str, str], set[str]] = {
    ("proposed", "awaiting_approval"): {"requester"},
    ("awaiting_approval", "proposed"): {"requester", "user"},
    ("awaiting_approval", "ready"): {"user"},
    ("ready", "assigned"): {"requester", "user"},
    ("assigned", "acknowledged"): {"owner"},
    ("acknowledged", "plan_proposed"): {"owner"},
    ("acknowledged", "in_progress"): {"owner"},  # only if plan_required: false
    ("plan_proposed", "in_progress"): {"requester", "user"},
    ("plan_proposed", "acknowledged"): {"requester", "user"},
    ("blocked", "acknowledged"): {"owner"},
    ("blocked", "in_progress"): {"owner"},
    ("in_progress", "review_requested"): {"owner"},
    ("review_requested", "under_review"): {"reviewer"},
    ("under_review", "changes_requested"): {"reviewer"},
    ("under_review", "accepted"): {"reviewer"},
    ("changes_requested", "in_progress"): {"owner"},
    ("accepted", "completed"): {"user"},
    ("completed", "assigned"): {"user", "requester"},  # reopen
}
for _s in ("assigned", "acknowledged", "plan_proposed", "in_progress", "changes_requested"):
    TRANSITIONS[(_s, "blocked")] = {"owner"}
for _s in ACTIVE:
    TRANSITIONS.setdefault((_s, "assigned"), set()).add("user")  # reassign
    TRANSITIONS[(_s, "cancelled")] = {"user"}

FIELD_ORDER = (
    "id", "title", "status", "requested_by", "owner", "reviewer", "priority",
    "depends_on", "branch", "handoff", "plan_required", "created_at", "updated_at",
)
LOG_HEADER = "## Activity log (append-only)"


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def repo_root() -> Path:
    p = Path.cwd().resolve()
    for cand in (p, *p.parents):
        if (cand / ".git").exists():
            return cand
    die("not inside a git repository")
    raise AssertionError


ROOT = repo_root()
QUEUE = ROOT / "docs" / "AGENT_QUEUE"
HANDOFFS = ROOT / "docs" / "HANDOFFS"
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "handoff_template.md"
ID_RE = re.compile(r"^[A-Z]+-\d{3,}$")


def parse(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text.replace("\r\n", "\n"), re.S)
    if not m:
        raise ValueError(f"{path.name}: missing frontmatter")
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2)


def write(path: Path, meta: dict[str, str], body: str) -> None:
    keys = [k for k in FIELD_ORDER if k in meta] + [k for k in meta if k not in FIELD_ORDER]
    fm = "\n".join(f"{k}: {meta[k]}".rstrip() for k in keys)
    path.write_text(f"---\n{fm}\n---\n{body}", encoding="utf-8", newline="\n")


def card_path(task_id: str) -> Path:
    p = QUEUE / f"{task_id}.md"
    if not p.exists():
        die(f"no task card {p.relative_to(ROOT)}")
    return p


def cards() -> list[tuple[Path, dict[str, str]]]:
    out = []
    for p in sorted(QUEUE.glob("*.md")):
        if ID_RE.match(p.stem):
            out.append((p, parse(p)[0]))
    return out


def log_line(actor: str, by: str | None, frm: str, to: str, note: str) -> str:
    who = actor if not by or by == actor else f"{actor} (recorded by {by})"
    note = " ".join(note.split())
    return f"- {now()} | {who} | {frm} -> {to} | {note}\n"


def roles_of(meta: dict[str, str], actor: str) -> set[str]:
    roles = set()
    if actor == "user":
        roles.add("user")
    if meta.get("requested_by") == actor:
        roles.add("requester")
    if meta.get("owner") == actor:
        roles.add("owner")
    if meta.get("reviewer") == actor:
        roles.add("reviewer")
    return roles


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "task"


# ---------------------------------------------------------------- commands

def cmd_new(a: argparse.Namespace) -> None:
    prefix = a.prefix.upper()
    if not re.fullmatch(r"[A-Z]+", prefix):
        die("prefix must be letters only, e.g. BE, FE, COORD")
    QUEUE.mkdir(parents=True, exist_ok=True)
    HANDOFFS.mkdir(parents=True, exist_ok=True)
    nums = [int(p.stem.split("-")[1]) for p in QUEUE.glob(f"{prefix}-*.md") if ID_RE.match(p.stem)]
    task_id = f"{prefix}-{(max(nums) + 1) if nums else 1:03d}"
    handoff = HANDOFFS / f"{task_id}-{slugify(a.title)}.md"
    ts = now()
    meta = {
        "id": task_id, "title": a.title, "status": "proposed",
        "requested_by": a.by, "owner": a.owner, "reviewer": a.reviewer,
        "priority": a.priority, "depends_on": a.depends_on or "", "branch": a.branch or "",
        "handoff": handoff.relative_to(ROOT).as_posix(),
        "plan_required": "false" if a.no_plan else "true",
        "created_at": ts, "updated_at": ts,
    }
    rel_handoff = f"../HANDOFFS/{handoff.name}"
    body = (
        f"\n# {task_id}: {a.title}\n\n"
        f"Status card. Brief, plan, report and review: [{handoff.name}]({rel_handoff}).\n\n"
        f"{LOG_HEADER}\n\n"
        + log_line(a.by, None, "(new)", "proposed", "Task created.")
    )
    write(QUEUE / f"{task_id}.md", meta, body)
    tpl = TEMPLATE.read_text(encoding="utf-8")
    handoff.write_text(tpl.format(**meta), encoding="utf-8", newline="\n")
    print(task_id)
    print(f"  card:    {(QUEUE / f'{task_id}.md').relative_to(ROOT).as_posix()}")
    print(f"  handoff: {meta['handoff']}")


def cmd_move(a: argparse.Namespace) -> None:
    path = card_path(a.id)
    meta, body = parse(path)
    frm, to = meta.get("status", ""), a.status
    if to not in STATUSES:
        die(f"unknown status '{to}'. Valid: {', '.join(STATUSES)}")
    allowed = TRANSITIONS.get((frm, to))
    if allowed is None:
        nxt = sorted({t for (f, t) in TRANSITIONS if f == frm})
        die(f"{a.id}: '{frm}' -> '{to}' is not a valid transition. From '{frm}' you may go to: {', '.join(nxt) or '(none)'}."
            " Re-read the card; another session may have moved it.")
    if a.actor == "user" and not a.by:
        die("recording a user decision requires --by <agent> and a --note quoting the user")
    if not (roles_of(meta, a.actor) & allowed):
        die(f"{a.id}: '{a.actor}' may not move {frm} -> {to} (allowed roles: {', '.join(sorted(allowed))};"
            f" requester={meta.get('requested_by')}, owner={meta.get('owner')}, reviewer={meta.get('reviewer')})")
    if (frm, to) == ("acknowledged", "in_progress") and meta.get("plan_required", "true") != "false":
        die(f"{a.id}: plan_required is true. Move to plan_proposed and wait for approval.")
    if frm == "completed" and to == "assigned" and not a.note.startswith("REOPEN:"):
        die("reopening requires a note starting with 'REOPEN:'")
    if not a.note.strip():
        die("--note is required: say what evidence supports this transition")
    if a.owner:
        if to != "assigned":
            die("--owner can only be changed on a move to 'assigned'")
        meta["owner"] = a.owner
    meta["status"] = to
    meta["updated_at"] = now()
    if not body.endswith("\n"):
        body += "\n"
    body += log_line(a.actor, a.by, frm, to, a.note)
    write(path, meta, body)
    print(f"{a.id}: {frm} -> {to}")


def cmd_note(a: argparse.Namespace) -> None:
    if a.actor == "user" and not a.by:
        die("recording a user note requires --by <agent>")
    path = card_path(a.id)
    meta, body = parse(path)
    meta["updated_at"] = now()
    if not body.endswith("\n"):
        body += "\n"
    body += log_line(a.actor, a.by, meta["status"], meta["status"], a.note)
    write(path, meta, body)
    print(f"{a.id}: note added")


def cmd_list(a: argparse.Namespace) -> None:
    rows = []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=STALE_DAYS)
    for _, m in cards():
        if a.mine and a.mine not in (m.get("owner"), m.get("reviewer"), m.get("requested_by")):
            continue
        if not a.all and m.get("status") in TERMINAL:
            continue
        stale = ""
        try:
            upd = dt.datetime.strptime(m.get("updated_at", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            if m.get("status") in ACTIVE and upd < cutoff:
                stale = "STALE"
        except ValueError:
            stale = "bad-date"
        if a.stale and not stale:
            continue
        nxt = ""
        if a.mine:
            st = m.get("status", "")
            mine = roles_of(m, a.mine)
            opts = sorted(t for (f, t), r in TRANSITIONS.items() if f == st and mine & r)
            nxt = ",".join(opts)
        rows.append((m.get("id", "?"), m.get("status", "?"), m.get("owner", "?"),
                     m.get("reviewer", "?"), m.get("priority", ""), m.get("updated_at", ""), stale, nxt, m.get("title", "")))
    if not rows:
        print("(no matching tasks)")
        return
    hdr = ("ID", "STATUS", "OWNER", "REVIEWER", "PRI", "UPDATED", "FLAG", "YOU-CAN-MOVE-TO" if a.mine else "", "TITLE")
    widths = [max(len(str(r[i])) for r in rows + [hdr]) for i in range(len(hdr))]
    for r in [hdr] + rows:
        print("  ".join(str(c).ljust(widths[i]) for i, c in enumerate(r)).rstrip())


def cmd_show(a: argparse.Namespace) -> None:
    print(card_path(a.id).read_text(encoding="utf-8"))


def cmd_validate(_: argparse.Namespace) -> None:
    problems = []
    for p in sorted(QUEUE.glob("*.md")):
        if not ID_RE.match(p.stem):
            continue
        try:
            m, body = parse(p)
        except ValueError as e:
            problems.append(str(e))
            continue
        for k in FIELD_ORDER:
            if k not in m:
                problems.append(f"{p.name}: missing field '{k}'")
        if m.get("id") != p.stem:
            problems.append(f"{p.name}: id '{m.get('id')}' does not match filename")
        if m.get("status") not in STATUSES:
            problems.append(f"{p.name}: invalid status '{m.get('status')}'")
        for k in ("requested_by", "owner", "reviewer"):
            if m.get(k) not in ACTORS:
                problems.append(f"{p.name}: {k} '{m.get(k)}' not one of {ACTORS}")
        if LOG_HEADER not in body:
            problems.append(f"{p.name}: missing '{LOG_HEADER}'")
        h = m.get("handoff", "")
        if h and not (ROOT / h).exists():
            problems.append(f"{p.name}: handoff file '{h}' not found")
        last = [ln for ln in body.splitlines() if ln.startswith("- ") and " -> " in ln]
        if last and not last[-1].split(" | ")[2].strip().endswith(f"-> {m.get('status')}"):
            problems.append(f"{p.name}: last log entry does not end at current status '{m.get('status')}'")
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(f"ok: {len(cards())} task card(s) valid")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new", help="create a task card + handoff file")
    n.add_argument("--prefix", required=True)
    n.add_argument("--title", required=True)
    n.add_argument("--by", required=True, choices=ACTORS)
    n.add_argument("--owner", required=True, choices=ACTORS)
    n.add_argument("--reviewer", required=True, choices=ACTORS)
    n.add_argument("--priority", default="P2", choices=("P0", "P1", "P2", "P3"))
    n.add_argument("--depends-on", default="")
    n.add_argument("--branch", default="")
    n.add_argument("--no-plan", action="store_true", help="plan_required: false (trivial tasks only)")
    n.set_defaults(fn=cmd_new)

    mv = sub.add_parser("move", help="transition a task to a new status")
    mv.add_argument("id")
    mv.add_argument("status")
    mv.add_argument("--actor", required=True, choices=ACTORS)
    mv.add_argument("--by", choices=AGENTS, help="agent recording a user decision")
    mv.add_argument("--note", required=True)
    mv.add_argument("--owner", choices=ACTORS, help="new owner (only on move to assigned)")
    mv.set_defaults(fn=cmd_move)

    nt = sub.add_parser("note", help="append a log entry without changing status")
    nt.add_argument("id")
    nt.add_argument("--actor", required=True, choices=ACTORS)
    nt.add_argument("--by", choices=AGENTS)
    nt.add_argument("--note", required=True)
    nt.set_defaults(fn=cmd_note)

    ls = sub.add_parser("list", help="list tasks")
    ls.add_argument("--mine", choices=ACTORS)
    ls.add_argument("--stale", action="store_true")
    ls.add_argument("--all", action="store_true", help="include completed/cancelled")
    ls.set_defaults(fn=cmd_list)

    sh = sub.add_parser("show", help="print a task card")
    sh.add_argument("id")
    sh.set_defaults(fn=cmd_show)

    va = sub.add_parser("validate", help="check all task cards")
    va.set_defaults(fn=cmd_validate)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
