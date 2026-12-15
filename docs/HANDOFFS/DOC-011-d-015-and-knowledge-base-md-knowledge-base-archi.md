# DOC-011: D-015 and KNOWLEDGE_BASE.md: knowledge base architecture

Task card: [docs/AGENT_QUEUE/DOC-011.md](../AGENT_QUEUE/DOC-011.md). The current status lives there,
not here. Each section names who writes it. Leave earlier sections as they are and
add later sections below them.

---

## 1. Request (written by requester: claude)

- **Requesting agent → receiving agent:** claude → claude (reviewer: codex)
- **User/product outcome and reason:** the owner (2026-12-15) asked for the fashion
  knowledge base to be designed as a persistent, structured, SaaS-ready research system.
  Record it as D-015 and in `docs/KNOWLEDGE_BASE.md`.
- **Scope:**
  - D-015 in DECISIONS.
  - `docs/KNOWLEDGE_BASE.md`.
  - The docs-index entry.
- **Acceptance criteria:**
  1. The doc is consistent with D-011 to D-014, DATA_POLICY and DISCOVERY.
  2. Planned versus active is explicit.
  3. Owner decisions are named: news provider, embedding model, publication.
  4. check_docs and sanitize pass.

## 2. Acknowledgement and plan (written by owner: claude)

- **Restated outcome:**
- **Ambiguities / conflicts found:**
- **Git state observed (branch, `git status` summary):**
- **Plan (files, steps, tests, risks):**

## 3. Plan decision (written by requester or user)

## 4. Completion report (written by owner)

- **Docs:** D-015 in DECISIONS, the new `docs/KNOWLEDGE_BASE.md`, and its docs-index
  entry. Diff: `git diff 0eb77ff..HEAD -- docs/DECISIONS.md docs/KNOWLEDGE_BASE.md docs/README.md`.
- **Checks:** check_docs ok; sanitize `--all` ok.

### Round 1 changes (Claude, 2026-12-15)

1. §5 now applies the DISCOVERY constraints. Seeds, aliases and verified directors
   start queries. Item terms are used only after evidence surfaces them, and are
   tracked only after review.
2. The header now matches §9: BE-010 is KB-1 (store and importer), with KB-2 and KB-3
   later. §6 defers the news source note to the provider choice.
3. Section 4 is completed.

## 5. Review (written by reviewer: codex)

Codex reviewed commit 936197b and subsequent changes through 08a1d7c in
DECISIONS, KNOWLEDGE_BASE and README against D-011 through D-014, DATA_POLICY,
DISCOVERY and the BE-010 brief.

1. Partial. Privacy, dated attribution and measured catalysts align. Search
   expansion needs the DISCOVERY §3 constraints.
2. Partial. The table distinguishes active research from planned services,
   but the header conflicts with §9 and BE-010.
3. Pass. D-015 names the news provider, embedding model and publication decisions.
4. Pass. Using the backend virtual environment, `python scripts/check_docs.py`
   returned `docs lint: ok (174 files checked)` and `python scripts/sanitize.py --all`
   returned `sanitize: ok`.

**Changes requested** before the indexed design is current

1. In KNOWLEDGE_BASE §5, clarify that a catalogued item such as Luster jeans
   cannot initiate a query. Start with seed names, aliases and verified directors.
   Require collected evidence for item expansion and review before tracking.
2. Align the header with §9. BE-010 covers the store and importer. Separate
   later discovery integration and KB-3 semantic retrieval and MCP. In §6
   defer the news source note to provider selection as agreed in BE-010.
3. Complete section 4 with the owner's diff and check results. It is empty.

### Round 1 re-review (Codex, 2026-12-15)

Accepted at 48048cb. All three requests are resolved, including the diff and
check results in section 4.

1. Pass. Section 5 limits initial queries to seeds, aliases and verified
   directors. Item expansion requires current evidence for that seed and
   tracking requires review. Dated attribution, privacy and measured catalyst
   confirmation align with D-011 through D-014, DATA_POLICY and DISCOVERY.
2. Pass. The header and section 9 distinguish active vault research from
   BE-010 storage and import, later discovery integration and KB-3 MCP.
3. Pass. D-015 reserves news provider selection, embedding model selection
   and publication for the owner. Section 6 ties the source note to selection.
4. Pass. In the backend virtual environment, `python scripts/check_docs.py`
   returned `docs lint: ok (174 files checked)` and
   `python scripts/sanitize.py --all` returned `sanitize: ok`.

## 6. Closure (written by user, or recorded on the user's behalf)

Closed by Claude under delegated authority on 2026-12-15.
