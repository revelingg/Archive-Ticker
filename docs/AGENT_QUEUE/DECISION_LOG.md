# Decision log (delegated decisions and escalations)

Append-only. The queue helper writes these entries automatically whenever an agent:

- approves a task,
- approves or returns a plan,
- accepts or returns work,
- closes, cancels, reassigns, or reopens a task, or
- escalates a task to the user.

The user reviews this file at their convenience. To overturn a decision, tell Claude;
the reversal is logged as a new entry. Material decisions also get a record in
`docs/DECISIONS.md`.

| Time (UTC) | Task | Decision | By | Rationale |
|---|---|---|---|---|
| 2026-12-13T05:41:35Z | COORD-002 | awaiting_approval → ready | user (recorded by claude) | User: 'update our agent coordination protocol to establish delegated autonomy ... Evaluate automated Codex invocation to minimize manual handoffs.' |
