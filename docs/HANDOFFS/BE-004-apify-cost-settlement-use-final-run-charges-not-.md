# BE-004: Apify cost settlement: use final run charges, not the terminal-state snapshot

Task card: [docs/AGENT_QUEUE/BE-004.md](../AGENT_QUEUE/BE-004.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** the M3a budget guard must count what
  Apify actually charges. The live verification on 2026-12-15 (run
  `stbQVH4A3qESWO28v`, Dior Jeans backfill) recorded **$0.00005**. Apify's final
  `usageTotalUsd` is **$0.00605**: one $0.006 result event plus a $0.00005 start
  event. The client reads `usageTotalUsd` in the poll response that first shows
  `SUCCEEDED`, which is before the result event is posted. Every run is undercounted
  by about $0.006, so the monthly cap would be overrun. Claude corrected that row by
  hand in the local database.
- **Background:** D-011; ROADMAP M3a spend safety; BE-003 sections 4 and 5.
- **Facts from the live run record** (`GET /v2/actor-runs/{id}`):
  - `pricingInfo.pricingModel=PAY_PER_EVENT`.
  - `pricingInfo.pricingPerEvent.actorChargeEvents.<event>.eventPriceUsd`.
  - `chargedEventCounts` / `accountedChargedEventCounts`, keyed by event name.
  - `eventUsage.<event>.eventTotalUsd`.
  - `usageTotalUsd` (0.00605 once final).
  - The dataset holds 1 item.
- **Scope (included):**
  1. Fetch the dataset first, then re-read the run (`GET actor-runs/{id}`) before
     settling cost.
  2. Compute the settled cost as the **maximum** of:
     - `usageTotalUsd`;
     - the sum of `eventUsage[*].eventTotalUsd`;
     - the dataset item count × the primary event's `eventPriceUsd`, plus each
       one-time event's charge.
  3. If the run record's charges still cover fewer results than the dataset items,
     keep the ceiling: do not settle at the lower figure.
  4. Write nothing persisted from the response apart from the decimal cost.
- **Explicit exclusions:**
  - No schema change.
  - No change to admission rules.
  - No social Actors.
- **Error and failure behavior:**
  - If the re-read fails, keep the reservation at its ceiling (cost stays unknown).
  - Never settle below a figure already observed.
- **Security, privacy:** the token never appears in errors, logs or runs (the existing
  tests stay green). Fixtures are synthetic and labelled `__fixture`.
- **Acceptance criteria:**
  1. A fixture reproducing the live sequence settles at 0.00605, not 0.00005. In that
     sequence, the terminal poll shows 0.00005 and the re-read shows 0.00605 with
     `eventUsage`.
  2. A re-read with charges lagging the dataset count keeps the ceiling.
  3. A failed re-read keeps the ceiling, and the run is still recorded.
  4. ruff, format, mypy and the offline pytest are green. check_docs and
     `sanitize --all` are ok. The Apify Trends source note's Cost line states the
     verified behavior.
- **Required tests:** the cases above, in `tests/test_collection__fixture.py` or a
  new `__fixture` test. Claude re-runs the postgres suite.
- **Branch:** continue on `codex/BE-003-m3a-apify-trends`. Do not commit.
- **Approval gates:** none. There are no live calls; Codex has no network.

## 2. Acknowledgement and plan (written by owner: codex)

- **Restated outcome** Count final Trends charges and retain the reservation when billing is incomplete.
- **Ambiguities** Event names are unspecified. Use pricing metadata and treat uncertain coverage conservatively.
- **Git state** Clean on `codex/BE-003-m3a-apify-trends`.
- **Plan** Re-read after dataset retrieval in the Apify client, check result coverage and take the highest observed or computed decimal cost. Exercise late, missing and failed charges in collection fixtures, update the Trends note and run offline checks.

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Summary** The client checks billing after dataset retrieval. Synthetic collection runs settled at $0.00605 in the reported sequence and kept the full reservation on lag or HTTP failure. Tests also cover higher prior totals, event sums and price-based minimums.
- **Files** See `git diff` for backend/app/providers/apify.py, backend/tests/test_collection__fixture.py, the Trends note, card and handoff. No additions or deletions of tracked files.
- **Commands** Used the backend virtual environment because the system Python alias was inaccessible. From backend with `$p` pointing to its Python executable
  - `& $p -m ruff format app/providers/apify.py tests/test_collection__fixture.py` — 2 files reformatted
  - `& $p -m ruff check` — All checks passed!
  - `& $p -m ruff format --check` — 38 files already formatted
  - `& $p -m mypy app tests` — Success: no issues found in 35 source files
  - `& $p -m pytest -q -m "not postgres" --tb=short` — 38 passed, 37 deselected, 1 warning, 4 errors. PermissionError: [WinError 5] Access is denied (default temporary directory, personal path omitted).
  - With `$tmp=".pytest_cache/be004-"+[guid]::NewGuid()`, `& $p -m pytest --basetemp $tmp -q -m "not postgres" --tb=short` — 42 passed, 37 deselected, 1 warning in 1.79s (Starlette TestClient deprecation).
- **Verification limits and follow-up** Claude runs PostgreSQL and migration checks. HTTP was mocked throughout. Event flags are synthetic. The client accepts one identifiable primary event or the sole non-start event and retains the ceiling on ambiguous pricing. No scope deviations.
- **Docs updated** docs/data-sources/apify-google-trends.md. From root, `& $p scripts/check_docs.py` — docs lint: ok (29 files checked)
- **Sanitization** `& $p scripts/sanitize.py --all` — sanitize: ok. No allow markers.

## 5. Review (written by reviewer: claude)

**Claude, 2026-12-15.**

- **Inspected:** the `apify.py` diff.
  - The run is re-read after the dataset is fetched.
  - The cost settles at the highest of `usageTotalUsd`, the summed event usage, and
    items × primary price plus one-time charges.
  - Lagging or ambiguous billing returns None, so the ceiling is kept.
  - The re-read errors are suppressed without persisting the response.
  - Applied to the live run record (1 result event and 1 start event charged), the
    rule settles at 0.00605.
- **Re-run:**
  - ruff, format and mypy: clean.
  - **Full pytest, including PostgreSQL: 79 passed.**
  - check_docs and sanitize `--all`: ok.
- **Acceptance criteria 1–4:** pass.
- **Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
