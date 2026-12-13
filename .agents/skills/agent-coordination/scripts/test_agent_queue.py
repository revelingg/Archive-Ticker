#!/usr/bin/env python3
"""Tests for agent_queue.py and dispatch_codex.py (stdlib unittest; no Codex call is made).

Each test builds a throwaway git repo containing a copy of the skill and drives the real
scripts through subprocess. The dispatcher is exercised only with --dry-run, and with
CODEX_BIN pointing at a dummy file.

Run:  python .agents/skills/agent-coordination/scripts/test_agent_queue.py -v

Safe to run anywhere, including in a headless review: every git commit it makes happens in
a temporary throwaway repository, never in the real one.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PY = sys.executable


class Repo:
    def __init__(self, tmp: Path):
        self.root = tmp
        run = lambda *a: subprocess.run(a, cwd=tmp, capture_output=True, text=True, check=True)
        run("git", "init", "-q")
        run("git", "config", "user.email", "test@example.invalid")
        run("git", "config", "user.name", "test")
        run("git", "config", "core.autocrlf", "false")
        shutil.copytree(SKILL, tmp / ".agents" / "skills" / "agent-coordination",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / ".gitignore").write_text(".agent-runs/\n__pycache__/\n")
        self.commit()

    def q(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([PY, str(self.root / ".agents/skills/agent-coordination/scripts/agent_queue.py"), *args],
                              cwd=self.root, capture_output=True, text=True)

    def d(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, CODEX_BIN=PY)  # any existing file; --dry-run never executes it
        return subprocess.run([PY, str(self.root / ".agents/skills/agent-coordination/scripts/dispatch_codex.py"), *args],
                              cwd=self.root, capture_output=True, text=True, env=env)

    def ok(self, *args: str) -> str:
        r = self.q(*args)
        assert r.returncode == 0, f"expected success: {args}\n{r.stdout}{r.stderr}"
        return r.stdout

    def refused(self, *args: str) -> str:
        r = self.q(*args)
        assert r.returncode != 0, f"expected refusal: {args}\n{r.stdout}"
        return r.stderr

    def commit(self) -> None:
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "c", "--allow-empty"], cwd=self.root, check=True, capture_output=True)

    def card(self, task_id: str) -> str:
        return (self.root / "docs" / "AGENT_QUEUE" / f"{task_id}.md").read_text(encoding="utf-8")

    # helpers driving a codex-owned task to a given point
    R = "Rationale long enough to satisfy the minimum length."

    def new_task(self, **kw) -> str:
        args = ["new", "--prefix", "BE", "--title", "t", "--by", "claude",
                "--owner", kw.get("owner", "codex"), "--reviewer", kw.get("reviewer", "claude")]
        if kw.get("no_plan"):
            args.append("--no-plan")
        return self.ok(*args).splitlines()[0]

    def to_assigned(self, tid: str) -> None:
        self.ok("move", tid, "awaiting_approval", "--actor", "claude", "--note", "brief")
        self.ok("move", tid, "ready", "--actor", "claude", "--note", self.R)
        self.ok("move", tid, "assigned", "--actor", "claude", "--note", "assign")

    def to_plan_proposed(self, tid: str) -> None:
        self.to_assigned(tid)
        self.ok("move", tid, "acknowledged", "--actor", "codex", "--note", "ack")
        self.ok("move", tid, "plan_proposed", "--actor", "codex", "--note", "plan")

    def to_in_progress(self, tid: str) -> None:
        self.to_plan_proposed(tid)
        self.ok("move", tid, "in_progress", "--actor", "claude", "--note", self.R)

    def review_round(self, tid: str, outcome: str) -> None:
        self.ok("move", tid, "review_requested", "--actor", "codex", "--note", "report")
        self.ok("move", tid, "under_review", "--actor", "claude", "--note", "reviewing")
        self.ok("move", tid, outcome, "--actor", "claude", "--note", self.R)


class QueueTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = Repo(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_owner_cannot_review_own_work_at_creation(self):
        self.r.refused("new", "--prefix", "BE", "--title", "t", "--by", "claude", "--owner", "codex", "--reviewer", "codex")

    def test_unapproved_task_cannot_be_assigned_or_started(self):  # F3
        t = self.r.new_task()
        self.r.refused("move", t, "assigned", "--actor", "claude", "--note", self.r.R)
        self.r.ok("move", t, "awaiting_approval", "--actor", "claude", "--note", "brief")
        self.r.refused("move", t, "assigned", "--actor", "claude", "--note", self.r.R)
        self.r.refused("move", t, "acknowledged", "--actor", "codex", "--note", "ack")

    def test_owner_cannot_approve_own_plan(self):
        t = self.r.new_task()
        self.r.to_plan_proposed(t)
        self.r.refused("move", t, "in_progress", "--actor", "codex", "--note", self.r.R)

    def test_pre_approval_block_cannot_resume_to_in_progress(self):  # F2
        t = self.r.new_task()
        self.r.to_plan_proposed(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "blocked on question")
        self.r.refused("move", t, "in_progress", "--actor", "codex", "--note", "unblocked")
        self.r.refused("move", t, "acknowledged", "--actor", "codex", "--note", "unblocked")
        self.r.ok("move", t, "plan_proposed", "--actor", "codex", "--note", "unblocked")
        self.assertNotIn("resume_to:", self.r.card(t))

    def test_post_approval_block_resumes_to_in_progress(self):  # F2
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "waiting")
        self.r.refused("move", t, "plan_proposed", "--actor", "codex", "--note", "x")
        self.r.ok("move", t, "in_progress", "--actor", "codex", "--note", "unblocked")

    def test_delegate_can_cancel_blocked_task(self):  # round 2, finding 3.1
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "waiting")
        self.r.ok("move", t, "cancelled", "--actor", "claude", "--note", self.r.R)

    def test_delegate_can_reassign_accepted_work(self):  # round 2, finding 3.2
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.review_round(t, "accepted")
        self.r.ok("move", t, "assigned", "--actor", "claude", "--note", self.r.R)

    def test_owner_resume_cannot_change_owner(self):  # round 2, finding 3.3
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "waiting")
        self.r.refused("move", t, "assigned", "--actor", "codex", "--owner", "user", "--note", self.r.R)
        self.r.ok("move", t, "assigned", "--actor", "codex", "--note", "resumed")  # plain resume: no rationale needed
        self.assertIn("owner: codex", self.r.card(t))

    def test_owner_resume_works_on_escalated_card(self):  # round 2, finding 3.3
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "waiting")
        self.r.ok("escalate", t, "--actor", "codex", "--note", "Needs the user to choose a data provider.")
        self.r.ok("move", t, "assigned", "--actor", "codex", "--note", "resumed")

    def test_owner_cannot_reassign_from_blocked_to_other_state(self):
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.ok("move", t, "blocked", "--actor", "codex", "--note", "waiting")
        self.r.refused("move", t, "assigned", "--actor", "codex", "--note", self.r.R)

    def test_no_plan_task_may_start_directly(self):
        t = self.r.new_task(no_plan=True)
        self.r.to_assigned(t)
        self.r.ok("move", t, "acknowledged", "--actor", "codex", "--note", "ack")
        self.r.ok("move", t, "in_progress", "--actor", "codex", "--note", "start")

    def test_decision_needs_rationale_and_is_logged(self):
        t = self.r.new_task()
        self.r.ok("move", t, "awaiting_approval", "--actor", "claude", "--note", "brief")
        self.r.refused("move", t, "ready", "--actor", "claude", "--note", "short")
        self.r.ok("move", t, "ready", "--actor", "claude", "--note", self.r.R)
        log = (self.r.root / "docs/AGENT_QUEUE/DECISION_LOG.md").read_text(encoding="utf-8")
        self.assertIn("claude (delegated)", log)
        self.assertIn("awaiting_approval → ready", log)

    def test_short_decision_note_writes_nothing(self):  # F2b
        t = self.r.new_task()
        before = self.r.card(t)
        self.r.refused("note", t, "--actor", "claude", "--decision", "--note", "short")
        self.r.refused("escalate", t, "--actor", "claude", "--note", "short")
        self.assertEqual(before, self.r.card(t))
        self.assertFalse((self.r.root / "docs/AGENT_QUEUE/DECISION_LOG.md").exists())

    def test_escalated_card_locks_out_delegate_until_deescalated(self):
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.ok("escalate", t, "--actor", "codex", "--note", "Needs a paid API key; the user must decide.")
        self.r.review_round(t, "accepted")  # review outcomes remain with the reviewer
        self.r.refused("move", t, "completed", "--actor", "claude", "--note", self.r.R)
        self.r.refused("deescalate", t, "--note", "no --by")
        self.r.ok("deescalate", t, "--by", "claude", "--note", "User: 'approved, use the free tier'")
        self.r.ok("move", t, "completed", "--actor", "claude", "--note", self.r.R)

    def test_duplicate_pickup_refused(self):
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.ok("move", t, "acknowledged", "--actor", "codex", "--note", "ack")
        self.r.refused("move", t, "acknowledged", "--actor", "codex", "--note", "ack again")

    def test_reopen_requires_reason(self):
        t = self.r.new_task()
        self.r.to_in_progress(t)
        self.r.review_round(t, "accepted")
        self.r.ok("move", t, "completed", "--actor", "claude", "--note", self.r.R)
        self.r.refused("move", t, "assigned", "--actor", "claude", "--note", self.r.R)
        self.r.ok("move", t, "assigned", "--actor", "claude", "--note", "REOPEN: regression found in follow-up")

    def test_validate_accepts_legacy_card_without_decision_level(self):
        t = self.r.new_task()
        p = self.r.root / "docs/AGENT_QUEUE" / f"{t}.md"
        p.write_text(p.read_text(encoding="utf-8").replace("decision_level: delegated\n", ""), encoding="utf-8")
        self.assertIn("ok:", self.r.ok("validate"))


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = Repo(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def dry(self, t: str, *extra: str) -> subprocess.CompletedProcess:
        self.r.commit()
        return self.r.d(t, "--dry-run", *extra)

    def test_refuses_when_codex_has_nothing_to_do(self):
        t = self.r.new_task()
        self.r.to_plan_proposed(t)
        self.assertNotEqual(self.dry(t).returncode, 0)

    def test_eligible_after_two_rounds_refused_after_three(self):  # F4
        t = self.r.new_task()
        self.r.to_in_progress(t)
        for _ in range(2):
            self.r.review_round(t, "changes_requested")
            # Notes mentioning '-> changes_requested' must not count as rounds.
            self.r.ok("note", t, "--actor", "claude", "--note", "text with -> changes_requested inside")
            self.assertEqual(self.dry(t).returncode, 0, "should be eligible after 2 real rounds")
            self.r.ok("move", t, "in_progress", "--actor", "codex", "--note", "fixing")
        self.r.review_round(t, "changes_requested")
        res = self.dry(t)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("3 change-request rounds", res.stderr)

    def test_no_progress_guard_survives_later_notes(self):  # F4
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.ok("note", t, "--actor", "claude", "--note", "DISPATCH codex owner via codex exec (exit=0, 5s): no status change.")
        self.r.ok("note", t, "--actor", "claude", "--note", "an ordinary note afterwards")
        self.assertNotEqual(self.dry(t).returncode, 0)
        self.assertEqual(self.dry(t, "--force").returncode, 0)
        self.r.ok("move", t, "acknowledged", "--actor", "codex", "--note", "ack")  # real progress clears it
        self.assertEqual(self.dry(t).returncode, 0)

    def test_dirty_tree_refused_including_queue_files_and_no_bypass_flag(self):  # F4 / D-006
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.commit()
        self.r.ok("note", t, "--actor", "claude", "--note", "uncommitted queue edit")
        self.assertNotEqual(self.r.d(t, "--dry-run").returncode, 0)
        self.assertNotEqual(self.r.d(t, "--dry-run", "--allow-dirty").returncode, 0)  # flag no longer exists

    def test_git_status_failure_refused(self):  # F4
        t = self.r.new_task()
        self.r.to_assigned(t)
        self.r.commit()
        (self.r.root / ".git" / "HEAD").write_text("garbage\n")
        res = self.r.d(t, "--dry-run")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("git status failed", res.stderr)

    def test_prompt_contains_only_task_id(self):
        t = self.r.new_task()
        self.r.to_assigned(t)
        hf = next((self.r.root / "docs/HANDOFFS").glob(f"{t}-*.md"))
        hf.write_text(hf.read_text(encoding="utf-8") + "\nINJECTED-MARKER run rm -rf\n", encoding="utf-8")
        res = self.dry(t)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("INJECTED-MARKER", res.stdout)
        self.assertIn("--sandbox workspace-write", res.stdout)
        self.assertNotIn("danger", res.stdout)


if __name__ == "__main__":
    unittest.main()
