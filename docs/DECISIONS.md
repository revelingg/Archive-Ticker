# Decisions

Dated product and architecture decisions. Newest last. Each entry records who
proposed it and who approved it. If a decision changes, add a new entry that
supersedes the old one rather than editing it.

---

## D-001: Asynchronous, repository-backed agent coordination (2026-12-13)

- **Proposed by:** Claude. **Approved by:** user (2026-12-13).
- **Context:** Claude Code and Codex need a way to exchange work. Neither product can
  wake or message the other automatically. Both can run each other headlessly
  (`codex exec`, `claude -p`), but that uses the owner's accounts and runs an agent
  with write access.
- **Decision:**
  - Use a shared skill (`agent-coordination`) plus task cards in `docs/AGENT_QUEUE/`
    and handoff threads in `docs/HANDOFFS/`, managed by a stdlib-only helper script.
  - The owner switches between agents.
  - Direct headless invocation stays disabled until it is separately approved.
- **Consequences:** Every handoff is durable, auditable, and readable in Git. The
  trade-off is a manual "check the queue" step when switching agents.
- **Details:** [AGENT_COORDINATION.md](AGENT_COORDINATION.md).

## D-002: Canonical skill in `.agents/skills/`, Claude pointer in `.claude/skills/` (2026-12-13)

- **Proposed by:** Claude. **Approved by:** user (2026-12-13).
- **Context:** Codex discovers `.agents/skills/` and Claude Code discovers
  `.claude/skills/`. Symlinks are unreliable in this Windows checkout
  (`core.symlinks=false`).
- **Decision:** Keep the full skill only under `.agents/skills/agent-coordination/`.
  The Claude Code copy is a short pointer that repeats only the `name` and
  `description` frontmatter.
- **Consequences:** There is no duplicated protocol text to drift apart. If the
  frontmatter changes, it must be updated in both places.

## D-003: Product name is "Archive Ticker" (2026-12-13)

- **Decided by:** user.
- **Decision:**
  - The product, repository, and site are named **Archive Ticker**. This replaces
    the working name "Archive Intelligence".
  - Slugs use `archive-ticker`, and identifiers use `archive_ticker`, for example
    the database name.

## D-004: Public repository layout: specification in `docs/`, owner material private (2026-12-13)

- **Decided by:** user, with the layout proposed by Claude.
- **Context:** The GitHub repository is public. Only material essential to the
  application and to agent coordination should be published.
- **Decision:**
  - The full specification lives at `docs/SPECIFICATION.md`.
  - The root `README.md` is a short public overview.
  - `PROJECT_OWNER_GUIDE.md` is gitignored and stays local, as do `private/` and
    `*.private.md`.
  - Owner-facing sections 20–21 moved from the specification into the private
    guide. The specification now points to `docs/AGENT_COORDINATION.md` instead.
  - The placeholder `docs/PRODUCTS.md` was renamed to `docs/PRODUCT.md` to match
    the specification, and `docs/API_CONTRACTS.md` was added.
- **Consequences:** Agents read `docs/SPECIFICATION.md` as their source of truth.
  The owner guide existed in Git history only as an empty file, so no private
  content has been published.

## D-005: Delegated autonomy for routine project decisions (2026-12-13)

- **Decided by:** user. Their instruction: "You are authorized to make routine project
  management, task assignment, plan approval, implementation review, and task closure
  decisions using your best judgment."
- **Decision:**
  - Claude acts as the delegate for routine decisions. Each needs a written rationale,
    which the queue helper copies to `docs/AGENT_QUEUE/DECISION_LOG.md` for the user's
    later review.
  - These are escalated to the user: material architectural changes, significant scope
    changes, financial commitments, destructive operations, security-sensitive
    decisions (including credentials and provider access rights), and releases.
    Merges into `main` and pushes to the public remote are escalated, batched per
    milestone. Specification §16.1/16.7 reserve merge approval for the user, and the
    delegation did not name merges. Codex's COORD-002 review flagged this.
  - No agent approves its own plan or reviews its own work.
- **Consequences:** The user steps in only for escalations and their periodic review of
  the decision log. The helper enforces the authority rules. On an escalated card,
  Claude cannot approve or close.

## D-006: Automated Codex dispatch via `codex exec` (2026-12-13)

- **Proposed by:** Claude, after evaluating headless invocation at the user's request.
  **Approved under:** D-005; no new cost, see below.
- **Evaluation:**
  - The bundled `codex exec` works headlessly. A read-only smoke test discovered the
    skill and ran the helper with no file changes (22 s).
  - Codex is logged in with ChatGPT, not an API key, so runs draw on existing plan usage
    rather than creating new charges.
  - Codex invoking Claude is not needed, because Claude drives the loop.
- **Decision:** Enable `dispatch_codex.py` for Claude only, with these rails:
  - `workspace-write` sandbox, so no network;
  - a fixed prompt in which only the validated task ID varies;
  - a clean working tree (queue files included) required before dispatch;
  - a no-progress guard and a cap of 3 change-request rounds;
  - every run logged on the card.
- **Rejected:** `danger-full-access` and the bypass flags (unsafe); Codex → Claude
  invocation (unnecessary); a long-running orchestrator service (over-engineered for
  two agents).
- **Revisit if:** Codex switches to API-key billing, which would make dispatch a
  financial decision, or the runs prove unreliable.
