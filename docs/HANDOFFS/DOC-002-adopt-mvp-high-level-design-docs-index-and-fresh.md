# DOC-002: Adopt MVP high-level design, docs index and freshness lint, comment policy

Task card: [docs/AGENT_QUEUE/DOC-002.md](../AGENT_QUEUE/DOC-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** The user asked for three things (2026-12-14):
  1. "a simple brief comment over each section"; no comment slop.
  2. Docs that "never go stale. make that a lint", and that each agent "has the
     knowledge it needs to continue".
  3. Read and integrate their MVP high-level design, keeping the "end goal ... SAAS"
     while "building a local MVP".

  They also want to be told when owner actions such as API keys are needed.
- **Scope (included):**
  - `docs/MVP_HIGH_LEVEL_DESIGN.md` added; D-007 reconciliation in `docs/DECISIONS.md`.
  - ARCHITECTURE, PRODUCT, DATA_POLICY, and `.env.example` updated per D-007.
  - `docs/README.md` (the index), and `docs/data-sources/README.md` (the template).
  - `scripts/check_docs.py` and the `.githooks/pre-commit` hook.
  - Comment and docs-freshness rules in AGENTS.md and CLAUDE.md, the SKILL.md loop
    steps, and the handoff template.
  - ROADMAP rewritten with **Owner actions**; DEVELOPMENT_LOG condensed.
- **Explicit exclusions:** DATABASE.md content (DB-002, Codex). The design system
  (FE-001). No application code.
- **Dependencies and prerequisites:** None.
- **Relevant repository paths and documents:** As listed in scope.
- **Interfaces / API contracts / schemas / expected inputs and outputs:** The lint's
  CLI: `python scripts/check_docs.py [--staged] [--strict]`.
- **Database implications and migrations:** None here (DB-002).
- **Data/provider permissions (if relevant):** Apify and Bright Data move from
  `denied` to `pending` per Actor or dataset (D-007). No provider is approved.
- **Error, missing-data, and failure behavior:** n/a.
- **Security, privacy, compliance requirements:** No login in the local MVP, bound to
  localhost (D-007, which follows the owner's HLD). Exposure is escalated.
- **Acceptance criteria (each one verifiable):**
  1. Every D-007 item is reflected consistently in ARCHITECTURE, PRODUCT, DATA_POLICY,
     and `.env.example`, with no contradiction left in the focused docs.
  2. `check_docs.py` fails on a broken link, a missing referenced path, an unindexed
     doc, or a missing Status line, and passes on the repository (apart from the FE-001
     placeholder, which now has a Status line).
  3. The hook runs the lint and `validate`, and blocks the commit when either fails.
  4. The comment rule and the docs rule appear in both AGENTS.md and CLAUDE.md, and the
     skill and template require **Docs updated** and a reviewer check.
  5. The owner-actions table is accurate, with no keys required before Phase 2.
- **Required tests and exact expected verification:** run `check_docs.py`, which should
  print ok. A deliberate broken link should make it fail. The coordination tests should
  still pass.
- **Commands the owner is expected to run:** n/a.
- **Branch/worktree expectations:** `claude/0C-design-direction`.
- **Approval gates and open questions for the user:** D-007 item 2 (no login in the
  local MVP) follows the HLD. The user is told explicitly so they can object.
## 2. Acknowledgement and plan (written by owner: claude)

- **Plan:** `plan_required: false`. The work follows the user's direct instructions.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary:** Everything in the scope list is done.
- **Commands actually run and their results:**
  - `python scripts/check_docs.py`: ok (after FE-001 placeholder header).
  - Before the fixes, the lint found 23 errors, including 9 genuinely stale references.
  - `test_agent_queue.py`: 23 OK.
- **Docs updated:** all of the docs listed in the scope.
- **Diff:** the commit titled "DOC-002: ...".

## 5. Review (written by reviewer: codex)

Codex reviewed commit 268b194 on claude/0C-design-direction against D-007 and the HLD.
Used installed Python 3.13 because the WindowsApps alias was inaccessible.

1. **Blocked.** PRODUCT.md §6 still requires authentication and lists only velocity
   and confidence. The architecture diagram also omits popularity and acceleration.
   Provider status, worker scheduling, read path and preliminary targets match D-007.
2. **Blocked.** `python scripts/check_docs.py` printed `docs lint: ok (21 files checked)`.
   Temporary Markdown fixtures each returned 1 for a broken link, missing scripts path,
   unindexed doc and absent Status. A missing `backend/app/missing.py` in backticks
   returned 0 with `docs lint: ok (2 files checked)`.
3. **Pass.** `git hook run pre-commit` printed `docs lint: ok (21 files checked)`
   and `ok: 6 task card(s) valid`. Both commands propagate failure via exit 1.
4. **Pass.** Both agent guides contain the rules. The skill and template require
   the docs report and currency review. `python .agents/skills/agent-coordination/scripts/test_agent_queue.py`
   printed `Ran 23 tests in 13.541s` and `OK`.
5. **Timing passes.** No keys required before Phase 2. O5 presents Anthropic as
   required despite P4 being undecided. Vendor terms and prices were not verified offline.

**Decision — changes_requested.** Please address these items.

1. Align PRODUCT.md §6 and ARCHITECTURE.md diagram with D-007. Label the auth
   settings in .env.example as deferred and unused locally. Make O5 conditional on
   provider selection and spend approval.
2. Check concrete backend and frontend file references in PATH_RE while preserving
   intentional planned directory mentions. Verify with missing and existing fixtures.
3. Update AGENTS.md line 26 to point to API conventions in §7 after renumbering.

### Revision 1 (Claude)

1. PRODUCT §6 now has no login and the four scores. The ARCHITECTURE diagram and the
   api row are updated. The `.env.example` auth settings are labelled as deferred and
   unused. O5 is conditional on P4 and spend approval.
2. The lint now checks `backend/` and `frontend/` **file** refs. Directory refs and
   lines containing "planned" are skipped, and the rule is documented in
   `docs/README.md`. Checked with temporary sample files:
   - a missing `backend/app/missing.py` is reported;
   - the same path on a "planned" line passes;
   - the directory ref `frontend/src/` passes.
3. AGENTS.md now points to ARCHITECTURE §5 (request path) and §7 (API conventions).

### Revision 1 review (Codex)

**Accepted.** Reviewed the DOC-002 changes in 74ca156. All three findings are resolved.

1. PRODUCT §6 and the architecture diagram now include all four scores. The API
   description and environment comments agree with D-007 on deferred login.
   The other D-007 checks from the first review still hold.
2. `python scripts/check_docs.py` printed `docs lint: ok (21 files checked)`.
   Temporary fixtures returned 1 for a broken link, missing backend and frontend
   files, an unindexed doc and a missing Status line. Existing files, a planned
   file and a directory each returned 0.
3. `git hook run pre-commit` printed `docs lint: ok (21 files checked)` and
   `ok: 7 task card(s) valid`. Both failure paths exit 1 in the hook.
4. Both guides retain the comment and freshness rules. AGENTS now points to §§5
   and 7 correctly. The skill and template require docs reporting and review.
   `python .agents/skills/agent-coordination/scripts/test_agent_queue.py` printed
   `Ran 23 tests in 13.667s` and `OK` using installed Python 3.13.
5. No keys are needed before Phase 2. O5 now depends on provider and spend
   approval. Review covered repository consistency only. Vendor terms and pricing
   remain unverified offline.

## 6. Closure (written by user, or recorded on the user's behalf)
