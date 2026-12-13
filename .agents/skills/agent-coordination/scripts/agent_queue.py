#!/usr/bin/env python3
"""Repository-backed task queue helper for Claude Code <-> Codex coordination.

Uses only the Python standard library. Run it from the repository root (it also
works from subdirectories, because it locates the root via .git).

Task cards:     docs/AGENT_QUEUE/<ID>.md         (frontmatter = state, body = append-only log)
Handoff thread: docs/HANDOFFS/<ID>-<slug>.md
Decision log:   docs/AGENT_QUEUE/DECISION_LOG.md (delegated decisions + escalations, append-only)

The lifecycle, the authority model, and the rule for who may move what are defined in
references/protocol.md. TRANSITIONS below must stay in sync with that table.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

AGENTS = ("claude", "codex")
ACTORS = AGENTS + ("user",)
DELEGATE = "claude"  # agent holding the user's delegated authority for routine decisions
STATUSES = (
    "proposed", "awaiting_approval", "ready", "assigned", "acknowledged",
    "plan_proposed", "in_progress", "blocked", "review_requested",
    "under_review", "changes_requested", "accepted", "completed", "cancelled",
)
TERMINAL = ("completed", "cancelled")
ACTIVE = tuple(s for s in STATUSES if s not in TERMINAL)
STALE_DAYS = 3
MIN_RATIONALE = 20  # characters; delegated decisions must explain themselves

# (from, to) -> roles allowed. Roles: requester, owner, reviewer, user, delegate.
# "delegate" = DELEGATE acting on the user's standing authority. It applies only while the
# card's decision_level is "delegated".
TRANSITIONS: dict[tuple[str, str], set[str]] = {
    ("proposed", "awaiting_approval"): {"requester"},
    ("awaiting_approval", "proposed"): {"requester", "user", "delegate"},
    ("awaiting_approval", "ready"): {"user", "delegate"},
    ("ready", "assigned"): {"requester", "user", "delegate"},
    ("assigned", "acknowledged"): {"owner"},
    ("acknowledged", "plan_proposed"): {"owner"},
    ("acknowledged", "in_progress"): {"owner"},  # only if plan_required: false
    ("plan_proposed", "in_progress"): {"requester", "user", "delegate"},
    ("plan_proposed", "acknowledged"): {"requester", "user", "delegate"},
    # Leaving `blocked`: the owner may only return to the state recorded in resume_to (F2).
    ("blocked", "assigned"): {"owner"},
    ("blocked", "acknowledged"): {"owner"},
    ("blocked", "plan_proposed"): {"owner"},
    ("blocked", "in_progress"): {"owner"},
    ("in_progress", "review_requested"): {"owner"},
    ("review_requested", "under_review"): {"reviewer"},
    ("under_review", "changes_requested"): {"reviewer"},
    ("under_review", "accepted"): {"reviewer"},
    ("changes_requested", "in_progress"): {"owner"},
    ("accepted", "completed"): {"user", "delegate"},
    ("completed", "assigned"): {"user", "requester", "delegate"},  # reopen
}
for _s in ("assigned", "acknowledged", "plan_proposed", "in_progress", "changes_requested"):
    TRANSITIONS[(_s, "blocked")] = {"owner"}
# Reassignment applies only to tasks already approved and assigned. It can never skip `ready` (F3).
REASSIGNABLE = ("assigned", "acknowledged", "plan_proposed", "in_progress", "blocked",
                "review_requested", "under_review", "changes_requested", "accepted")
for _s in REASSIGNABLE:
    TRANSITIONS.setdefault((_s, "assigned"), set()).update({"user", "delegate"})
for _s in ACTIVE:
    TRANSITIONS[(_s, "cancelled")] = {"user", "delegate"}

# Decisions: when an agent makes one of these moves, it is copied to the decision log.
# On an escalated card (decision_level: user), only the user may make them.
DECISIONS = {
    ("awaiting_approval", "ready"), ("awaiting_approval", "proposed"),
    ("plan_proposed", "in_progress"), ("plan_proposed", "acknowledged"),
    ("accepted", "completed"), ("completed", "assigned"),
} | {(s, "cancelled") for s in ACTIVE} | {(s, "assigned") for s in REASSIGNABLE}
USER_ONLY_WHEN_ESCALATED = DECISIONS - {("awaiting_approval", "proposed")}  # requester may still revise
# Review outcomes are always logged as decisions, but stay with the reviewer even on escalated cards.
REVIEW_OUTCOMES = {("under_review", "accepted"), ("under_review", "changes_requested")}
# The owner may never approve its own plan or accept its own work.
NO_SELF = {("plan_proposed", "in_progress"), ("plan_proposed", "acknowledged")} | REVIEW_OUTCOMES

FIELD_ORDER = (
    "id", "title", "status", "requested_by", "owner", "reviewer", "priority",
    "decision_level", "depends_on", "branch", "handoff", "plan_required", "resume_to",
    "created_at", "updated_at",
)
OPTIONAL_FIELDS = ("decision_level", "resume_to")  # absent decision_level = delegated
REQUIRED_FIELDS = tuple(f for f in FIELD_ORDER if f not in OPTIONAL_FIELDS)
# Where an owner may resume after `blocked`: work authorized for implementation resumes
# implementation; anything earlier returns to the same pre-approval state.
RESUME_TO = {"in_progress": "in_progress", "changes_requested": "in_progress",
             "plan_proposed": "plan_proposed", "acknowledged": "acknowledged", "assigned": "assigned"}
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
DECISION_LOG = QUEUE / "DECISION_LOG.md"
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "handoff_template.md"
ID_RE = re.compile(r"^[A-Z]+-\d{3,}$")
DECISION_LOG_HEADER = """# Decision log (delegated decisions and escalations)

