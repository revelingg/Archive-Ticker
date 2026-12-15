# Agent coordination: Claude Code ↔ Codex

> **Status:** Active · Last reviewed: 2026-12-14 (DOC-002).

How the two coding agents in this repository divide work, who decides what, and how
work moves between them. The agents' own instructions are in the skill
(`.agents/skills/agent-coordination/`). This page is the explanation for people.

## 1. What was verified, and when

Checked on **2026-12-13** by Claude Code.

| Source | URL | Key facts used |
|---|---|---|
| Claude Code skills | https://code.claude.com/docs/en/skills | Project skills: `.claude/skills/<name>/SKILL.md`, loaded from the start directory up to the repo root. `description` drives automatic use. Invoked as `/name` or automatically. Skill directories are watched for changes. |
| Claude Code memory | https://code.claude.com/docs/en/memory | Claude reads `AGENTS.md` only when no `CLAUDE.md` exists. A `CLAUDE.md` can import with `@path`. |
| Codex skills | https://learn.chatgpt.com/docs/build-skills (redirected from developers.openai.com/codex/skills) | Repo skills: `.agents/skills/`, from the working directory up to the repo root. `name` and `description` are required. Invoked with `$name` or implicitly. Symlinks are supported. |
| Codex AGENTS.md | https://learn.chatgpt.com/docs/agent-configuration/agents-md | Read from the repo root down to the working directory. 32 KiB combined default limit. |
| Codex non-interactive | https://learn.chatgpt.com/docs/non-interactive-mode | `codex exec` runs headless. It uses a read-only sandbox by default; `--sandbox workspace-write` lets it edit. `-o` saves the final message. |

Installed on this machine:

- Claude Code VS Code extension **2.1.346**.
- OpenAI VS Code extension, which bundles **codex-cli 0.177.4** (not on `PATH`).
  Codex is logged in with a ChatGPT account, not an API key.
- Python **3.14.6**.
- Git `core.symlinks=false`.

## 2. What the agents can and cannot do

| Capability | Status | Notes |
|---|---|---|
| Both agents load one shared protocol | **Working** | Via the skill (section 4). |
| Durable records that survive closed sessions | **Working** | Task cards, handoff threads, and the decision log (section 5). |
| **Claude starts Codex automatically** | **Enabled** (2026-12-13) | `dispatch_codex.py <ID>` runs `codex exec` with the `workspace-write` sandbox. Codex does its next step and stops at the next gate. Verified: a read-only smoke test (22 s), and the COORD-002 review run (section 8). |
| Codex starts Claude automatically | **Not enabled** | Possible through the bundled `claude.exe -p`, but unnecessary. Claude drives the loop and checks the queue whenever you talk to it. |
| Live two-way chat between the agents | **No** | Not supported. The agents take turns through the queue. |
| Manual pickup | **Always available** | In Codex: `Use $agent-coordination and pick up task <ID>.` |

## 3. Who decides what (delegated autonomy)

You set direction. **Claude makes routine project decisions on your behalf**, writes
down why, and you review those decisions whenever you like.

| Claude decides, and logs the rationale | Comes to you (escalated) |
|---|---|
| Approving and assigning tasks within the roadmap and specification | Material architectural changes |
| Approving or returning plans | Significant product scope changes |
| Accepting or returning work after an independent review | Financial commitments (paid APIs, vendors, hosting) |
| Closing, cancelling, reassigning, or reopening tasks | Destructive operations (resets, force-push, deleting data or branches) |
| Sequencing and splitting work, and dispatching Codex | Security-sensitive matters: credentials, authentication, personal data, provider access rights |
| Commits on task branches | Releases: merges into `main`, pushes to the public GitHub repo, and deployments (batched per milestone) |

Rules that apply even under delegation:

- No agent approves its own plan or reviews its own work. The helper enforces this.
- Any agent can escalate a task. Once a task is escalated (`decision_level: user`),
  Claude can no longer approve or close it. Only you can hand it back.
- Every delegated decision needs a written rationale, which is copied automatically to
  **[docs/AGENT_QUEUE/DECISION_LOG.md](AGENT_QUEUE/DECISION_LOG.md)**. That file is
  your review list. To overturn a decision, tell Claude; the reversal is logged too.

