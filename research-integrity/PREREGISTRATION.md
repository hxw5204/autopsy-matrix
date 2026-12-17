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
**has landed**: snapshot commit `a8be429`, pushed 2026-12-17 01:47
UTC to **github.com/hxw5204/autopsy-matrix** (repository created
2026-12-16 as `redqueen-autopsy`, renamed to `autopsy-matrix` on
2026-12-16; GitHub redirects the old URL). The snapshot proves the
file state at push time. It does not carry the local commit history,
so the local commits below are a local record only — cited here for
completeness, explicitly **not** publicly verifiable (remedy tracked
as DS-45: commit a git bundle of the local history into the public
repo). Local commits: `0b83e5b` and `22336a7` (2026-12-16, audit
fixes), `ca72d8b` (2026-12-17 01:28 UTC, rescan), `73aa976`
(2026-12-17, adjudication landing). Scored live rounds are scheduled
for 2026-12-23, AUTOPSY for 2026-12-24 — both after the public
commit, as required.

## How to verify the local history (DS-45)

The public snapshot commits prove file states at push time, not the
local commit-by-commit history. That history is published as a git
bundle at `research-integrity/local-history.bundle`:

    git clone research-integrity/local-history.bundle verify-clone
    cd verify-clone && git log --oneline

The bundle necessarily excludes the single commit that adds the
bundle file itself (a bundle cannot contain its own carrier commit);
that exclusion is disclosed here and in the carrier commit message.
Every earlier local commit — including the preregistration,
adjudication, audit and fix-wave commits — is inside the bundle and
independently checkable with `git bundle verify`.
