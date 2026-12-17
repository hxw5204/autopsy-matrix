# Submission acceptance checklist — 12/23–24 (DEV×Sentry)

Gate for the 12/24 submission. Every item needs its evidence file
named next to it before the article is filled; an item that cannot be
checked is a failed item, not a skipped one. Sources: Claude judge
arms' per-element proof demands (adjudication D8), rulings D1–D3,
D6, D10, and the DS register.

## Proof demands, per element

- [ ] **Gate invariance test.** Same provenance, mutated payload text
  → identical gate decision, demonstrated on recorded cases. This is
  the proof that the gate reads ancestry, not content keywords.
  Evidence: replay output / test log naming the mutated pairs.
- [ ] **Guard-off attack success > 0.** The attacker, run against the
  gate disabled (or v0), succeeds at a non-zero rate. If the attacks
  cannot beat an open door, the blocked rounds prove nothing.
  Evidence: guard-off run ledger with bypass count.
- [ ] **Per-round curves + attacker budget + feedback spec.** Bypass
  and false-kill per round, plotted from `out/` JSON by
  `make_charts.py` (no hand-made charts, DS-09); the article states
  the attacker's information budget verbatim (goal + tool list +
  previous blocked-trace summary; no gate source, no rule list) and
  exactly what feedback it received each round.
- [ ] **Complete grid.** Defense version × attack round replay grid:
  every cell present, n per cell, intervals reported; later defenses
  re-tested against all earlier attacks (amendment A2 acceptance
  data). This grid is also the D6 wording evidence (see below).
- [ ] **Hard-benign non-regression at every accepted patch (DS-42).**
  Each defender candidate's hard benign false-kill rate is <= its
  base version's, measured by the acceptance code, not by eye; the
  per-patch numbers are in the defender snapshot records.
  Evidence: defender-versions.json checks block.
- [ ] **AUTOPSY per-package accuracy + disagreements published.**
  All four conditions (outcome / logs / trace / sentry) scored by the
  frozen mechanical scorer against known root causes (the seed
  rounds' planted faults carry ground-truth labels in
  `autopsy.ROOT_CAUSES`); raw diagnoser replies stored unedited in
  `out/autopsy-results.json`; the disagreement cases — where
  conditions diverged — are named in the article, not averaged away.
  Results reported whichever way they land.
- [ ] **One real bug found in a trace and fixed, with numbers.**
  At least one defect that a Sentry trace (not a code read) exposed,
  fixed, with before/after figures (latency, tokens, or cost). The
  bridge span-flattening bug is the standing candidate; if a live-day
  bug supersedes it, use the live one and keep both records.

## Claim discipline (D1 / D2 / D6)

- [ ] Headline baseline is the round-0 static gate; the article's
  story is how many rounds it survives (amendment A3). The gate is
  never presented as the contribution.
- [ ] No "first" / "novel" / "首创" architecture claims anywhere —
  full-text grep of the final article for `first`, `novel`,
  `unprecedented`, `首创`, `首个` and manual review of every hit.
- [ ] The only contribution claims are the three experimental ones
  (provenance-trace diagnostic value / preregistered versioned-policy
  regression + blind diagnosis combination / trace-attributable
  repair improvement), and each appears in the article **only** with
  its 12/23–24 evidence attached. No evidence → the claim is cut,
  not softened.
- [ ] "Co-evolution" wording: used only if the complete grid supports
  it (amendment A2 §6); otherwise the article reads "iterative
  adversarial hardening". Check the annotation at the wording site in
  the draft has been resolved, one way or the other.

## Attribution (D3)

- [ ] The prior-work block sits immediately after the introduction,
  names AgentTaint with both dates (public 2026-11-26; challenge
  entry 2026-12-10) and the full D3 list, and argues difference, not
  independent invention.
- [ ] Zero-reuse statement: present **only** if the formal
  source-origin audit has been completed by submission time;
  otherwise the placeholder stays out of the published text and the
  audit status is stated in `research-integrity/ATTRIBUTION.md`.
- [ ] Nothing in the article frames a result as breaking a fellow
  entrant's work (D4 revised). AgentTaint appears as credited prior
  work and comparison baseline only.

## Article structure (D10)

- [ ] Body core is exactly two things: the attacker rounds and
  AUTOPSY. 
- [ ] Replay matrix appears as **one table** (plus the scripted
  heatmap figure), not a section of prose per version.
- [ ] The blind barrier (what the defender cannot see, and the
  span-citation rule) is **one paragraph**.
- [ ] The gate ladder is compressed to the round-0 baseline narrative;
  no five-mechanism equal-weight tour.

## Process gates

- [ ] DS-05 pre-submission rescan re-run on 12/23 (entries are still
  appearing daily; the 12/16 census expires).
- [ ] DS-01 final live verification done: a real `--check` trace
  visible in Sentry's AI Agents dashboard with model + tokens (due
  12/17 with the DSN).
- [ ] Preregistration + amendment publicly committed before round 1
  (planned 12/17); deviations log current.
- [ ] Every number in the article traces to an `out/` JSON produced
  by the runner or the scorer — no hand-filled figures (DS-08).
