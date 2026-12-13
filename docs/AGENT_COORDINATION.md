# Agent coordination: Claude Code ↔ Codex

How the two coding agents in this repository hand work to each other, and what each
of them can and cannot actually do. The agents' instructions live in the skill.
This page is the explanation for people.

## 1. What was verified, and when

Checked on **2026-12-13** by Claude Code.

| Source | URL | Key facts used |
|---|---|---|
| Claude Code skills | https://code.claude.com/docs/en/skills | Project skills: `.claude/skills/<name>/SKILL.md`, loaded from the start directory up to the repo root. Frontmatter fields are optional; `description` drives automatic use. Invoked as `/name` or automatically. Supporting files allowed. Skill directories are watched for changes. |
| Claude Code memory | https://code.claude.com/docs/en/memory | Claude reads `AGENTS.md` only when no `CLAUDE.md` exists. A `CLAUDE.md` can import with `@path`. |
| Codex skills | https://learn.chatgpt.com/docs/build-skills (redirected from developers.openai.com/codex/skills) | Repo skills: `.agents/skills/` from the working directory up to the repo root. `name` and `description` are **required**. Invoked with `$name` or `/skills`, or implicitly. Changes are auto-detected. Symlinked skill folders are supported. |
| Codex AGENTS.md | https://learn.chatgpt.com/docs/agent-configuration/agents-md | Read from the repo root down to the working directory. 32 KiB combined default limit. |
| Codex non-interactive | https://learn.chatgpt.com/docs/non-interactive-mode | `codex exec` runs headless. It uses a read-only sandbox by default; `--sandbox workspace-write` lets it edit. |

Installed versions found on this machine:

- Claude Code VS Code extension **2.1.346**.
- OpenAI ChatGPT/Codex VS Code extension, which bundles **codex-cli 0.177.4**. It is not
  on `PATH`; it lives in the extension's `bin/windows-x86_64/codex.exe`.
- Python **3.14.6**.
- Git `core.symlinks=false`.

## 2. What the agents can and cannot do

| Capability | Available? | Notes |
|---|---|---|
| Both agents load one shared protocol | **Yes** | Via the skill (section 3). |
| Durable, repository-backed handoff that survives closed sessions | **Yes** | Task cards plus handoff files (section 4). This is the default mechanism. |
| One agent automatically noticing new work from the other | **No** | Nothing wakes an idle session. **You** open the receiving agent and tell it to check the queue. |
| Claude starting a Codex run | **Technically possible, not enabled** | Claude can run the bundled `codex exec` (headless) or `codex queue --thread <id> --message ...` (queues a message into an existing Codex session). It uses your Codex account and can edit files. It stays off unless you approve it. |
| Codex starting a Claude run | **Technically possible, not enabled** | The bundled `claude.exe -p` exists in the Claude extension folder. It stays off for the same reasons. |
| Live two-way chat between the agents | **No** | Not supported by either product as configured. |

So in practice, "handing off" means: **agent A writes the task, then you switch to
agent B and say "check the queue."**

## 3. Skill layout (one canonical source)

```
.agents/skills/agent-coordination/      ← CANONICAL (Codex discovers this path)
├── SKILL.md                            ← the protocol the agents follow
├── references/protocol.md              ← transition table and failure handling
├── assets/handoff_template.md          ← handoff file template
└── scripts/agent_queue.py              ← queue helper (stdlib-only Python)
.claude/skills/agent-coordination/
└── SKILL.md                            ← pointer only: "read the canonical file"
```

**Why a pointer rather than a copy or a symlink:** symlinks are unreliable in this
Windows checkout, and two full copies would drift apart. The Claude stub repeats
only the frontmatter (`name` and `description`). Keeping it in sync is simple: if
the canonical frontmatter changes, change the stub's frontmatter too. Nothing else
is duplicated.

## 4. Queue and handoff records

- `docs/AGENT_QUEUE/<ID>.md` is the **task card**. Its frontmatter holds the status,
  requester, owner, reviewer, priority, dependencies, branch, handoff link, and
  timestamps. Its body is an **append-only activity log** with one line per transition
  or note.
- `docs/HANDOFFS/<ID>-<slug>.md` is the **handoff thread**:
  1. Request: the full brief.
  2. Acknowledgement and plan.
  3. Plan decision.
  4. Completion report.
  5. Review.
  6. Closure.

  Each section names who writes it.
- The helper `agent_queue.py` creates both files, assigns IDs, enforces the
  lifecycle (who may move what), stamps UTC timestamps, and validates the cards.

Everything is a plain Markdown file in the repo. You can read it, diff it in Git,
and it survives closing every session.

## 5. Lifecycle

```
proposed → awaiting_approval → ready → assigned → acknowledged → plan_proposed
        → in_progress → review_requested → under_review → accepted → completed
side states: blocked · changes_requested · cancelled
```

The stages fall into three groups:

- **Your approval:** approving a new task (`awaiting_approval → ready`), closing it
  (`accepted → completed`), cancelling, and reassigning.
- **The requester's approval (or yours):** approving the owner's plan
  (`plan_proposed → in_progress`). Any change of scope needs you.
- **The agents' own steps:** acknowledging, planning, implementing, and reporting
  belong to the **owner**. Reviewing belongs to the **reviewer**.

The full table, with the evidence each step needs, is in
`.agents/skills/agent-coordination/references/protocol.md`.

**How duplicate pickup is prevented:** every move is checked against the card's
*current* status. If a second session tries to acknowledge a task that is already
acknowledged, the script refuses.

**Stale tasks:** `list --stale` flags active tasks with no update for 3 or more days.
You decide whether to wait, reassign, or cancel.

**Reopening:** `completed → assigned`, with a note starting `REOPEN:`. The history is
never rewritten.

## 6. Day-to-day use (for you)

1. Ask Claude for a feature or task. Claude writes the brief and puts the task in
   `awaiting_approval`.
2. Read the handoff file. Tell Claude "approve <ID>" (or ask for changes).
3. Open Codex in VS Code and say:
   **`Use $agent-coordination and pick up task <ID>.`**
   Codex acknowledges the task and writes a plan.
4. Back in Claude, say: **`Check the queue. Review <ID>'s plan.`** Claude approves the plan
   or asks for changes. Anything that changes scope comes to you.
5. In Codex: **`Continue <ID>.`** Codex implements the task and writes its completion report.
6. In Claude: **`Review <ID>.`** Claude inspects the actual diff and either accepts the
   work or returns it with changes.
7. You close the task (`completed`). You decide on commits and merges.

At any time, run `python .agents/skills/agent-coordination/scripts/agent_queue.py list --all`.

## 7. End-to-end test record (COORD-001)

See `docs/AGENT_QUEUE/COORD-001.md` and its handoff for the full history.

| Step | Result |
|---|---|
| Helper script dry run (full lifecycle plus 7 refusal cases, in a throwaway repo) | Passed, 2026-12-13 |
| 1. Claude creates the task and queues it | see COORD-001 log |
| 2. Codex discovers the skill and reads the task | pending |
| 3. Codex acknowledges and proposes a plan | pending |
| 4. Claude approves the plan or asks for clarification | pending |
| 5. Codex makes the documentation-only change | pending |
| 6. Codex writes the completion report with diff and checks | pending |
| 7. Claude reviews independently | pending |
| 8. Task closed with full history | pending |
| 9. Records persist after both sessions are closed and reopened | pending |
