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
