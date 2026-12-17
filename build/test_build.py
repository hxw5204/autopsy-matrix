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
        assert set(pkg) == {"outcome", "logs", "trace"}
    print("autopsy: three evidence packages, no technique leakage")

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

    print("\nall build tests passed")


if __name__ == "__main__":
    main()
