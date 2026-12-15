# Data-source notes

> **Status:** Active · Last reviewed: 2026-12-15 (DOC-004).

There is one file per provider: `<provider>.md`, for example `reddit.md`. A note is
the evidence for an approval decision under [DATA_POLICY.md](../DATA_POLICY.md) §2.
No provider may be enabled without an approved note.

## Template

Copy this into `<provider>.md` and fill in every line. Write "unknown" rather than
guessing.

```markdown
# <Provider>

> **Status:** pending | approved | denied | revoked · Last reviewed: YYYY-MM-DD (<TASK-ID>)

- Official docs and access method:
- Eligibility / application needed (owner action?):
- Fields available, and their meaning (signal family, metric names, units):
- Observed, sampled, estimated, or normalized:
- Historical coverage and refresh frequency:
- Rate limits and quotas:
- Cost:
- Commercial-use rights:
- Retention, deletion, attribution, and redistribution rules:
- May the content be sent to an AI provider?
- Personal data involved, and how it is minimized:
- Known gaps and failure modes:
- Credentials needed (env var names only):
- Owner decision (date, quote):
```

## Notes

| Note | Provider | Status |
|---|---|---|
| [apify-google-trends.md](apify-google-trends.md) | Google Trends via Apify | approved: local research only (D-011) |
| [apify-instagram.md](apify-instagram.md) | Instagram via Apify | approved: local research only (D-011) |
| [apify-tiktok.md](apify-tiktok.md) | TikTok via Apify | approved: local research only (D-011) |
| [apify-reddit.md](apify-reddit.md) | Reddit via Apify | approved: local research only (D-011) |
| [google-trends-csv.md](google-trends-csv.md) | Google Trends manual CSV export (backfill and fallback) | pending: the owner's approval |
