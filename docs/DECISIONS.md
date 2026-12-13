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
