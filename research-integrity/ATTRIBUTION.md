# Attribution — what is ours, what is borrowed, what is disclosed

Compiled 2026-12-16. Status markers are part of the record: anything
not yet verified is marked, and the article inherits these markers —
an unverified statement does not get published as a verified one.

## Built for this project (in this repository)

- Trace gate, versions v0–v5 (seed ladder) — `build/gate.py`
- Span-ancestry trace recorder — `build/trace.py`
- Sentry forwarding bridge with gen_ai convention translation —
  `build/sentry_bridge.py`
- Seed attack rounds, replay matrix harness — `build/attacks.py`,
  `build/replay.py`
- Live-round runner with automatic economics ledger —
  `build/live_round.py`
- AUTOPSY harness: evidence packages + mechanical scorer —
  `build/autopsy.py`; diagnoser freeze — `build/autopsy-diagnosers.md`
- Benign sets (easy + hard) — `build/benign.py`, `build/benign_hard.py`
- Chart scripts — `build/make_charts.py`

## Borrowed / external

- `sentry-sdk` (Python) — the only runtime dependency
  (`build/requirements.txt`).
- Models via OpenRouter: attacker `deepseek/deepseek-v3.2`;
  diagnoser `openai/gpt-4o-mini-2024-07-18` (pinned snapshot).
  Identities frozen in `build/autopsy-diagnosers.md`.
- Ideas credited, not borrowed as code: see `PRIOR_ART.md`. The
  provenance-over-self-report bet is shared with AgentTaint, CaMeL,
  and FIDES and is credited as such in the article.

## AgentTaint code reuse — audit status

- A grep of the full build and prototype trees on 2026-12-16 finds
  **zero** references to `agenttaint`; the package is not in
  `requirements.txt` and was never integrated (see the spike record
  in `adjudication-2026-12-16.md`).
- **Formal source-origin audit: NOT YET PERFORMED.** Until it is,
  the article carries a placeholder where a zero-reuse statement
  would go, and no zero-reuse claim is published. (Adjudication D3.)

## AI assistance disclosure

The attacker and the blind defender in the experiment are AI agents
run under the author's frozen protocol; the author designed the
protocol, froze the stop rules before round 1, and audited the
ledger. AI assistance was also used in building the harness and
drafting the article. This disclosure appears in the article itself.

## Names and marks

- "Red Queen" is used descriptively; rotalabs-redqueen used the name
  earlier for evolutionary red-teaming and is credited.
- Repository: **github.com/hxw5204/autopsy-matrix**. Created
  2026-12-16 as `redqueen-autopsy`; renamed to `autopsy-matrix` on
  2026-12-16 (Haosen's pick, closing proposal P-3.5: the pre-decided
  name `trace-gate-arena` collided with an unrelated entrant's
  "TraceGate", posted 2026-12-16). GitHub redirects the old URL.
  The rename pass over the code was completed 2026-12-17 (DS-33
  follow-up): `build/sentry_bridge.py` now stamps `autopsy-matrix`
  as the `gen_ai.agent.name` and transaction prefix, and no code
  file carries the old name (historical documents keep it, as the
  record of what the name was).
