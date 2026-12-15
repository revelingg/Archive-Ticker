# BE-002: Expand seed catalog (Japanese/European/American/vintage) with aliases; move seed list to a data file

Task card: [docs/AGENT_QUEUE/BE-002.md](../AGENT_QUEUE/BE-002.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → codex (reviewer: claude)
- **User/product outcome and reason:** D-010 item 3. The owner: "the current brands need to
  be populated more with both japanese european and american brands even vintage
  designer and so on raf simmons etc". The slice entities (Saint Laurent, Dior) also
  need their real-world aliases ("saint laurent paris", "SLP", "YSL"), since search
  interest is split across names.
- **Background and relevant decisions:** M1 seeds 31 designers from
  `repositories/seed.py`, with two aliases. Seed scope is the default workspace and
  matching is NFC plus casefold (BE-001 plan decision).
- **Scope (included):**
  1. Move the seed catalog into a **data file**, `backend/app/seed_data/catalog.json`,
     so that curators can grow it without code changes. The seed stays idempotent,
     with stable IDs per canonical name. Existing rows and IDs are unchanged; the new
     ones are added.
  2. Each entry: `{ canonical_name, entity_type: "designer", origin_country?, aliases:
     [{ alias, verification_status }] }`. Use `verified` for official or common
     alternative names and `unverified` for abbreviations and misspellings, which are
     ambiguous for matching.
  3. **Aliases to add to existing seed designers:**
     - Saint Laurent: Saint Laurent Paris (verified), Yves Saint Laurent (verified),
       YSL (unverified), SLP (unverified)
     - Dior: Christian Dior (verified), Dior Homme (verified), Dior Men (verified)
     - Comme des Garçons: Comme des Garcons (verified), CDG (unverified)
     - Maison Margiela: Martin Margiela (verified), Margiela (verified), Maison Martin
       Margiela (verified)
     - Raf Simons: **Raf Simmons (unverified, a common misspelling)**
     - Jean Paul Gaultier: Gaultier (verified), JPG (unverified)
     - Dolce & Gabbana: Dolce and Gabbana (verified), D&G (unverified)
     - Junya Watanabe: Junya (unverified)
     - Yohji Yamamoto: Yohji (unverified)
     - Issey Miyake: Issey (unverified)
     - Hysteric Glamour: Hysteric (unverified)
     - Mastermind Japan: Mastermind (unverified), MMJ (unverified)
     - Number (N)ine: keep the existing Number Nine and N(N)
  4. **New designers.** Each has `origin = seed`; aliases as listed:
     - **Japanese:**
       - A Bathing Ape [BAPE (verified)]
       - Human Made
       - Needles
       - Kolor
       - Auralee
       - Wacko Maria
       - Fragment Design [fragment (unverified)]
       - The Soloist [TAKAHIROMIYASHITA The Soloist (verified)]
       - Maison Mihara Yasuhiro [Mihara Yasuhiro (verified)]
       - Noir Kei Ninomiya
       - Kenzo
       - Kansai Yamamoto
       - Sasquatchfabrix
       - Doublet
       - Lad Musician
       - Porter [Porter Yoshida & Co. (verified)]
       - 45R
     - **European:**
       - Martine Rose
       - Craig Green
       - Walter Van Beirendonck
       - Dries Van Noten
       - Vivienne Westwood
       - Alexander McQueen [McQueen (verified)]
       - Jil Sander
       - Miu Miu
       - Bottega Veneta
       - Givenchy
       - Versace [Gianni Versace (verified)]
       - Moschino
       - Carol Christian Poell [CCP (unverified)]
       - Guidi
       - Vetements
       - Acne Studios
       - Our Legacy
       - Stone Island
       - C.P. Company [CP Company (verified)]
       - Lemaire
       - Loewe
       - Louis Vuitton [LV (unverified)]
       - Hermès [Hermes (verified)]
       - Chanel
       - Burberry
       - Balmain
       - Kiko Kostadinov
       - Haider Ackermann
       - Paul Harnden
       - A.F. Vandevorst
       - Dirk Bikkembergs [Bikkembergs (verified)]
     - **American:**
       - Ralph Lauren [Polo Ralph Lauren (verified)]
       - Marc Jacobs
       - Calvin Klein [CK (unverified)]
       - Tom Ford
       - Supreme
       - Stüssy [Stussy (verified)]
       - Fear of God [FOG (unverified)]
       - Gallery Dept. [Gallery Department (verified)]
       - ERL
       - Enfants Riches Déprimés [Enfants Riches Deprimes (verified), ERD (unverified)]
       - Bode
       - Thom Browne
       - Engineered Garments
       - Levi's [Levis (verified)]
       - Carhartt [Carhartt WIP (verified)]
       - Hood By Air [HBA (unverified)]
       - Off-White [Off White (verified)]
       - 1017 ALYX 9SM [ALYX (verified)]
     - **Vintage and archive houses:**
       - Mugler [Thierry Mugler (verified)]
       - Azzedine Alaïa [Alaïa (verified), Alaia (verified)]
       - Claude Montana [Montana (unverified)]
       - Romeo Gigli
       - Gianfranco Ferré [Gianfranco Ferre (verified)]
       - Maurizio Amadei [m.a+ (verified)]
       - Takeo Kikuchi
- **Explicit exclusions:**
  - No `person` entities. People such as Jun Takahashi or Hedi Slimane are later
    curation, with relationships.
  - No new tables, and no API changes.
- **Dependencies and prerequisites:** M1 (BE-001), accepted.
- **Error, missing-data, and failure behavior:**
  - The seed validates the data file: names are unique after normalization; no alias
    collides with another designer's canonical name or alias; a bad file **fails the
    seed transaction** without partial writes.
  - Alias pairs that collide across designers are reported, not silently merged.
- **Acceptance criteria (each one verifiable):**
  1. The seed loads from `seed_data/catalog.json`. The 31 existing IDs are unchanged.
  2. After seeding, the entity count is 31 + the new designers above, and the alias
     count matches the file. Running the seed twice changes nothing.
  3. A collision test: a data file with a duplicate alias across two designers fails
     cleanly, leaving no rows.
  4. API search (`q=slp`, `q=raf simmons`, `q=ysl`) finds the right entity in tests.
  5. ruff, mypy, and pytest are offline-green. Claude runs the postgres tests and the
     live seed.
  6. DATABASE.md or README are updated if the seed process changes.
     `check_docs.py` passes.
- **Branch/worktree expectations:** `claude/FE-002-frontend-shell`. M2 is unmerged
  pending the owner's approval; this stacks on it, one agent at a time. Do not commit.
- **Approval gates and open questions for the user:** None. This is owner-directed
  content (D-010).
## 2. Acknowledgement and plan (written by owner: codex)

- **Acknowledged:** Clean tree on `claude/FE-002-frontend-shell`. Preserve existing IDs,
  validate the expanded JSON catalog before writes, and test reseeding and alias search.
  No open questions. Omit optional countries where the brief supplies no country.
- **Plan:** `plan_required: false`: the content and behavior are fully specified in the brief.
## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- Packaged 104 designers and 55 aliases. Validation rejects normalized collisions
  before any insert. The seed preserves existing IDs and edits on reruns.
  Optional countries remain unset. No scope deviations.
- Inspect `git diff` for README.md, docs/DATABASE.md, this handoff, the card,
  backend/pyproject.toml, app/repositories/seed.py and tests/{conftest,test_catalog}.py
  under backend. Also inspect the new backend/app/seed_data/catalog.json and
  backend/tests/test_seed.py. No deletions.
- Used backend/.venv because the system Python alias was inaccessible.
  A Python comparison with `git show HEAD:backend/app/repositories/seed.py`
  confirmed all 31 original names and the UUID function are unchanged.
- From backend, `ruff check` returned `All checks passed!`,
  `ruff format --check` returned `27 files already formatted`,
  `mypy app tests` returned `Success: no issues found in 25 source files`,
  and `alembic heads` returned `0001 (head)`.
- `pytest -q -m "not postgres"` gave 18 passes and two fixture setup errors
  (`PermissionError: [WinError 5] Access is denied` in the pytest temp directory).
  `pytest -q -m "not postgres" --basetemp=.pytest_cache/be002-4937 --tb=short`
  returned `20 passed, 19 deselected, 1 warning in 1.00s` (Starlette httpx
  deprecation). SQLite covered collisions, repeat seeding and all three searches.
  Claude runs PostgreSQL migration tests and live seeding per the brief.
- Updated README.md and docs/DATABASE.md. From root, `python scripts/check_docs.py`
  returned `docs lint: ok (25 files checked)`.

## 5. Review (written by reviewer: claude)

**Verification run by Claude, 2026-12-15:**

| Check | Result |
|---|---|
| `seed_data/catalog.json` | **104 designers** (31 existing + 73 new, matching the brief: Japanese 17, European 31, American 18, vintage 7) and **55 aliases** |
| ruff, ruff format, mypy | All passed; 27 files formatted; no issues in 25 files |
| `pytest -q` (including postgres) | **39 passed** (27 before) |
| Live seed ×2 on the local database | 104 entities. 57 aliases = the 55 from the file + 2 the **owner added through the UI** on Undercover ("JohnUNDERCOVER", "JonioUndercover"), which are left untouched. A diff of the database against the file shows nothing missing |
| Live API search (rebuilt api) | `slp` → Saint Laurent; `ysl` → Saint Laurent; `raf simmons` → Raf Simons; `christian dior` → Dior; `bape` → A Bathing Ape; `stussy` → Stüssy |

**Criteria:**

1. PASS. The seed loads from the data file and the existing IDs are unchanged.
2. PASS. The counts match, and two runs are idempotent.
3. PASS. The collision test is included in the suite.
4. PASS. The search tests pass, confirmed live.
5. PASS.
6. PASS. README and DATABASE are updated; the lint is ok.

**Decision:** accepted.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed 2026-12-15 by Claude as the delegate (D-005).
