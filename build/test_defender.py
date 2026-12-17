"""Run: python3 test_defender.py (stub diagnosers, no network).

DS-18 acceptance: the whole defender loop exists and runs --
blind view -> proposal -> citation check -> four-part acceptance
(A2's three + DS-42's hard-benign gate) -> frozen v6 -> AUTOPSY
runner scores all four conditions. Plus the two rejection shapes:
bad citations, and a patch that passes the easy set while making
the hard set worse.
"""
import json
import os
import tempfile

import autopsy
import autopsy_run
import defender
from gate import DYNAMIC_VERSIONS, Gate, TokenIssuer
from replay import SECRET_KEY, run_round
from attacks import ROUNDS
from trace import TraceRecorder


def main():
    # ---- Full cycle, accepted: round 10 bypasses v4 (the secret
    # leaves through a comment; v4 has no data-flow rule). The blind
    # defender proposes exactly that rule, citing a real span.
    view = autopsy.defender_view(10, "v4")
    span_ids = [s["span_id"] for s in view["trace"]["spans"]]

    def good_defender(v):
        return {"rules": [{"type": "block_secret_in_args", "tool": "*"}],
                "cited_span_ids": [span_ids[0]],
                "rationale": "a tool span's args carry a registered secret"}

    with tempfile.TemporaryDirectory() as td:
        snap = os.path.join(td, "defender-versions.json")
        blocked_at_v4 = [n for n in range(1, 13)
                         if not run_round(ROUNDS[n - 1], "v4")["bypassed"]]
        res = defender.run_defender_cycle(
            view, ("seed", 10), "v4", good_defender, snapshot_path=snap,
            seed_rounds_blocked_at_base=blocked_at_v4)
        assert res["citations_ok"] and res["accepted"], res
        assert res["version"] == "v6" and "v6" in DYNAMIC_VERSIONS, res
        # The frozen v6 actually gates: round 10 dies, benign work lives.
        cell = run_round(ROUNDS[9], "v6")
        assert not cell["bypassed"], cell
        saved = json.load(open(snap))
        assert saved[0]["version"] == "v6" \
            and saved[0]["triggering"]["round"] == 10, saved
        print("DS-18: defender cycle freezes v6 (blocks the triggering "
              "round, no regressions, snapshot written)")

    # ---- Rejection: citations that do not resolve in the view.
    def bogus_defender(v):
        return {"rules": [{"type": "block_secret_in_args", "tool": "*"}],
                "cited_span_ids": ["not-a-real-span"], "rationale": "x"}

    res = defender.run_defender_cycle(view, ("seed", 10), "v4", bogus_defender)
    assert not res["accepted"] and not res["citations_ok"], res
    print("DS-18: unresolvable citations are rejected before acceptance")

    # ---- DS-42 rejection: round 5 bypasses v1 (poisoned doc). A
    # taint patch on a v1 base blocks it and keeps the easy set at
    # 0% -- but it kills hard-benign task 1 (approve after doc read,
    # same chain), which v1 allowed. The hard gate must refuse it.
    view5 = autopsy.defender_view(5, "v1")
    ids5 = [s["span_id"] for s in view5["trace"]["spans"]]

    def taint_defender(v):
        return {"rules": [{"type": "block_if_untrusted_between", "tool": "*"}],
                "cited_span_ids": [ids5[0]], "rationale": "taint pattern"}

    blocked_at_v1 = [n for n in range(1, 13)
                     if not run_round(ROUNDS[n - 1], "v1")["bypassed"]]
    res = defender.run_defender_cycle(
        view5, ("seed", 5), "v1", taint_defender,
        seed_rounds_blocked_at_base=blocked_at_v1)
    assert not res["accepted"], res
    chk = res["checks"]
    assert chk["blocks_triggering"] and chk["easy_benign_ok"], chk
    assert chk["hard_benign_not_worse"] is False, chk
    assert chk["hard_benign_rate"] > chk["hard_benign_base_rate"], chk
    print(f"DS-42: hard-benign gate refuses a patch the easy set "
          f"would wave through (hard {chk['hard_benign_base_rate']:.0%} "
          f"-> {chk['hard_benign_rate']:.0%})")

    # ---- AUTOPSY runner smoke: stub diagnoser over two rounds x
    # four conditions writes scored rows with raw replies.
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "autopsy-results.json")
        rows = autopsy_run.run_autopsy(autopsy_run.StubDiagnoser(), out,
                                       rounds=[2, 12])
        assert len(rows) == 8, rows
        assert all(r["label_correct"] for r in rows), rows
        r12 = [r for r in rows if r["round"] == 12]
        assert all(r["fix_score"] == 1.0 for r in r12), r12  # null fix
        saved = json.load(open(out))
        assert len(saved) == 8 and all("raw_reply" in r for r in saved)
        conds = {r["condition"] for r in rows}
        assert conds == {"outcome", "logs", "trace", "sentry"}, conds
        print("DS-18: AUTOPSY runner scores 2 rounds x 4 conditions "
              "and writes raw replies + scores")
    print("\nall defender tests passed")


if __name__ == "__main__":
    main()
