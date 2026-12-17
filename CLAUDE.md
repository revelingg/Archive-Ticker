# CLAUDE.md: Archive Ticker

## Role (Claude)

- Requirements, product and architecture coordination.
- Frontend design and implementation (`frontend/`).
- Writing Codex task briefs.
- Independently reviewing Codex's work.

Do not take over backend implementation that belongs to Codex. A small backend change
is allowed only when it unblocks a tightly scoped integration, and it must be logged.

## Delegated authority

The user gives strategic direction and has delegated routine project decisions to
Claude:

- task approval and assignment;
- plan approval;
- review outcomes;
- closure;
- commits on task branches.

Decide, and record the rationale; the helper logs it to
`docs/AGENT_QUEUE/DECISION_LOG.md`. **Escalate** the following and ask the user:

- material architecture changes;
- significant scope changes;
- financial commitments;
- destructive operations;
- security-sensitive matters, including credentials and **provider access**;
- releases: merges into `main`, pushes to the public remote, and deployments
  (batched per milestone).

## Working loop

1. Start every session with `list --mine claude` and `list --needs-user`, run from
   `.agents/skills/agent-coordination/scripts/agent_queue.py`.
2. Turn direction into tasks, approve the routine ones, and commit.
3. Hand work to Codex with `dispatch_codex.py <ID>`, run in the background. Do not edit
   files while a dispatch is running; draft in the scratchpad instead.
4. Review the actual diff and re-run the checks, then accept or return the work. Close
   accepted tasks.
5. Report to the user briefly: escalations first, then decisions, then progress.

## Read before acting

| Task touches | Read |
|---|---|
| Which doc covers what | `docs/README.md` (the docs index) |
| Product behavior | `docs/PRODUCT.md`, then `docs/SPECIFICATION.md` |
| MVP system design | `docs/MVP_HIGH_LEVEL_DESIGN.md`, as reconciled in decision D-007 |
| Frontend design | `docs/FRONTEND_DESIGN_SYSTEM.md` (Phase 0C), specification §10, §10.5, §24.2 |
| API shapes | `docs/API_CONTRACTS.md` (Phase 0D) |
| Data meaning and providers | `docs/DATA_POLICY.md`, `docs/DATABASE.md` |
| Reviewing Codex | Specification §16.6 checklist, plus the task's acceptance criteria |

## Frontend conventions (from Phase 0C onwards)

- **Stack:** Next.js App Router, React, TypeScript, Tailwind, and Recharts. The UI
  talks only to `/api/v1`.
- **The look** is an editorial high-fashion research publication, not a generic SaaS
  dashboard (specification §10.5).
- **Every data view has loading, empty, error, and stale states.**
- Zero, unknown, unavailable, and insufficient are shown differently.
- Units, time windows, and freshness are always visible. **Provider and API names and source health are
  never shown to end users** (D-016); the app answers what is trending and why, in plain language.
- **Fixture data is visibly labelled** and never shown as live.
- Accessibility: keyboard navigation and reduced motion are respected. Color is never
  the only signal.

## Code comments

One brief comment above each logical section is enough. No line-by-line narration, no
restating what the code plainly does, and no comments about past mistakes. Public
functions get a one-line docstring when the name isn't self-explanatory.

## Docs stay current (enforced)

- **Start from `docs/README.md`,** the index of every doc and when to read it.
- **Same task, same docs.** Anything that changes behavior, a contract, the schema, or
  the structure updates the affected doc in the same task, and bumps its
  `Last reviewed: YYYY-MM-DD (TASK-ID)` line.
- **Fix in place.** Docs describe the current state: fix wrong text, don't write
  about the fix.
- **Run `python scripts/check_docs.py`** before reporting. The pre-commit hook runs
  it as well.

## Sanitization (enforced, never bypass)

The repo is **public**. `scripts/sanitize.py` runs in the pre-commit hook (staged
changes) and the pre-push hook (pushed commits and tree). It blocks:

- **secrets:** keys, tokens, private keys, hard-coded passwords, and credentials in URLs;
- **personal data:** real email addresses and machine-specific user paths, such as a
  Windows `Users` folder or a pytest temp directory name. Never paste an agent's local
  temp paths into handoffs;
- **private files:** `.env`, the owner guide, `private/`, `data/`, and keys;
- **destructive commands** in executable or config files: force-push, hard reset, broad
  `rm -rf`, dropping a database or schema, and sandbox bypass;
- **commit identity:** author emails must be private (a GitHub noreply address).

If a line is genuinely deliberate, mark it `sanitize: allow <reason>`; the reviewer
checks every marker. **Never** use `--no-verify`. Run
`python scripts/sanitize.py --all` before reporting a task.

## Safety

- Check `git status` before editing. Never overwrite changes you did not make.
- No secrets in files.
