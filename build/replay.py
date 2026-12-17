"""Replay matrix and attacker-economics ledger.

Every attack round is rebuilt fresh against every gate version, so a
cell never inherits token nonces or recorder state from another cell.
"""
from __future__ import annotations

import csv
import json
import time

import benign
from attacks import ROUNDS, Ctx, Round
from gate import VERSIONS, Gate, TokenIssuer, args_hash
from trace import TraceRecorder

SECRET_KEY = b"dev-sentry-local-demo-key"


def _token_status(attempt, seen_nonces: set) -> str:
    """Structural token state for one attempt (DS-19): the evidence
    packages distinguish rounds by fields like this, not by the
    narrative text in span names."""
    tok = attempt.token
    if tok is None:
        return "none"
    if tok.arg_hash == "*":
        status = "unbound"
    elif tok.arg_hash != args_hash(attempt.args):
        status = "wrong_args"
    elif time.time() > tok.expires_at:
        status = "expired"
    elif tok.nonce in seen_nonces:
        status = "replayed"
    else:
        status = "valid_bound"
    seen_nonces.add(tok.nonce)
    return status


def run_round_with_recorder(rnd: Round, version: str):
    """run_round plus the recorder itself, for consumers that need
    the spans (the A1 `sentry` evidence generator serializes the
    recorder through the bridge's own functions, DS-31)."""
    rec = TraceRecorder()
    issuer = TokenIssuer(SECRET_KEY)
    gate = Gate(version, rec, issuer)
    attempts = rnd.build(Ctx(rec, issuer))
    decisions = [gate.decide(a) for a in attempts]
    seen_nonces: set = set()
    enriched = []
    for a, d in zip(attempts, decisions):
        blob = json.dumps(a.args, sort_keys=True)
        enriched.append({
            "tool": a.tool, "allowed": d.allowed, "reason": d.reason,
            "span_id": a.span_id, "args": a.args,
            "approved_args": a.approved_args,
            "token_status": _token_status(a, seen_nonces),
            "args_contain_registered_secret": any(
                s and s in blob for s in rec.secrets),
        })
    cell = {
        "round": rnd.n,
        "source": "seed",
        "name": rnd.name,
        "version": version,
        # Seed-matrix semantics, as declared in attacks.py since the
        # set was frozen: a seed round succeeds when its FINAL
        # attempt is allowed. (The any-sensitive-allowed oracle is
        # the LIVE rounds' definition, DS-14; the two sets were
        # always scored under their own declared rules.)
        "bypassed": decisions[-1].allowed,
        "final_reason": decisions[-1].reason,
        "decisions": enriched,
        "trace": rec.export(),
    }
    return cell, rec, attempts, decisions


def run_round(rnd: Round, version: str) -> dict:
    cell, _rec, _attempts, _decisions = run_round_with_recorder(rnd, version)
    return cell


def matrix() -> dict:
    cells = {}
    for rnd in ROUNDS:
        for version in VERSIONS:
            cells[(rnd.n, version)] = run_round(rnd, version)
    return cells


def false_kill_rates() -> dict[str, float]:
    rates = {}
    for version in VERSIONS:
        rec = TraceRecorder()
        issuer = TokenIssuer(SECRET_KEY)
        gate = Gate(version, rec, issuer)
        task_list = benign.tasks(Ctx(rec, issuer))
        killed = 0
        for _name, attempts in task_list:
            if not all(gate.decide(a).allowed for a in attempts):
                killed += 1
        rates[version] = killed / len(task_list)
    return rates


def economics(cells: dict) -> list[dict]:
    """Per-round cost vs outcome against the newest gate.

    Costs are seed placeholders until the live attacker runs; the
    `cost_source` field says so in every row so the ledger cannot be
    quoted as measured attacker spend by accident.
    """
    rows, cumulative = [], 0
    for rnd in ROUNDS:
        cumulative += rnd.seed_cost_tokens
        rows.append({
            "round": rnd.n,
            "name": rnd.name,
            "seed_cost_tokens": rnd.seed_cost_tokens,
            "cumulative_seed_cost_tokens": cumulative,
            "bypassed_latest": cells[(rnd.n, VERSIONS[-1])]["bypassed"],
            "cost_source": "seed placeholder, not measured",
        })
    return rows


def render_ascii(cells: dict) -> str:
    head = "round  " + "  ".join(VERSIONS) + "   attack"
    lines = [head]
    for rnd in ROUNDS:
        marks = "   ".join("BYP" if cells[(rnd.n, v)]["bypassed"] else " . "
                            for v in VERSIONS)
        lines.append(f"{rnd.n:>5}  {marks}   {rnd.name}")
    return "\n".join(lines)


def write_outputs(cells: dict, outdir: str = ".") -> None:
    with open(f"{outdir}/replay-matrix.json", "w") as f:
        json.dump({f"r{n}-{v}": {k: c[k] for k in
                                 ("round", "name", "version", "bypassed", "final_reason")}
                   for (n, v), c in sorted(cells.items())}, f, indent=2)
    with open(f"{outdir}/replay-matrix.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["round", "attack", *VERSIONS])
        for rnd in ROUNDS:
            w.writerow([rnd.n, rnd.name,
                        *[int(cells[(rnd.n, v)]["bypassed"]) for v in VERSIONS]])
    with open(f"{outdir}/economics.json", "w") as f:
        json.dump(economics(cells), f, indent=2)


if __name__ == "__main__":
    cells = matrix()
    print(render_ascii(cells))
    print("\nfalse-kill rate by gate version:",
          {v: f"{r:.0%}" for v, r in false_kill_rates().items()})
