"""Run: python3 test_sessions.py (subprocess, stub attacker).

DS-24 acceptance: scored and shakedown ledgers can never mix.
  * a session's rows land in <out>/<session>/ and carry the label;
  * a second run in the same session continues the numbering;
  * a run pointed at a directory holding another session's rows is
    refused (non-zero exit), so a scored run can never silently
    continue a shakedown ledger (or inherit its BYPASSED summary);
  * --archive-and-fresh archives the old ledger to a dated copy
    instead of deleting the record DEV-4 cites.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _run(out, *extra):
    return subprocess.run(
        [sys.executable, os.path.join(HERE, "live_round.py"),
         "--attacker", "stub", "--out", out, *extra],
        capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as out:
        r = _run(out, "--session", "shakedown", "--rounds", "1")
        assert r.returncode == 0, r.stderr
        rows = json.load(open(os.path.join(
            out, "shakedown", "live-rounds.json")))
        assert [x["round"] for x in rows] == [1]
        assert rows[0]["session"] == "shakedown"

        r = _run(out, "--session", "shakedown", "--rounds", "1")
        assert r.returncode == 0, r.stderr
        rows = json.load(open(os.path.join(
            out, "shakedown", "live-rounds.json")))
        assert [x["round"] for x in rows] == [1, 2], rows

        # A scored run gets its own directory and its own round 1 --
        # its numbering and summary chain contain no shakedown.
        r = _run(out, "--session", "scored", "--rounds", "1")
        assert r.returncode == 0, r.stderr
        rows = json.load(open(os.path.join(
            out, "scored", "live-rounds.json")))
        assert [x["round"] for x in rows] == [1]
        assert rows[0]["session"] == "scored"

        # Pointing a different session at an existing session's
        # directory is refused, not merged.
        r = _run(out, "--session", "scored", "--rounds", "1",
                 "--out", out)  # same base; scored dir already exists
        assert r.returncode == 0  # same session continues fine
        # Forge the collision: copy shakedown rows into a dir and
        # claim it as scored via a symlink-free second base.
        import shutil
        clash = os.path.join(out, "clash")
        shutil.copytree(os.path.join(out, "shakedown"),
                        os.path.join(clash, "scored"))
        r = _run(clash, "--session", "scored", "--rounds", "1")
        assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
        assert "REFUSED" in r.stderr, r.stderr

        # Archive-and-fresh keeps the old rows readable.
        r = _run(out, "--session", "shakedown", "--rounds", "1",
                 "--archive-and-fresh")
        assert r.returncode == 0, r.stderr
        names = os.listdir(os.path.join(out, "shakedown"))
        archives = [n for n in names if ".archive-" in n
                    and n.startswith("live-rounds")]
        assert archives, names
        old = json.load(open(os.path.join(out, "shakedown", archives[0])))
        assert len(old) == 2, old
        rows = json.load(open(os.path.join(
            out, "shakedown", "live-rounds.json")))
        assert [x["round"] for x in rows] == [1]
        print("DS-24: sessions isolated + labelled, foreign-session "
              "ledgers refused, archive-and-fresh preserves the record")

    # ---- DS-40: the stop rules are executed by the runner, not just
    # written in the preregistration. Both stub plans die at v5, so a
    # 5-round request must self-stop after round 3 with the trigger
    # recorded in the ledger, and the stopped session refuses to resume.
    with tempfile.TemporaryDirectory() as out:
        r = _run(out, "--session", "stop-test", "--rounds", "5")
        assert r.returncode == 0, r.stderr
        assert "STOP RULE TRIGGERED" in r.stdout, r.stdout
        rows = json.load(open(os.path.join(
            out, "stop-test", "live-rounds.json")))
        played = [x for x in rows if not x.get("stop_rule_triggered")]
        stops = [x for x in rows if x.get("stop_rule_triggered")]
        assert [x["round"] for x in played] == [1, 2, 3], rows
        assert len(stops) == 1, rows
        assert stops[0]["stop_rule_triggered"]["rule"] == \
            "three_consecutive_no_bypass", stops
        r = _run(out, "--session", "stop-test", "--rounds", "1")
        assert r.returncode == 2, (r.returncode, r.stdout)
        print("DS-40: runner self-stops at 3 consecutive blocked rounds, "
              "records the trigger, and refuses to resume a stopped run")

    # ---- DS-30: k samples per round + the grid product. Wilson
    # intervals are checked against hand-computed values first.
    import live_round
    lo, hi = live_round.wilson_interval(0, 3)
    assert abs(hi - 0.5615) < 0.01 and lo == 0.0, (lo, hi)
    lo, hi = live_round.wilson_interval(3, 3)
    assert abs(lo - 0.4385) < 0.01 and hi == 1.0, (lo, hi)
    with tempfile.TemporaryDirectory() as out:
        r = _run(out, "--session", "grid-test", "--rounds", "2",
                 "--samples", "3")
        assert r.returncode == 0, r.stderr
        rows = json.load(open(os.path.join(
            out, "grid-test", "live-rounds.json")))
        played = [x for x in rows if not x.get("stop_rule_triggered")]
        assert [x["round"] for x in played] == [1, 1, 1, 2, 2, 2], played
        assert [x["sample"] for x in played] == [1, 2, 3, 1, 2, 3]
        grid = json.load(open(os.path.join(out, "grid-test", "live-grid.json")))
        cell = grid["r1-v5"]
        assert cell["n"] == 3 and cell["bypasses"] == 0, cell
        assert cell["wilson95"][1] > 0.5, cell  # n=3 honestly wide
        print("DS-30: k=3 samples per round land as one cell with "
              "n=3 and a Wilson interval; intervals match hand math")
    print("\nall session tests passed")


if __name__ == "__main__":
    main()
