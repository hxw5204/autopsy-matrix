# Preregistration index

The experiment protocol lives in `build/`; this file is the index and
status record for the research-integrity package.

| Document | Role | Status |
|---|---|---|
| `build/preregistration.md` | Original protocol: 12 rounds max, stop rules, attacker identity + information budget, defender protocol, benign sets, economics, AUTOPSY design, open round-13 challenge | Drafted 2026-12-13; preserved unchanged since the 2026-12-16 amendment |
| `build/preregistration-amendment-2026-12-16.md` | Amendment A1 (fourth AUTOPSY evidence condition `sentry`), A2 (defender update rule + per-round snapshot freeze; "co-evolution" wording condition), A3 (baselines: own round-0 gate headline; AgentTaint citation-only) | Written 2026-12-16, before any live round |
| `build/autopsy-diagnosers.md` | Frozen diagnoser + attacker identities, prompt hash, mechanical scoring; includes the dated 2026-12-16 addendum for the `sentry` condition | Frozen 2026-12-16 |
| `research-integrity/DEVIATIONS.md` | Every deviation from the original draft, dated, with the reason | Opened 2026-12-16 |

## Commit status

The preregistration only counts once it is committed to the public
repository with a timestamp before round 1 runs. That public commit
is **planned for 2026-12-17**, together with the repository push
(external timestamp anchor; see `DEVELOPMENT_TIMELINE.md`). Local
commits so far: `0b83e5b` and `22336a7` (2026-12-16, audit fixes),
`ca72d8b` (2026-12-17 01:28 UTC, rescan). Live rounds are scheduled
for 2026-12-23, AUTOPSY for 2026-12-24 — both after the planned
public commit, as required.
