# Development log

Short and factual: what changed, what was tested, what failed, and what comes next.

---

## 2026-12-13: Phase 0A coordination foundation (Claude)

**Branch:** `claude/COORD-000-agent-coordination`

**Changed:**
- Added the coordination skill:
  - `.agents/skills/agent-coordination/` (canonical): `SKILL.md`,
    `references/protocol.md`, `assets/handoff_template.md`, `scripts/agent_queue.py`.
  - `.claude/skills/agent-coordination/SKILL.md` (pointer).
- Added `docs/AGENT_COORDINATION.md`, `docs/AGENT_QUEUE/` (README and COORD-001 card),
  and `docs/HANDOFFS/COORD-001-*.md`.
- Wrote minimal `AGENTS.md` and `CLAUDE.md`.
- Renamed the product to Archive Ticker (D-003).
- Moved the specification to `docs/SPECIFICATION.md` and wrote a public `README.md`
  (D-004).
- Added `.gitignore`. Stopped tracking `PROJECT_OWNER_GUIDE.md`; the local file is kept.
- Renamed `docs/PRODUCTS.md` to `docs/PRODUCT.md`. Added an `API_CONTRACTS.md`
  placeholder.

**Tested:**
- Ran `agent_queue.py` in a throwaway repo through the full lifecycle, including a
  `changes_requested` round-trip. Result: passed.
- Checked 7 refusal cases: wrong role, self-approval, a user decision recorded
  without `--by`, duplicate pickup, skipping the plan, an agent closing a task, and
  reopening without `REOPEN:`. All were refused as expected.
- Ran `validate`: ok.

**Not yet verified:** that Codex discovers and follows the skill. This is test
COORD-001, which needs the owner to open Codex.

**Next:** Codex picks up COORD-001, followed by Claude's plan review, Codex's
implementation, and Claude's final review.

## 2026-12-13: COORD-001 closed; COORD-002 delegated autonomy and dispatch (Claude)

**Changed:**
- COORD-001 was reviewed and accepted (5 of 5 criteria) and closed. The Phase 0A
  end-to-end test passed.
- Under COORD-002, added:
  - delegated authority and escalation (`decision_level`);
  - the automatic `DECISION_LOG.md`;
  - enforcement that no agent approves its own plan or reviews its own work;
  - `dispatch_codex.py` for headless Codex runs.
- Updated the skill, the protocol, `AGENTS.md`, `CLAUDE.md`, and the docs. Recorded
  decisions D-005 and D-006.

**Tested:**
- Authority rules in a throwaway repo: all expected refusals happened.
- Read-only headless `codex exec` smoke test: passed.
- The write-mode dispatch is exercised by Codex's review of COORD-002.

**Outcome:**
- COORD-002 was reviewed by Codex in 3 dispatched rounds.
  - Round 1: 4 blocking findings: plan-approval bypass via `blocked`, reassignment
    skipping `ready`, broken dispatch round counting, and merge authority conflicting
    with specification §16.
  - Round 2: 3 edge cases in the fixes.
  - Round 3: accepted.
- `test_agent_queue.py` was added: 23 tests, all passing. 11 of them failed before
  their fixes.
- Merges into `main` stay with the user, batched with pushes per milestone.
- Dispatch 1 stopped on an uncommitted file. That led to the rule: commit before
  every dispatch.

**Next:** Phase 0B: repository audit, `CLAUDE.md` and `AGENTS.md` expansion, focused
docs, and the specification §16 amendment referencing D-005.
