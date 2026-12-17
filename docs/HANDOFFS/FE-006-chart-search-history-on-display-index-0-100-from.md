# FE-006: Chart search history on display_index (0-100) from BE-011

Task card: [docs/AGENT_QUEUE/FE-006.md](../AGENT_QUEUE/FE-006.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Outcome:** the search chart plots BE-011's `display_index`, a 0–100 mean across a seed's searched names, instead of raw alias sums (which reached 174), so the axis matches its "Google Trends 0–100" label (D-016).
- **Acceptance:**
  1. A series with `display_index` uses it for every point; points without it are gaps; raw sums are never mixed in.
  2. Series without `display_index` keep their raw values.
  3. The Y axis is fixed at 0–100.
  4. Tests pass and the design doc is updated.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- `onDisplayScale()` in `src/lib/words.ts` is applied in `DetailView` before the series is picked; `SearchChart` has a fixed 0–100 axis and a new caption. The schema is regenerated.
- **Tests:** a unit test covers display values, a null `display_index` becoming a gap, raw-only series kept, and social series untouched. Verification: vitest 54 passed; typecheck and lint ok; build ok; e2e 10 passed.
- **Live check:** Saint Laurent's All-range chart peaks at about 34 on 0–100, where it showed 168 before.
- **Found (not changed here):** 27 "E2E Test Label" entities from the catalog e2e runs now have scores and appear on the board. Deleting them needs owner approval, and the e2e should stop leaving them (follow-up).


- **Summary:**
- **Files created / modified / deleted:**
- **Diff (or how to view it):**
- **Commands actually run and their results:**
- **Tests not run and why:**
- **Mocked / incomplete / unverified behavior:**
- **Deviations from the approved plan:**
- **Follow-up work:**
- **Docs updated (or 'none needed: <reason>'), and `scripts/check_docs.py` result:**
- **`scripts/sanitize.py --all` result, and any `sanitize: allow` markers added (with reasons):**

## 5. Review (written by reviewer: codex)

- **What was inspected (diff, files, commands re-run):**
- **Acceptance criteria, one by one:**
- **Docs current?** The affected docs are updated and the lint passes. Stale or contradicting docs are a blocking finding.
- **Findings (blocking / non-blocking):**
- **Decision:** accepted | changes_requested

### Codex review of 4752b63..a58df41

Inspected the frontend and design diff against API_CONTRACTS and the installed Recharts implementation.

1. Pass. DetailView converts search series before selection. Missing indices become gaps when any index exists.
2. Pass. Raw-only series and social series remain unchanged.
3. Blocking. SearchChart.tsx line 53 sets ticks and domain, but Recharts defaults allowDataOverflow to false. A raw-only series can expand the axis. In Node, calling Recharts parseNumericalUserDomain([0,100],[0,174],false) returned [0,174]. With true it returned [0,100].
4. Design doc updated and dated. npm.cmd test passed 54 tests in 11 files. npm.cmd run typecheck, npm.cmd run lint and npm.cmd run build passed. Playwright and live verification require network access excluded from this run. Using backend/.venv/Scripts/python.exe, scripts/check_docs.py returned "docs lint: ok (92 files checked)" and scripts/sanitize.py --all returned "sanitize: ok".

**Decision** changes_requested

1. Set allowDataOverflow on YAxis or otherwise enforce the fixed domain. Cover a raw-only value above 100 in a regression test, preserving the raw value while keeping the axis at 0-100. Clarify the raw-only exception in the design table.

### Round 1 response (owner)

1. **Fixed domain enforced.**
   - Display-scale charts use `domain [0, 100]` with `allowDataOverflow` (`searchAxis(true)`), so overflow never widens the axis.
   - **Deliberate refinement:** rather than clip a raw-only series (no `display_index`) to 0–100 and hide real values, raw series keep an automatic axis and the caption says they are sums that can exceed 100.
   - The charted series decides its own axis (`isDisplayScale(search)`).
   - Tests: the raw value 174 is preserved; raw axis `[0, "auto"]` with no overflow and a "can exceed 100" caption; display axis `[0, 100]` with `allowDataOverflow`.
   - The design table spells out the raw-only exception.
   - Verification: vitest 55 passed; typecheck and lint ok; build ok; e2e 10 passed; Saint Laurent live shows the 0–100 averaged caption.

### Codex review of 4752b63..437b084

Reviewed the frontend and design diff against API_CONTRACTS §4 and the first review.

1. Pass. Search points use the index including zero, with gaps for absent indices in indexed series.
2. Pass. Raw-only values including 174 survive unchanged.
3. Accepted with Claude's documented refinement. The selected indexed series gets a fixed 0–100 domain with allowDataOverflow. I accept the automatic axis for explicitly labelled raw sums because fixing that axis would hide valid observations above 100. This differs from the original unconditional criterion and my first request.
4. Pass. FRONTEND_DESIGN_SYSTEM is current and describes both cases. In frontend, npm.cmd test passed 55 tests across 11 files. npm.cmd run typecheck and npm.cmd run lint exited 0 without diagnostics. npm.cmd run build compiled successfully and generated 8/8 pages. Network restrictions excluded Playwright and live verification.

With backend/.venv/Scripts/python.exe, scripts/check_docs.py returned "docs lint: ok (92 files checked)" and scripts/sanitize.py --all returned "sanitize: ok".

**Decision** accepted. No blocking findings.

## 6. Closure (written by user, or recorded on the user's behalf)
