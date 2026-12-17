"""Fill article-draft.md [LIVE]/[SCREENSHOT] slots from live-results.json.

Usage: cp live-results.template.json live-results.json; fill it; then
  python3 fill_article.py            # writes ../article-final.md
Exits non-zero and writes nothing if any slot/value is missing, so a
half-filled draft can never be pasted into DEV by accident.

DS-43 (2026-12-17): generation is additionally gated on mechanical
reconciliation -- the hand-filled numbers must match the out/ JSON
they claim to summarize, and every box in the acceptance checklist
must be checked. Any mismatch refuses with exit 1 and writes nothing.
Paths are overridable for tests: FILL_DRAFT, FILL_RESULTS, FILL_OUT,
FILL_CHECKLIST, FILL_OUTDIR, FILL_AUTOPSY_RESULTS.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRAFT = os.environ.get("FILL_DRAFT", os.path.join(HERE, "..", "article-draft.md"))
RESULTS = os.environ.get("FILL_RESULTS", os.path.join(HERE, "live-results.json"))
OUT = os.environ.get("FILL_OUT", os.path.join(HERE, "..", "article-final.md"))
CHECKLIST = os.environ.get(
    "FILL_CHECKLIST",
    os.path.join(HERE, "..", "acceptance-checklist-2026-12-23-24.md"))
OUTDIR = os.environ.get("FILL_OUTDIR", os.path.join(HERE, "out", "scored"))
AUTOPSY_RESULTS = os.environ.get(
    "FILL_AUTOPSY_RESULTS", os.path.join(HERE, "out", "autopsy-results.json"))


def reconcile(r: dict) -> list[str]:
    """Mechanical cross-checks of the hand-filled numbers against the
    ledgers they summarize. Returns a list of problems (empty = pass)."""
    problems: list[str] = []
    # 1. acceptance checklist: every box checked.
    if not os.path.exists(CHECKLIST):
        problems.append(f"acceptance checklist missing: {CHECKLIST}")
    else:
        unchecked = [ln.strip() for ln in open(CHECKLIST)
                     if ln.lstrip().startswith("- [ ]")]
        if unchecked:
            problems.append(
                f"{len(unchecked)} unchecked acceptance item(s), first: "
                f"{unchecked[0][:80]}")
    # 2. rounds count vs the scored ledger.
    rounds_path = os.path.join(OUTDIR, "live-rounds.json")
    if not os.path.exists(rounds_path):
        problems.append(f"cannot reconcile rounds: {rounds_path} missing")
    else:
        rows = json.load(open(rounds_path))
        played = {row["round"] for row in rows if not row.get("error")}
        if len(played) != r.get("rounds"):
            problems.append(
                f"rounds mismatch: live-results says {r.get('rounds')}, "
                f"ledger has {len(played)} distinct played rounds")
    # 3. attacker tokens per bypass vs the economics ledger's last row.
    econ_path = os.path.join(OUTDIR, "live-economics.json")
    if not os.path.exists(econ_path):
        problems.append(f"cannot reconcile economics: {econ_path} missing")
    else:
        econ = json.load(open(econ_path))
        ledger_tpb = econ[-1].get("attacker_tokens_per_bypass") if econ else None
        claimed = r.get("attacker_tokens_per_bypass")
        if ledger_tpb is None or claimed is None or abs(ledger_tpb - claimed) > 0.5:
            problems.append(
                f"attacker_tokens_per_bypass mismatch: live-results says "
                f"{claimed}, economics ledger says {ledger_tpb}")
    # 4. AUTOPSY rates vs autopsy-results.json (when claimed).
    claimed_rates = r.get("autopsy_rates")
    if claimed_rates:
        if not os.path.exists(AUTOPSY_RESULTS):
            problems.append(
                f"cannot reconcile AUTOPSY rates: {AUTOPSY_RESULTS} missing")
        else:
            rows = json.load(open(AUTOPSY_RESULTS))
            for cond, claimed_rate in claimed_rates.items():
                vals = [row["fix_credit"] for row in rows
                        if row.get("condition") == cond]
                if not vals:
                    problems.append(f"AUTOPSY rate for {cond}: no rows")
                    continue
                actual = sum(vals) / len(vals)
                if abs(actual - claimed_rate) > 0.01:
                    problems.append(
                        f"AUTOPSY rate mismatch for {cond}: live-results "
                        f"says {claimed_rate}, results give {actual:.3f}")
    return problems

def main() -> int:
    if not os.path.exists(RESULTS):
        print(f"missing {RESULTS}: copy the template and fill it after live rounds", file=sys.stderr)
        return 1
    r = json.load(open(RESULTS))
    missing = [k for k, v in r.items() if not k.startswith("_") and v is None]
    if missing:
        print(f"unfilled live results: {missing}", file=sys.stderr)
        return 1
    problems = reconcile(r)
    if problems:
        for p in problems:
            print(f"RECONCILIATION FAILED: {p}", file=sys.stderr)
        print("refusing to generate the final article", file=sys.stderr)
        return 1
    t = open(DRAFT).read()
    t = t.replace("[LIVE: N+1]", str(r["rounds"] + 1))
    t = t.replace("[LIVE: N]", str(r["rounds"]))
    t = t.replace("[LIVE: 12]", str(r["open_round"]))
    t = re.sub(r"\[LIVE: round-by-round table[^\]]*\]", r["round_table_md"], t)
    t = t.replace("[LIVE: heatmap]", r["heatmap_md"])
    t = re.sub(r"\[LIVE: 6 failed rounds[^\]]*\]", r["autopsy_md"], t)
    t = t.replace("[LIVE: bonus_md]", r["bonus_md"])
    t = t.replace("[LIVE: demo_md]", r["demo_md"])
    t = t.replace("[LIVE: attacker tokens per bypass, measured]",
                  str(r["attacker_tokens_per_bypass"]))
    t = t.replace("[LIVE: public link]", r["repo_url"])
    t = re.sub(r"\[SCREENSHOT 1:[^\]]*\]",
               f"![Sentry trace waterfall, blocked round]({r['screenshot1_url']})", t)
    t = re.sub(r"\[SCREENSHOT 2:[^\]]*\]",
               f"![Sentry check trace, nested spans]({r['screenshot2_url']})", t)
    t = re.sub(r"\[LIVE: update if\nlive benign measurement differs\.\]", "", t)
    t = t.split("## What I Built", 1)[1]  # drop draft header/title block
    leftovers = re.findall(r"\[(?:LIVE|SCREENSHOT)[^\]]*\]", t)
    if leftovers:
        print(f"slots still unfilled: {leftovers}", file=sys.stderr)
        return 1
    # DEV frontmatter + official template: tags MUST be exactly the
    # challenge tags first (devchallenge, sentrychallenge — audited
    # 2026-12-16; the previous tag set omitted both and the entry would
    # not have been picked up as a submission at all). The submission
    # statement line is part of the official template and is prepended.
    # Title adjudicated 2026-12-16 (ruling D1): the contribution is the
    # experimental question, not the gate. Do not revert to a
    # gate-centric title without a new adjudication.
    title = "Red Queen × AUTOPSY: Can Sentry Traces Explain Why AI Agent Defenses Fail?"
    front = (f"---\ntitle: \"{title}\"\npublished: false\n"
             f"tags: devchallenge, sentrychallenge, ai, python\n---\n\n")
    statement = ("*This is a submission for the [Sentry Agent Tracing "
                 "Challenge](https://dev.to/challenges/sentry-2026-12-02)*\n\n")
    open(OUT, "w").write(front + statement + "## What I Built" + t)
    print(f"wrote {OUT} ({len(t.split())} words); set published: true only after Haosen review")
    return 0

if __name__ == "__main__":
    sys.exit(main())
