# AGENTS.md: Archive Ticker

This repository is shared by two coding agents, Claude Code and Codex. The product
owner (the user) sets direction. Claude makes routine decisions on the user's
behalf under delegated authority. Material decisions go to the user.

## Your role (Codex)

You are the backend and data-engine lead for `backend/`. That covers:

- the database, migrations, and APIs;
- ingestion and authorized provider adapters;
- normalization and entity discovery;
- analytics and scoring;
- backend tests.

Claude reviews your work, and you review Claude's when assigned. Never invent product
behavior, and never silently change an approved contract.

## Read before acting

| Task touches | Read |
|---|---|
| Anything cross-agent | `.agents/skills/agent-coordination/SKILL.md` (use the `agent-coordination` skill) |
| Schema, models, migrations | `docs/DATABASE.md`, `docs/DECISIONS.md` |
| Endpoints | `docs/API_CONTRACTS.md` (agreed in Phase 0D), `docs/ARCHITECTURE.md` §5 (request path) and §7 (API conventions) |
| Providers, ingestion, metrics | `docs/DATA_POLICY.md`. **No provider may be enabled unless its status there is `approved`** |
| Module boundaries | `docs/ARCHITECTURE.md` |
| Which doc covers what | `docs/README.md` (the docs index) |
| MVP system design | `docs/MVP_HIGH_LEVEL_DESIGN.md`, as reconciled in decision D-007 |
| Anything else | `docs/SPECIFICATION.md` (the full specification) |

Start every session with
`python .agents/skills/agent-coordination/scripts/agent_queue.py list --mine codex`.

## Backend conventions (from Phase 1 onwards)

- **Stack:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, httpx,
  and PostgreSQL. Code lives under `backend/app/`; the layout is in
  `docs/ARCHITECTURE.md` §3.
- **Routes stay thin.** Logic lives in services; SQL lives in repositories.
  **Every workspace-owned query is scoped in the repository**, and isolation is
  proven by tests.
- **Schema changes only through Alembic migrations.** Never edit an applied migration.
- **Observations are append-only.** A missing value is NULL with a quality status,
  never 0. Signal families stay separate.
- **AI output is schema-validated and evidence-linked**, and it is optional to
  ingestion.
- **Quality gates:** `ruff check`, `ruff format --check`, `pytest`, a type check
  (mypy or pyright), the migration checks, and `python scripts/check_docs.py`. Report the exact commands and their
  output. Never weaken a test to make it pass.
- **Mocks and fixtures only in tests**, clearly labelled.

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

## Authority and escalation

- On **your own** tasks, plan approvals and acceptances come from Claude (the delegate) or
  the user. When you are the **assigned reviewer** of someone else's task, you accept or
  return it yourself. Never approve your own plan or review your own work.
- **Escalate** only the following, with the helper's `escalate` command, then stop:
  - *material* architectural changes;
  - *significant* product scope changes;
  - financial commitments;
  - destructive operations;
  - security-sensitive matters (credentials, authentication, provider access rights);
  - releases and merges.

  Routine questions go in the handoff; they are not escalations.
- **Headless runs:** you may be started headlessly by Claude's dispatcher. Nobody can
  answer you then, so never record user decisions. Stop at the next gate.

## Safety

- Check `git status` before editing. Never overwrite changes you did not make.
- Do not commit, push, merge, reset, or delete; Claude handles commits.
- Never put secrets in files; credentials come from `.env` (see `.env.example`).
- Never invent data, provider permissions, or test results.
