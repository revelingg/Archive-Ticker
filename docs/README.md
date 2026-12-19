# Docs index

Start here. Every document in `docs/` is listed below, with what it is for and when to
read it. `python scripts/check_docs.py` fails if a document is missing from this index,
if a link or path is broken, or if a focused doc lacks its dated **Status** line.

## Precedence

When documents disagree, follow this order:

1. [DECISIONS.md](DECISIONS.md)
2. The focused docs (the reference table below)
3. [MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md), for the MVP
4. [SPECIFICATION.md](SPECIFICATION.md)

A conflict you find is a bug: fix the lower-ranked document, or record a decision.

## Reference

| Document | Holds | Owner | Read when |
|---|---|---|---|
| [PRODUCT.md](PRODUCT.md) | Vision, users, workflows, MVP scope, open product decisions | Claude, with the user's approval | Any product-behavior question |
| [MVP_HIGH_LEVEL_DESIGN.md](MVP_HIGH_LEVEL_DESIGN.md) | The owner's MVP system design: components, workflows, NFR targets | User | Any architecture or scope work |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Processes, backend modules, boundaries, environments | Claude, with Codex for backend detail | Before adding a module, process, or dependency |
| [DATABASE.md](DATABASE.md) | Tables, scopes, constraints, history semantics, migrations | Codex | Before any schema or model change |
| [API_CONTRACTS.md](API_CONTRACTS.md) | Endpoints, schemas, errors, pagination | Claude drafts, Codex validates | Before any endpoint or frontend data work |
| [SCORING.md](SCORING.md) | Windows, support, scores, confidence, labels and ranked drivers | Codex | Before changing analytics or reports |
| [KNOWLEDGE_BASE.md](KNOWLEDGE_BASE.md) | The fashion knowledge base: layers, claims and citations, source permissions, dated relationships, terms, news catalysts, retrieval | Claude, with Codex for the store | Before research, knowledge-store work, or anything that cites designer history |
| [DISCOVERY.md](DISCOVERY.md) | How trends are discovered from seeds: seed graph, query generation, signal roles, extraction, tiers | Claude, with Codex for implementation | Before M4/M6 work or any change to what gets searched |
| [SOURCING.md](SOURCING.md) | The parked sourcing engine: shared expiring inventory, private preferences, lifecycle, evidence rules | Claude, with Codex for implementation | Before any marketplace or inventory work |
| [DATA_POLICY.md](DATA_POLICY.md) | Provider approval, register, metric semantics, retention | Claude, with Codex for technical handling | Before touching a provider, metric, or stored source content |
| [data-sources/](data-sources/README.md) | One note per provider (the approval evidence) | Whoever proposes the source | Before proposing or enabling a provider |
| [FRONTEND_DESIGN_SYSTEM.md](FRONTEND_DESIGN_SYSTEM.md) | Visual direction, tokens, sitemap, wireframes, components | Claude | Before any frontend work |
| [AGENT_COORDINATION.md](AGENT_COORDINATION.md) | How Claude and Codex hand off work; authority model | Claude | When you start, and before any cross-agent task |
| [SPECIFICATION.md](SPECIFICATION.md) | The original full specification (long form) | User | When a focused doc does not cover something |

## Living records

| Document | Holds |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Phases, status, next steps, and the owner's to-do list (API keys, and so on) |
| [DECISIONS.md](DECISIONS.md) | Dated decisions, which supersede the documents below them |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Short factual log: what changed, what was tested, what comes next |
| [AGENT_QUEUE/](AGENT_QUEUE/README.md) | Task cards and the decision log |
| [HANDOFFS/](HANDOFFS/) | Per-task threads: brief, plan, report, review |

## Sanitization

`scripts/sanitize.py` blocks secrets, personal data, private files, destructive commands, and
non-private commit emails, in the pre-commit and pre-push hooks. See `AGENTS.md`, under
Sanitization.

## Keeping docs current

- A task that changes behavior, a contract, or the structure updates the affected doc
  **in the same task**, and bumps that doc's `Last reviewed:` date with the task ID.
- The completion report lists **Docs updated**. Use "none needed: <reason>" when
  nothing changed.
- The reviewer checks this. Stale or contradicting docs are a blocking finding.
- A path to a file that doesn't exist yet goes on a line containing the word
  "planned". Otherwise the lint treats it as broken.
- Docs describe the **current** state. Fix wrong text in place; don't write
  corrections about it. History belongs in DECISIONS, the decision log, and git.
