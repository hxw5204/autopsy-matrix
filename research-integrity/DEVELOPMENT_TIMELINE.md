# Development timeline — Red Queen × AUTOPSY (DEV×Sentry)

Purpose: state the fact chain, nothing more. This project argues
**difference, not independent invention** (adjudication D3/D7): the
timeline below records when each component was designed and built,
and when prior work was discovered. It does not claim the underlying
ideas were invented here, and it advertises no timestamp from before
the challenge window.

Evidence standard: dates are taken from file timestamps and dated
statements inside the files themselves. The local git history begins
2026-12-16 (first commit `0b83e5b`, 2026-12-16 23:13 UTC), so dates
before that rest on file timestamps, not on git. The external
timestamp anchor is the public repository push planned for
**2026-12-17** (same day the Sentry DSN is connected; Sentry's
server-side ingest timestamps for the `--check` trace are the second
anchor). Until that push happens, this timeline is a local record,
and it says so.

## Fact chain

| Date (2026) | Event | Source of the date |
|---|---|---|
| Dec 9 | DEV×Sentry challenge window opens; official rules require work to start inside the window | Challenge rules, read 2026-12-16 |
| Nov 26 | AgentTaint publicly posted by its author (DEV project post, 2026-11-26T15:12:54Z); PyPI `agenttaint` 1.0.x follows (1.0.1 uploaded Dec 9, 1.0.2 Dec 10) | DEV / PyPI, checked 2026-12-16 |
| Dec 10 | AgentTaint's entry in this challenge published | `rescan-2026-12-16.md` |
| Dec 12 | This project designed: `brief.md`, `brief-v2.md`; prototype gate written | File timestamps (19:44 / 23:14 / 23:22 UTC) |
| Dec 13 | `brief-v3.md`; build tree: gate ladder v0–v5, seed attack rounds, replay harness, AUTOPSY harness (three evidence packages + mechanical scorer); preregistration drafted | File timestamps (from 04:14 UTC); preregistration file states "draft prepared 2026-12-13" |
| Dec 15 | Hard benign set added; build plan finalized (`ready-to-build-2026-12-15.md`) | File timestamps |
| Dec 16 | Shortcoming audit: Sentry bridge rewritten to gen_ai conventions (DS-01); live-round runner built (DS-03); AUTOPSY diagnoser identities frozen (DS-07); economics auto-ledger (DS-08); chart scripts (DS-09) | Git commits `0b83e5b`, `22336a7`; freeze file dated 2026-12-16 |
| Dec 16 | **AgentTaint discovered by this team** during the audit's prior-art check — after the design, preregistration draft, and all components above | Audit record, `SHORTCOMINGS-dev-sentry.md` DS-05 |
| Dec 16 | Full prior-art rescan (≈195 entries, 14 full reads) + four-way adjudication (rulings D1–D10); preregistration amendment written | `rescan-2026-12-16.md`; `adjudication-2026-12-16.md`; commit `ca72d8b` |
| Dec 17 | Public repository push — **PLANNED, not yet executed** (external timestamp anchor; repository name pending Haosen's pick, proposal P-3.5) | Sprint plan |
| Dec 23 | Live rounds — **NOT YET RUN** (scheduled) | Sprint plan |
| Dec 24 | AUTOPSY run + article submission — **NOT YET RUN** (scheduled; submission deadline Dec 27, 23:59 PST) | Sprint plan |

## What this timeline does not claim

- No component is dated before the challenge window, and none is
  claimed to be.
- Dates before Dec 16 are file-timestamp evidence, labelled as such;
  they are not independently notarized, and the article does not ask
  the reader to treat them as proof of independence — only as the
  record of when the work happened, consistent with the discovery
  date above.
- UNKNOWN items: exact first-design hour on Dec 12 (only file
  timestamps survive); no earlier notes exist in this repository.
