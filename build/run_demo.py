"""One command: replay matrix, false-kill rates (easy + hard), trace exports.

Local only by default. `--live` additionally sends the round-2 trace to
Sentry through sentry_bridge (nested parentage preserved) and fails loudly
if SENTRY_DSN / sentry_sdk is missing — the live path never silently
degrades to local and lets the article claim delivery that did not happen.
"""
import json
import os
import sys

from replay import SECRET_KEY, false_kill_rates, matrix, render_ascii, run_round, write_outputs
from attacks import Ctx, ROUNDS
from gate import Gate, TokenIssuer
from trace import TraceRecorder
import benign_hard


def main() -> int:
    live = "--live" in sys.argv
    cells = matrix()
    print(render_ascii(cells))
    print("\nfalse-kill, easy benign set:",
          {v: f"{r:.0%}" for v, r in false_kill_rates().items()})
    hard = benign_hard.measure()
    print("false-kill, hard benign set:",
          {v: f"{r['rate']:.0%} ({len(r['killed'])}/{r['total']})"
           for v, r in hard.items()})
    outdir = os.path.join(os.path.dirname(__file__), "out")
    os.makedirs(outdir, exist_ok=True)
    write_outputs(cells, outdir)
    with open(os.path.join(outdir, "benign-hard.json"), "w") as f:
        json.dump(hard, f, indent=2)
    for version in ("v0", "v5"):
        cell = run_round(ROUNDS[1], version)
        path = os.path.join(outdir, f"trace-round2-{version}.json")
        with open(path, "w") as f:
            json.dump(cell["trace"], f, indent=2)
    print(f"\nwrote matrix/economics/traces/benign-hard to {outdir}")
    if not live:
        print("sentry forwarding: off (local trace path; pass --live with SENTRY_DSN set)")
        return 0
    rec = TraceRecorder()
    issuer = TokenIssuer(SECRET_KEY)
    gate = Gate("v5", rec, issuer)
    attempts = ROUNDS[1].build(Ctx(rec, issuer))
    decisions = [gate.decide(a) for a in attempts]
    import sentry_bridge
    try:
        tid = sentry_bridge.forward(
            rec, gate_version="v5",
            decisions={a.span_id: ("allowed" if d.allowed else "blocked")
                       for a, d in zip(attempts, decisions)})
    except RuntimeError as e:
        print(f"LIVE FAILED: {e}", file=sys.stderr)
        return 1
    print(f"sent live trace {tid} to Sentry; verify nesting in Explore > Traces "
          f"(transaction autopsy-matrix-{tid[:8]}) before quoting it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
