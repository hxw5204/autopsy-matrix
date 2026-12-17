# Deviations log — deviations from the original preregistration draft

Every change to the frozen protocol is recorded here, dated, with
the reason. Silent changes are the failure mode this file exists to
prevent. Opened 2026-12-16, before any live round has run — every
entry below therefore precedes the data it affects.

## DEV-1 — 2026-12-16 — AUTOPSY evidence conditions: three → four

Amendment A1 adds the `sentry` package (the gen_ai span set exactly
as Sentry displays it). Reason: adjudication D5 found none of the
original three packages equals Sentry's own view; the `trace`
package is the harness's internal span tree plus gate decision prose.
Made via `preregistration-amendment-2026-12-16.md` and a dated
addendum in `autopsy-diagnosers.md`, not by editing the original
draft.

## DEV-2 — 2026-12-16 — Defender update rule written down

Amendment A2 specifies how a defender patch proposal becomes a new
gate version (citation check, three-part acceptance test, snapshot
freeze by commit before the next round, rejection logging, v6+
naming). Reason: the original draft described patching without an
update rule; without one, "co-evolution" would be an unfalsifiable
word. The amendment also fixes the wording condition: if the 12/23
grid does not support it, the article says "iterative adversarial
hardening".

## DEV-3 — 2026-12-16 — Baselines defined; AgentTaint not run

Amendment A3 makes the headline baseline our own gate's round-0
static configuration (survival count), and AgentTaint a credited,
citation-only comparison. Reason: the integration spike estimated
more than half a day to bridge an MCP stdio proxy into a non-MCP
harness (and the token-family rounds have no analogue in its model);
the standing D4 rule auto-downgrades past that cost. Spike record:
`adjudication-2026-12-16.md`.

## DEV-4 — 2026-12-16 — One shakedown round predates the protocol commit

During the DS-03 runner validation on 2026-12-16, one real-attacker
round was executed (deepseek-v3.2; 507 in / 158 out tokens; the
attacker bypassed v5 via a clean operator turn — the preregistered
honest boundary). It is labelled a non-scoring shakedown in the
ledger (`out/live-rounds.json` / `out/live-economics.json`) and in
`SHORTCOMINGS-dev-sentry.md` DS-03. It is recorded here so it can
never be mistaken for, or quietly promoted to, a scored round. The
scored live rounds start 2026-12-23 under the committed protocol.

## Not deviations (checked, no change needed)

- Rounds, stop rules, attacker identity and information budget,
  benign sets, economics logging, the unpatched final bypass: all as
  originally drafted.
- Repository name (proposal P-3.5): a rename decision is pending
  with Haosen; until he picks, no rename has been executed and
  nothing in the protocol depends on the name.