## 4. Skill layout (one canonical source)

```
.agents/skills/agent-coordination/      ← CANONICAL (Codex discovers this path)
├── SKILL.md                            ← protocol summary the agents follow
├── references/protocol.md              ← authority, transition table, dispatch, failures
├── assets/handoff_template.md          ← handoff file template
└── scripts/
    ├── agent_queue.py                  ← queue helper: lifecycle, authority, decision log
    └── dispatch_codex.py               ← Claude-only: run Codex headlessly on a task
.claude/skills/agent-coordination/
└── SKILL.md                            ← pointer only: "read the canonical file"
```

There is one source of truth. The Claude stub repeats only the `name` and
`description` (decision D-002).

## 5. Records

- `docs/AGENT_QUEUE/<ID>.md` is the **task card**. It holds the status, roles,
  `decision_level`, branch, and timestamps, plus an append-only activity log.
- `docs/HANDOFFS/<ID>-<slug>.md` is the **handoff thread**:
  1. Request.
  2. Acknowledgement and plan.
  3. Plan decision.
  4. Completion report.
  5. Review.
  6. Closure.
- `docs/AGENT_QUEUE/DECISION_LOG.md` lists **delegated decisions and escalations**.
- `.agent-runs/` holds the transcripts of Codex's dispatched runs. It is local only and
  gitignored.

## 6. Lifecycle

```
proposed → awaiting_approval → ready → assigned → acknowledged → plan_proposed
        → in_progress → review_requested → under_review → accepted → completed
side states: blocked · changes_requested · cancelled
```

The full table of who may move what is in
`.agents/skills/agent-coordination/references/protocol.md`.

## 7. Day-to-day use (for you)

1. Tell Claude what you want, at whatever level of detail you like.
2. Claude turns that into tasks, approves the routine ones, and dispatches Codex. It
   then reviews Codex's plan and work and closes tasks, all without you.
3. Claude reports back briefly:
   - **escalations first** (these need your decision);
   - then decisions it made;
   - then progress.
4. Review `docs/AGENT_QUEUE/DECISION_LOG.md` when convenient.
5. Approve pushes and releases when Claude batches them at milestones.

Useful commands:

```
python .agents/skills/agent-coordination/scripts/agent_queue.py list --needs-user
python .agents/skills/agent-coordination/scripts/agent_queue.py list --all
```

## 8. Verification record

| Test | Result |
|---|---|
| Helper dry run: full lifecycle plus 7 refusal cases (throwaway repo) | Passed, 2026-12-13 |
| **COORD-001**, a manual Claude → Codex → Claude round trip (Codex in the VS Code panel) | **Passed**, 2026-12-13. Codex discovered the skill in a fresh session, acknowledged the task, planned, implemented, and reported. Claude reviewed it independently: 5 of 5 criteria passed. |
| Records persist across sessions | Passed. Codex's fresh session read the records Claude wrote; Claude read Codex's records from disk. |
| Delegated-authority rules (throwaway repo): self-review blocked, self-approval blocked, rationale required, escalation locks out the delegate, de-escalation, decision log | Passed, 2026-12-13 |
| Headless `codex exec` smoke test, read-only: skill discovered, helper ran, no files changed | Passed, 2026-12-13 (22 s, 6,126 tokens) |
| **COORD-002**, protocol change reviewed by Codex through `dispatch_codex.py` (automated, write sandbox) | Dispatch 1 stopped correctly on an uncommitted file, which exposed a dispatcher bug (fixed). Dispatch 2 completed a real review: 4 blocking findings, all confirmed and fixed. Round 2: 3 more findings, all fixed. Round 3: **accepted**. **Passed**: three fully automated review rounds with no manual agent switching |
| `.agents/skills/agent-coordination/scripts/test_agent_queue.py`, 23 stdlib tests | All pass. Each review finding has a regression test that failed before its fix: 7 for round 1 and 4 for round 2 |

Known quirks inside the Codex sandbox:

- It runs under a different Windows account, so Git needs
  `-c safe.directory=C:/dev/Archive-Ticker`.
- The WindowsApps `python` alias is inaccessible, so Codex falls back to another
  installed Python.