Append-only. The queue helper writes these entries automatically whenever an agent:

- approves a task,
- approves or returns a plan,
- accepts or returns work,
- closes, cancels, reassigns, or reopens a task, or
- escalates a task to the user.

The user reviews this file at their convenience. To overturn a decision, tell Claude;
the reversal is logged as a new entry. Material decisions also get a record in
`docs/DECISIONS.md`.

| Time (UTC) | Task | Decision | By | Rationale |
|---|---|---|---|---|
"""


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
    if not ID_RE.match(task_id):
        die(f"'{task_id}' is not a task ID like BE-001")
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


def level(meta: dict[str, str]) -> str:
    return meta.get("decision_level") or "delegated"


def clean(note: str) -> str:
    return " ".join(note.split())


def who(actor: str, by: str | None, delegated: bool = False) -> str:
    if by and by != actor:
        return f"{actor} (recorded by {by})"
    return f"{actor} (delegated)" if delegated else actor


def log_line(actor_label: str, frm: str, to: str, note: str) -> str:
    return f"- {now()} | {actor_label} | {frm} -> {to} | {clean(note)}\n"


def append_body(path: Path, meta: dict[str, str], body: str, line: str) -> None:
    meta["updated_at"] = now()
    if not body.endswith("\n"):
        body += "\n"
    write(path, meta, body + line)


def record_decision(task_id: str, decision: str, by: str, rationale: str) -> None:
    if not DECISION_LOG.exists():
        DECISION_LOG.write_text(DECISION_LOG_HEADER, encoding="utf-8", newline="\n")
    cell = clean(rationale).replace("|", "\\|")
    with DECISION_LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {now()} | {task_id} | {decision} | {by} | {cell} |\n")


def roles_of(meta: dict[str, str], actor: str) -> set[str]:
    roles = set()
    if actor == "user":
        roles.add("user")
    if actor == DELEGATE and level(meta) == "delegated":
        roles.add("delegate")
    if meta.get("requested_by") == actor:
        roles.add("requester")
    if meta.get("owner") == actor:
        roles.add("owner")
    if meta.get("reviewer") == actor:
        roles.add("reviewer")
    return roles


def current_branch() -> str:
    try:
        r = subprocess.run(["git", "branch", "--show-current"], cwd=ROOT,
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "task"


# ---------------------------------------------------------------- commands

def cmd_new(a: argparse.Namespace) -> None:
    prefix = a.prefix.upper()
    if not re.fullmatch(r"[A-Z]+", prefix):
        die("prefix must be letters only, e.g. BE, FE, COORD")
    if a.owner == a.reviewer and a.owner != "user":
        die("owner and reviewer must differ: an agent may not review its own work")
    QUEUE.mkdir(parents=True, exist_ok=True)
    HANDOFFS.mkdir(parents=True, exist_ok=True)
    nums = [int(p.stem.split("-")[1]) for p in QUEUE.glob(f"{prefix}-*.md") if ID_RE.match(p.stem)]
    task_id = f"{prefix}-{(max(nums) + 1) if nums else 1:03d}"
    handoff = HANDOFFS / f"{task_id}-{slugify(a.title)}.md"
    ts = now()
    meta = {
        "id": task_id, "title": a.title, "status": "proposed",
        "requested_by": a.by, "owner": a.owner, "reviewer": a.reviewer,
        "priority": a.priority, "decision_level": "user" if a.escalate else "delegated",
        "depends_on": a.depends_on or "", "branch": a.branch or current_branch(),
        "handoff": handoff.relative_to(ROOT).as_posix(),
        "plan_required": "false" if a.no_plan else "true",
        "created_at": ts, "updated_at": ts,
    }
    rel_handoff = f"../HANDOFFS/{handoff.name}"
    body = (
        f"\n# {task_id}: {a.title}\n\n"
        f"Status card. Brief, plan, report and review: [{handoff.name}]({rel_handoff}).\n\n"
        f"{LOG_HEADER}\n\n"
        + log_line(a.by, "(new)", "proposed", "Task created.")
    )
    write(QUEUE / f"{task_id}.md", meta, body)
    tpl = TEMPLATE.read_text(encoding="utf-8")
    handoff.write_text(tpl.format(**meta), encoding="utf-8", newline="\n")
    if a.escalate:
        record_decision(task_id, "ESCALATED at creation", a.by, a.escalate)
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
    roles = roles_of(meta, a.actor)
    if not (roles & allowed):
        hint = ""
        if "delegate" in allowed and a.actor == DELEGATE and level(meta) == "user":
            hint = " This card is ESCALATED (decision_level: user): only the user may make this decision."
        die(f"{a.id}: '{a.actor}' may not move {frm} -> {to} (allowed roles: {', '.join(sorted(allowed))};"
            f" requester={meta.get('requested_by')}, owner={meta.get('owner')}, reviewer={meta.get('reviewer')},"
            f" decision_level={level(meta)}).{hint}")
    # An owner RESUME from `blocked` returns to the state recorded in resume_to, with the
    # same owner. It is not a decision. Anything else leaving `blocked` (a reassignment or a
    # cancellation) is judged by the normal role and decision rules.
    is_resume = (frm == "blocked" and "owner" in roles and to == meta.get("resume_to", "")
                 and not a.owner)
    if frm == "blocked" and to in ("acknowledged", "plan_proposed", "in_progress") and not is_resume:
        die(f"{a.id}: a blocked task resumes only to '{meta.get('resume_to') or '(unknown)'}', "
            f"the state it was authorized to be in, not '{to}'")
    if frm == "blocked" and to == "assigned" and not is_resume and not (roles & {"user", "delegate"}):
        die(f"{a.id}: only the delegate or the user may reassign a blocked task; the owner may only "
            f"resume to '{meta.get('resume_to') or '(unknown)'}'")
    if (frm, to) in USER_ONLY_WHEN_ESCALATED and level(meta) == "user" and a.actor != "user" and not is_resume:
        die(f"{a.id}: card is ESCALATED (decision_level: user). Only the user may move {frm} -> {to}.")
    if (frm, to) in NO_SELF and a.actor == meta.get("owner") and a.actor != "user":
        die(f"{a.id}: the owner ({a.actor}) may not approve its own plan or review its own work")
    if (frm, to) == ("acknowledged", "in_progress") and meta.get("plan_required", "true") != "false":
        die(f"{a.id}: plan_required is true. Move to plan_proposed and wait for approval.")
    if frm == "completed" and to == "assigned" and not a.note.startswith("REOPEN:"):
        die("reopening requires a note starting with 'REOPEN:'")
    if not a.note.strip():
        die("--note is required: say what evidence supports this transition")
    is_decision = ((frm, to) in DECISIONS or (frm, to) in REVIEW_OUTCOMES) and not is_resume
    # Labelled "(delegated)" only when the delegate role alone is what authorizes this move.
    delegated = a.actor == DELEGATE and "delegate" in roles and not (roles & (allowed - {"delegate"}))
    if is_decision and a.actor != "user" and len(clean(a.note)) < MIN_RATIONALE:
        die(f"this is a decision: --note must give a rationale (at least {MIN_RATIONALE} characters)")
    if a.owner:
        if to != "assigned":
            die("--owner can only be changed on a move to 'assigned'")
        if not (roles & {"user", "delegate"}):
            die("only the delegate or the user may change a task's owner")
        if a.owner == meta.get("reviewer") and a.owner != "user":
            die("new owner may not be the task's reviewer")
        meta["owner"] = a.owner
    if a.branch:
        meta["branch"] = a.branch
    if to == "blocked":
        meta["resume_to"] = RESUME_TO[frm]
    elif frm == "blocked":
        meta.pop("resume_to", None)
    meta["status"] = to
    label = who(a.actor, a.by, delegated)
    append_body(path, meta, body, log_line(label, frm, to, a.note))
    if is_decision:
        record_decision(a.id, f"{frm} → {to}", label, a.note)
    print(f"{a.id}: {frm} -> {to}" + (" [decision logged]" if is_decision else ""))


def cmd_note(a: argparse.Namespace) -> None:
    if a.actor == "user" and not a.by:
        die("recording a user note requires --by <agent>")
    if a.decision and len(clean(a.note)) < MIN_RATIONALE:  # validate before writing anything
        die(f"a decision note needs a rationale of at least {MIN_RATIONALE} characters")
    path = card_path(a.id)
    meta, body = parse(path)
    st = meta["status"]
    append_body(path, meta, body, log_line(who(a.actor, a.by), st, st, a.note))
    if a.decision:
        record_decision(a.id, "decision", who(a.actor, a.by), a.note)
    print(f"{a.id}: note added" + (" [decision logged]" if a.decision else ""))


def cmd_escalate(a: argparse.Namespace) -> None:
    if len(clean(a.note)) < MIN_RATIONALE:
        die(f"say what the user must decide (at least {MIN_RATIONALE} characters)")
    path = card_path(a.id)
    meta, body = parse(path)
    meta["decision_level"] = "user"
    st = meta["status"]
    append_body(path, meta, body, log_line(who(a.actor, a.by), st, st, "ESCALATION: " + a.note))
    record_decision(a.id, "ESCALATED to user", who(a.actor, a.by), a.note)
    print(f"{a.id}: escalated to user (decision_level: user)")


def cmd_deescalate(a: argparse.Namespace) -> None:
    if not a.by:
        die("only the user can return a task to delegated authority: use --by <agent> and quote the user")
    path = card_path(a.id)
    meta, body = parse(path)
    meta["decision_level"] = "delegated"
    st = meta["status"]
    append_body(path, meta, body, log_line(who("user", a.by), st, st, "DE-ESCALATION: " + a.note))
    record_decision(a.id, "returned to delegated authority", who("user", a.by), a.note)
    print(f"{a.id}: decision_level: delegated")


def cmd_list(a: argparse.Namespace) -> None:
    rows = []
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=STALE_DAYS)
    for _, m in cards():
        if a.mine and a.mine not in (m.get("owner"), m.get("reviewer"), m.get("requested_by")) \
                and not (a.mine == DELEGATE and level(m) == "delegated"):
            continue
        if not a.all and m.get("status") in TERMINAL:
            continue
        if a.needs_user and not (level(m) == "user" and m.get("status") not in TERMINAL):
            continue
        flags = []
        if level(m) == "user":
            flags.append("ESCALATED")
        try:
            upd = dt.datetime.strptime(m.get("updated_at", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            if m.get("status") in ACTIVE and upd < cutoff:
                flags.append("STALE")
        except ValueError:
            flags.append("bad-date")
        if a.stale and "STALE" not in flags:
            continue
        nxt = ""
        if a.mine:
            st = m.get("status", "")
            mine = roles_of(m, a.mine)
            opts = sorted(t for (f, t), r in TRANSITIONS.items()
                          if f == st and mine & r
                          and not ((f, t) in NO_SELF and a.mine == m.get("owner"))
                          and not ((f, t) in USER_ONLY_WHEN_ESCALATED and level(m) == "user"))
            nxt = ",".join(opts)
        rows.append((m.get("id", "?"), m.get("status", "?"), m.get("owner", "?"),
                     m.get("reviewer", "?"), m.get("priority", ""), m.get("updated_at", ""),
                     ",".join(flags), nxt, m.get("title", "")))
    if not rows:
        print("(no matching tasks)")
        return
    hdr = ("ID", "STATUS", "OWNER", "REVIEWER", "PRI", "UPDATED", "FLAGS", "YOU-CAN-MOVE-TO" if a.mine else "", "TITLE")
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
        for k in REQUIRED_FIELDS:
            if k not in m:
                problems.append(f"{p.name}: missing field '{k}'")
        if m.get("id") != p.stem:
            problems.append(f"{p.name}: id '{m.get('id')}' does not match filename")
        if m.get("status") not in STATUSES:
            problems.append(f"{p.name}: invalid status '{m.get('status')}'")
        if level(m) not in ("delegated", "user"):
            problems.append(f"{p.name}: decision_level must be 'delegated' or 'user'")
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
    n.add_argument("--branch", default="", help="defaults to the current git branch")
    n.add_argument("--no-plan", action="store_true", help="plan_required: false (trivial tasks only)")
    n.add_argument("--escalate", metavar="REASON", help="create with decision_level: user")
    n.set_defaults(fn=cmd_new)

    mv = sub.add_parser("move", help="transition a task to a new status")
    mv.add_argument("id")
    mv.add_argument("status")
    mv.add_argument("--actor", required=True, choices=ACTORS)
    mv.add_argument("--by", choices=AGENTS, help="agent recording a user decision")
    mv.add_argument("--note", required=True)
    mv.add_argument("--owner", choices=ACTORS, help="new owner (only on move to assigned)")
    mv.add_argument("--branch", help="record the task branch")
    mv.set_defaults(fn=cmd_move)

    nt = sub.add_parser("note", help="append a log entry without changing status")
    nt.add_argument("id")
    nt.add_argument("--actor", required=True, choices=ACTORS)
    nt.add_argument("--by", choices=AGENTS)
    nt.add_argument("--note", required=True)
    nt.add_argument("--decision", action="store_true", help="also record in the decision log")
    nt.set_defaults(fn=cmd_note)

    es = sub.add_parser("escalate", help="hand a decision on this task to the user (decision_level: user)")
    es.add_argument("id")
    es.add_argument("--actor", required=True, choices=AGENTS)
    es.add_argument("--by", choices=AGENTS)
    es.add_argument("--note", required=True, help="what the user must decide, and why")
    es.set_defaults(fn=cmd_escalate)

    de = sub.add_parser("deescalate", help="user returns a task to delegated authority")
    de.add_argument("id")
    de.add_argument("--by", required=True, choices=AGENTS, help="agent recording the user's decision")
    de.add_argument("--note", required=True, help="quote the user")
    de.set_defaults(fn=cmd_deescalate)

    ls = sub.add_parser("list", help="list tasks")
    ls.add_argument("--mine", choices=ACTORS)
    ls.add_argument("--stale", action="store_true")
    ls.add_argument("--needs-user", action="store_true", help="only escalated, open tasks")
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
