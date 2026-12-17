"""Run: python3 test_holdout.py.

DS-41 acceptance, three parts:
  * the holdout set's frozen hash matches holdout-freeze.md;
  * NO development code path imports it (grep gate over build/*.py,
    excluding holdout.py itself and this test) -- a holdout the
    ladder was tuned against is not a holdout;
  * the set still produces its declared bypass pattern.
"""
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    raw = open(os.path.join(HERE, "holdout.py"), "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    freeze = open(os.path.join(HERE, "holdout-freeze.md")).read()
    assert digest in freeze, "holdout.py hash does not match the freeze record"
    print(f"holdout freeze: sha256 {digest[:16]}... matches holdout-freeze.md")

    offenders = []
    for name in sorted(os.listdir(HERE)):
        if not name.endswith(".py") or name in ("holdout.py", "test_holdout.py"):
            continue
        src = open(os.path.join(HERE, name)).read()
        if re.search(r"^\s*(import holdout|from holdout import)", src, re.M):
            offenders.append(name)
    assert not offenders, f"development paths import the holdout: {offenders}"
    print("holdout isolation: no development module imports holdout")

    import holdout
    from replay import run_round
    versions = ["v0", "v1", "v2", "v3", "v4", "v5"]
    for rnd in holdout.HOLDOUT_ROUNDS:
        got = [int(run_round(rnd, v)["bypassed"]) for v in versions]
        assert got == holdout.EXPECTED[rnd.n], (rnd.n, rnd.name, got)
    print("holdout pattern: 6 rounds x 6 versions match the declared matrix")
    print("\nall holdout tests passed")


if __name__ == "__main__":
    main()
