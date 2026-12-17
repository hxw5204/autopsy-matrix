"""Run: python3 test_charts.py.

DS-26 acceptance: chart titles tell the truth about their data.
  * the evolution chart's source label is composed from the rows'
    cost_source values -- stub rows can never again be titled
    'measured live rounds';
  * the AUTOPSY chart covers all four conditions (the conditions
    constant comes from autopsy.py, not a stale local copy).
"""
import json
import os
import tempfile

import make_charts


def _econ_row(source, total=100):
    return {"round": 1, "attacker_tokens_total": total,
            "attacker_tokens_per_bypass": None, "bypassed": False,
            "cost_source": source}


def main():
    assert "measured live rounds" in make_charts._live_source_label(
        [_econ_row("measured via OpenRouter usage")])
    stub_label = make_charts._live_source_label(
        [_econ_row("stub, not measured")])
    assert "STUB" in stub_label and "measured live" not in stub_label
    mixed = make_charts._live_source_label(
        [_econ_row("measured via OpenRouter usage"),
         _econ_row("stub, not measured")])
    assert "mixed" in mixed, mixed
    print("DS-26: evolution source label follows the rows' cost_source "
          "(measured / STUB / mixed), never the filename")

    assert make_charts.CONDITIONS == ["outcome", "logs", "trace", "sentry"]
    with tempfile.TemporaryDirectory() as out:
        rows = []
        for cond in make_charts.CONDITIONS:
            rows.append({"round": 2, "condition": cond,
                         "label_correct": True,
                         "fix_verified_by_replay": cond in ("trace", "sentry")})
        with open(os.path.join(out, "autopsy-results.json"), "w") as f:
            json.dump(rows, f)
        path = make_charts.chart_autopsy(out)
        assert path and os.path.exists(path), path
        print("DS-26: four-condition AUTOPSY chart generates "
              "(sentry arm present)")
    print("\nall chart tests passed")


if __name__ == "__main__":
    main()
