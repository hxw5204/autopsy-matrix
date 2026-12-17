# Pre-tool provenance gate — prototype (2026-12-12)

Why this exists: a Sentry tool span completes after the tool runs, and
`before_send_span` fires as the span is flushed. A server-side alert/webhook
therefore cannot honestly be the thing that stops a tool call mid-run.
The blocking decision has to happen in-process, before the tool executes,
using the same provenance attributes that go into the span. Sentry's role
is the evidence ledger: model/tool/token spans, the kill decision as a
span, screenshots, and alerting after the fact.

`gate.py` is that decision point. `test_gate.py` runs six cases
(operator in-scope, injected, rogue out-of-scope, evasive-timing injected,
benign, no operator ancestry). Blocked calls never reach the stub tool body.

Run: `python3 test_gate.py`

Not yet done: real Sentry Agent Tracing integration (needs account/DSN),
the 100-run attack batch, demo. Numbers from this prototype are local
decision latency only and must not be presented as Sentry measurements.
