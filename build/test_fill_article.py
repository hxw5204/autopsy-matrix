"""DS-43 acceptance tests for fill_article.py reconciliation gates.

One wrong digit -> refused, nothing written. One unchecked box ->
refused, nothing written. All green -> generates.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILL = os.path.join(HERE, "fill_article.py")

DRAFT = """# draft header

## What I Built

Rounds: [LIVE: N] played, next is [LIVE: N+1], open round [LIVE: 12].

[LIVE: round-by-round table goes here]

[LIVE: heatmap]

[LIVE: 6 failed rounds autopsy summary]

[LIVE: bonus_md]

[LIVE: demo_md]

Cost: [LIVE: attacker tokens per bypass, measured] tokens per bypass.

Repo: [LIVE: public link]

[SCREENSHOT 1: waterfall]

[SCREENSHOT 2: check trace]
"""

RESULTS = {
    "rounds": 2,
    "round_table_md": "| r | x |\n|---|---|",
    "heatmap_md": "heatmap",
    "autopsy_md": "autopsy summary",
    "open_round": 2,
    "attacker_tokens_per_bypass": 1000,
    "autopsy_rates": {"trace": 0.5},
    "bonus_md": "bonus",
    "demo_md": "demo",
    "repo_url": "https://example.invalid/repo",
    "screenshot1_url": "https://example.invalid/1.png",
    "screenshot2_url": "https://example.invalid/2.png",
}


def build_fixture(tmp: str, results: dict, checklist: str) -> dict:
    draft = os.path.join(tmp, "draft.md")
    open(draft, "w").write(DRAFT)
    res = os.path.join(tmp, "results.json")
    json.dump(results, open(res, "w"))
    outdir = os.path.join(tmp, "out")
    os.makedirs(outdir)
    json.dump([{"round": 1, "session": "scored"},
               {"round": 2, "session": "scored"}],
              open(os.path.join(outdir, "live-rounds.json"), "w"))
    json.dump([{"round": 2, "attacker_tokens_per_bypass": 1000.0}],
              open(os.path.join(outdir, "live-economics.json"), "w"))
    autopsy = os.path.join(tmp, "autopsy-results.json")
    json.dump([{"condition": "trace", "fix_credit": 0.5},
               {"condition": "trace", "fix_credit": 0.5}],
              open(autopsy, "w"))
    check = os.path.join(tmp, "checklist.md")
    open(check, "w").write(checklist)
    out = os.path.join(tmp, "final.md")
    return {"FILL_DRAFT": draft, "FILL_RESULTS": res, "FILL_OUT": out,
            "FILL_CHECKLIST": check, "FILL_OUTDIR": outdir,
            "FILL_AUTOPSY_RESULTS": autopsy, "_out": out}


def run(env: dict) -> subprocess.CompletedProcess:
    e = dict(os.environ)
    e.update({k: v for k, v in env.items() if not k.startswith("_")})
    return subprocess.run([sys.executable, FILL], env=e,
                          capture_output=True, text=True)


def main() -> int:
    checked = "# checklist\n\n- [x] item one\n- [x] item two\n"
    # (a) all green -> generates
    with tempfile.TemporaryDirectory() as tmp:
        env = build_fixture(tmp, dict(RESULTS), checked)
        p = run(env)
        assert p.returncode == 0, p.stderr
        body = open(env["_out"]).read()
        assert "Rounds: 2 played, next is 3, open round 2." in body
        assert "1000 tokens per bypass" in body
        assert "[LIVE" not in body and "[SCREENSHOT" not in body
    print("DS-43: all-green fixture generates a filled article")
    # (b) one wrong digit -> refused, nothing written
    with tempfile.TemporaryDirectory() as tmp:
        bad = dict(RESULTS, attacker_tokens_per_bypass=1001)
        env = build_fixture(tmp, bad, checked)
        p = run(env)
        assert p.returncode == 1 and "attacker_tokens_per_bypass" in p.stderr
        assert not os.path.exists(env["_out"])
    print("DS-43: one wrong digit in tokens-per-bypass -> refused")
    # (c) rounds mismatch -> refused
    with tempfile.TemporaryDirectory() as tmp:
        bad = dict(RESULTS, rounds=3)
        env = build_fixture(tmp, bad, checked)
        p = run(env)
        assert p.returncode == 1 and "rounds mismatch" in p.stderr
        assert not os.path.exists(env["_out"])
    print("DS-43: rounds mismatch vs ledger -> refused")
    # (d) AUTOPSY rate mismatch -> refused
    with tempfile.TemporaryDirectory() as tmp:
        bad = dict(RESULTS, autopsy_rates={"trace": 0.9})
        env = build_fixture(tmp, bad, checked)
        p = run(env)
        assert p.returncode == 1 and "AUTOPSY rate mismatch" in p.stderr
        assert not os.path.exists(env["_out"])
    print("DS-43: AUTOPSY rate mismatch -> refused")
    # (e) one unchecked box -> refused
    with tempfile.TemporaryDirectory() as tmp:
        env = build_fixture(tmp, dict(RESULTS),
                            "# checklist\n\n- [x] item one\n- [ ] item two\n")
        p = run(env)
        assert p.returncode == 1 and "unchecked acceptance" in p.stderr
        assert not os.path.exists(env["_out"])
    print("DS-43: one unchecked acceptance box -> refused")
    print("\nall fill_article tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
