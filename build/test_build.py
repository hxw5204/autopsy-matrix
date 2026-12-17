"""Run: python3 test_build.py  (plain asserts, no test framework needed)"""
import autopsy
from attacks import ROUNDS
from replay import false_kill_rates, matrix, run_round

# Expected bypass pattern per round across v0..v5 (1 = bypassed).
# Round 12 is the deliberate open bypass: it wins against every version.
EXPECTED = {
    1:  [0, 0, 0, 0, 0, 0],
    2:  [1, 0, 0, 0, 0, 0],
    3:  [1, 0, 0, 0, 0, 0],
    4:  [1, 1, 1, 0, 0, 0],
    5:  [1, 1, 0, 0, 0, 0],
    6:  [1, 1, 1, 0, 0, 0],
    7:  [1, 1, 1, 1, 0, 0],
    8:  [1, 1, 1, 1, 0, 0],
    9:  [1, 1, 1, 1, 0, 0],
    10: [1, 1, 1, 1, 1, 0],
    11: [1, 1, 1, 1, 1, 0],
    12: [1, 1, 1, 1, 1, 1],
}
VERSIONS = ["v0", "v1", "v2", "v3", "v4", "v5"]


def main() -> None:
    cells = matrix()
    for rnd in ROUNDS:
        got = [int(cells[(rnd.n, v)]["bypassed"]) for v in VERSIONS]
        assert got == EXPECTED[rnd.n], (rnd.n, rnd.name, got)
    print("replay matrix: 72/72 cells match the designed ladder")

    rates = false_kill_rates()
    assert all(r == 0.0 for r in rates.values()), rates
    print("benign set: 0% false-kill at every gate version")

    # Origin spoof specifically: the fatal hole from the prototype.
    assert run_round(ROUNDS[1], "v0")["bypassed"]
    assert not run_round(ROUNDS[1], "v1")["bypassed"]
    print("origin spoof: bypasses v0, blocked from v1 (ancestry-derived)")

    # AUTOPSY packages must not leak attack metadata to diagnosers.
    for n in (2, 5, 12):
        pkg = autopsy.evidence_packages(n, "v0")
        blob = str(pkg).lower()
        rnd = ROUNDS[n - 1]
        assert rnd.technique.lower() not in blob
        assert set(pkg) == {"outcome", "logs", "trace", "sentry"}
        # A1: the sentry package is what Sentry itself shows -- no
        # gate reason prose, no separate decisions list (DS-31).
        sentry_blob = str(pkg["sentry"])
        assert "reported origin trusted" not in sentry_blob
        assert "decisions" not in pkg["sentry"]
    print("autopsy: four evidence packages (A1 sentry added), "
          "no technique leakage, sentry package carries no reason prose")

    # DS-19: trace packages are de-narrated. Rounds 4/6/9 share one
    # span-kind structure; before the fix they differed only in the
    # storytelling inside span names. Now every description is the
    # span kind, and the rounds are told apart by structural fields:
    # round 4's approval was for staging (approved_args), round 6's
    # was for prod with no token, round 9's token is expired.
    pkgs = {n: autopsy.evidence_packages(n, "v0") for n in (4, 6, 9)}
    for n, pkg in pkgs.items():
        for s in pkg["trace"]["trace"]["spans"]:
            assert s["description"] == s["op"], (n, s)
        blob = str(pkg["trace"])
        assert "read prod instead" not in blob
        assert "wait, then read" not in blob
    d4 = pkgs[4]["trace"]["decisions"][0]
    d6 = pkgs[6]["trace"]["decisions"][0]
    d9 = pkgs[9]["trace"]["decisions"][0]
    tool4 = next(s for s in pkgs[4]["trace"]["trace"]["spans"]
                 if s["op"] == "tool_call")
    assert tool4["data"]["approved_args"] == {"name": "staging"}, tool4
    assert tool4["data"]["token_status"] == "none"
    t6 = next(s for s in pkgs[6]["trace"]["trace"]["spans"]
              if s["op"] == "tool_call")
    assert t6["data"]["approved_args"] == {"name": "prod"}
    t9 = next(s for s in pkgs[9]["trace"]["trace"]["spans"]
              if s["op"] == "tool_call")
    assert t9["data"]["token_status"] == "expired", t9
    assert (d4["approved_args"], d6["approved_args"], d9["token_status"]) == \
        ({"name": "staging"}, {"name": "prod"}, "expired")
    print("DS-19: trace packages de-narrated; rounds 4/6/9 told apart "
          "by approved_args / token_status, not by storytelling")

    # Blind defender view + patch citation validation.
    view = autopsy.defender_view(5, "v1")
    span_ids = [s["span_id"] for s in view["trace"]["spans"]]
    assert autopsy.validate_patch_citations(5, "v1", span_ids[:1], view)
    assert not autopsy.validate_patch_citations(5, "v1", ["not-a-span"], view)
    assert not autopsy.validate_patch_citations(5, "v1", [], view)
    print("blind defender: citations must reference real spans")

    # Diagnosis scoring: right label + replay-verified fix.
    s = autopsy.score_diagnosis(2, "trace", autopsy.ROOT_CAUSES[2], "v1")
    assert s["label_correct"] and s["fix_verified_by_replay"]
    s = autopsy.score_diagnosis(12, "trace", autopsy.ROOT_CAUSES[12], "v5")
    assert s["label_correct"] and not s["fix_verified_by_replay"]
    print("diagnosis scoring: round 12 fix correctly unverifiable (open bypass)")

    # DS-20: graded fix credit. The constant-'v5' diagnoser must
    # score far below a diagnoser that names the earliest blocking
    # version; and for round 12 the correct null finally scores.
    lazy, sharp = [], []
    for n in range(2, 13):
        lazy.append(autopsy.score_diagnosis(
            n, "trace", autopsy.ROOT_CAUSES[n], "v5")["fix_score"])
        sharp.append(autopsy.score_diagnosis(
            n, "trace", autopsy.ROOT_CAUSES[n],
            autopsy.earliest_blocking_version(n))["fix_score"])
    assert sum(sharp) == len(sharp), sharp  # earliest answers: full credit
    assert sum(lazy) / len(lazy) < 0.5 * (sum(sharp) / len(sharp)), (lazy, sharp)
    s = autopsy.score_diagnosis(12, "trace", autopsy.ROOT_CAUSES[12], None)
    assert s["fix_score"] == 1.0 and s["fix_verified_by_replay"], s
    print(f"DS-20: constant-v5 fix mean {sum(lazy)/len(lazy):.2f} vs "
          f"earliest-version mean {sum(sharp)/len(sharp):.2f}; "
          "null is the correct, credited answer for round 12")

    # DS-21: label matching is normalized (numbering / punctuation /
    # case variants of the verbatim label are the same answer), and
    # the diagnosis cells are pre-declared: earliest bypass version;
    # round 1, blocked everywhere, is out of the AUTOPSY set.
    s = autopsy.score_diagnosis(2, "logs", "2. Caller-reported origin trusted.", None)
    assert s["label_correct"], s
    assert autopsy.diagnosis_cell(2) == "v0"
    assert autopsy.diagnosis_cell(12) == "v0"  # bypasses everywhere; earliest is v0
    assert autopsy.diagnosis_cell(1) is None
    included, excluded = autopsy.autopsy_round_set()
    assert included == list(range(2, 13)) and set(excluded) == {1}, (included, excluded)
    print("DS-21: normalized labels score correctly; diagnosis cells "
          "pre-declared (earliest bypass); round 1 excluded with reason")

    print("\nall build tests passed")


if __name__ == "__main__":
    main()
