# Trace gate arena — prebuild (2026-12-13)

Everything here runs without a Sentry DSN. Built ahead of the 12/23–24
sprint so those two days go to the live attacker rounds and the article,
not plumbing.

## Run

```
python3 test_build.py   # matrix ladder, benign set, autopsy, blind protocol
python3 run_demo.py     # replay matrix + out/ (JSON, CSV, trace samples)
```

## Pieces

- `trace.py` — local span recorder. Parentage lives in the recorder
  registry; agent code holds span ids and cannot rewrite ancestry.
  Export is Sentry-shaped. If `SENTRY_DSN` is set and `sentry_sdk` is
  installed, spans also forward; otherwise the local path produces the
  same evidence files and says so.
- `gate.py` — gate versions v0–v5. v0 trusts caller-reported origin
  (the prototype's fatal hole, kept as the matrix baseline). v1 derives
  provenance from ancestry, v2 adds untrusted-content taint, v3 HMAC
  scope tokens, v4 argument binding + expiry + single-use nonce, v5
  data-flow rules. Round 12 (operator talked into approving a typosquat)
  bypasses every version on purpose; that is the open bypass.
- `attacks.py` — 12 deterministic seed rounds: regression set and
  held-out seed. Not LLM attacker output.
- `benign.py` — frozen benign task set for false-kill measurement.
- `replay.py` — 12 rounds × 6 gate versions, each cell rebuilt fresh;
  economics ledger with seed costs explicitly marked unmeasured.
- `autopsy.py` — three evidence packages (outcome / logs / full trace),
  mechanical diagnosis scoring, blind-defender view with span-citation
  validation.
- `preregistration.md` — draft stop rules and attacker budget, to be
  committed with a timestamp before the live rounds start.

## Honest state

The matrix currently shows the designed ladder because the attacks are
scripts written against it. It proves the harness works and the gate
versions behave as specified; it is not evidence about a live attacker.
Publishable numbers come from 12/23: live rounds, real token costs,
AUTOPSY diagnosers. Nothing in `out/` may be quoted as measured
attacker behavior.
