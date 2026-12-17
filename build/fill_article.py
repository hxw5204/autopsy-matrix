"""Fill article-draft.md [LIVE]/[SCREENSHOT] slots from live-results.json.

Usage: cp live-results.template.json live-results.json; fill it; then
  python3 fill_article.py            # writes ../article-final.md
Exits non-zero and writes nothing if any slot/value is missing, so a
half-filled draft can never be pasted into DEV by accident.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRAFT = os.path.join(HERE, "..", "article-draft.md")
RESULTS = os.path.join(HERE, "live-results.json")
OUT = os.path.join(HERE, "..", "article-final.md")

def main() -> int:
    if not os.path.exists(RESULTS):
        print(f"missing {RESULTS}: copy the template and fill it after live rounds", file=sys.stderr)
        return 1
    r = json.load(open(RESULTS))
    missing = [k for k, v in r.items() if not k.startswith("_") and v is None]
    if missing:
        print(f"unfilled live results: {missing}", file=sys.stderr)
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
