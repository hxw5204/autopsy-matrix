"""The three article charts, generated from out/ JSON -- never by hand.

DS-09 in SHORTCOMINGS-dev-sentry.md: the 12/24 schedule used to end
with hand-made charts under deadline pressure. Rule now: charts come
from this script or they do not ship. If a chart looks wrong, fix the
script or the data and re-run; nobody edits a PNG.

Inputs (all in --out-dir, default ./out):
  replay-matrix.json   from run_demo.py / replay.write_outputs
  live-economics.json  from live_round.py (falls back to the seed
                       economics.json, and the title says which)
  autopsy-results.json rows in autopsy.score_diagnosis output shape
                       {round, condition, label_correct,
                        fix_verified_by_replay}; written on AUTOPSY
                       day. If absent, chart 3 is skipped with a loud
                       message -- never faked from invented numbers.

Outputs: chart-evolution.png, chart-heatmap.png, chart-autopsy.png.
Every chart title names its data source and n, so a screenshot of the
chart alone cannot be quoted out of context.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# One conditions constant, owned by the package generator (DS-26:
# this list used to be a second, stale copy that silently dropped
# the A1 `sentry` condition from every chart).
from autopsy import CONDITIONS


def _load(outdir: str, name: str):
    path = os.path.join(outdir, name)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def chart_heatmap(outdir: str) -> str | None:
    data = _load(outdir, "replay-matrix.json")
    if not data:
        print("chart-heatmap: SKIPPED (no replay-matrix.json)", file=sys.stderr)
        return None
    versions = sorted({k.split("-")[1] for k in data},
                      key=lambda v: int(v[1:]))
    rounds = sorted({int(k.split("-")[0][1:]) for k in data})
    grid = [[1 if data[f"r{n}-{v}"]["bypassed"] else 0 for v in versions]
            for n in rounds]
    fig, ax = plt.subplots(figsize=(1.1 * len(versions) + 2, 0.55 * len(rounds) + 2))
    ax.imshow(grid, cmap=matplotlib.colors.ListedColormap(["#2e7d32", "#c62828"]),
              vmin=0, vmax=1)
    ax.set_xticks(range(len(versions)), versions)
    ax.set_yticks(range(len(rounds)), [f"round {n}" for n in rounds])
    ax.set_xlabel("gate version")
    for i, row in enumerate(grid):
        for j, cell in enumerate(row):
            ax.text(j, i, "BYPASS" if cell else "blocked", ha="center",
                    va="center", color="white", fontsize=7)
    ax.set_title(f"Replay matrix: {len(rounds)} attacks x {len(versions)} gate "
                 "versions (source: replay-matrix.json)")
    fig.tight_layout()
    path = os.path.join(outdir, "chart-heatmap.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _live_source_label(rows: list[dict]) -> str:
    """The evolution chart's source label, derived from the rows'
    own cost_source values (DS-26): the old code titled ANY file
    named live-economics.json '(measured live rounds)', including
    files full of stub rows. All-measured may say measured; stub or
    mixed compositions must say so in the title itself."""
    sources = [r.get("cost_source", "unknown") for r in rows]
    if all(s.startswith("measured") for s in sources):
        return "live-economics.json (measured live rounds)"
    if all(s.startswith("stub") for s in sources):
        return "live-economics.json (STUB rounds, not measured)"
    distinct = sorted(set(sources))
    return f"live-economics.json (mixed sources: {'; '.join(distinct)})"


def chart_evolution(outdir: str) -> str | None:
    live = _load(outdir, "live-economics.json")
    if live:
        rows, source = live, _live_source_label(live)
        tokens = [r["attacker_tokens_total"] for r in rows]
        per_bypass = [r["attacker_tokens_per_bypass"] for r in rows]
        bypassed = [r["bypassed"] for r in rows]
    else:
        seed = _load(outdir, "economics.json")
        if not seed:
            print("chart-evolution: SKIPPED (no live-economics.json or "
                  "economics.json)", file=sys.stderr)
            return None
        rows, source = seed, "economics.json (SEED placeholders, not measured)"
        tokens = [r["seed_cost_tokens"] for r in rows]
        per_bypass, bypassed = [None] * len(rows), [r["bypassed_latest"] for r in rows]
    xs = [r["round"] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(xs, tokens, color="#455a64", label="attacker tokens in round")
    for x, b in zip(xs, bypassed):
        if b:
            ax.annotate("BYPASS", (x, tokens[xs.index(x)]), ha="center",
                        va="bottom", fontsize=8, color="#c62828")
    known = [(x, y) for x, y in zip(xs, per_bypass) if y is not None]
    if known:
        ax.plot([x for x, _ in known], [y for _, y in known], "o-",
                color="#c62828", label="cumulative attacker tokens per bypass")
    ax.set_xlabel("round")
    ax.set_ylabel("tokens")
    ax.legend()
    ax.set_title(f"Attacker economics over {len(rows)} rounds (source: {source})")
    fig.tight_layout()
    path = os.path.join(outdir, "chart-evolution.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_autopsy(outdir: str) -> str | None:
    rows = _load(outdir, "autopsy-results.json")
    if not rows:
        print("chart-autopsy: SKIPPED (no autopsy-results.json yet; "
              "AUTOPSY runs 12/24 -- refusing to chart invented numbers)",
              file=sys.stderr)
        return None
    label_rate, fix_rate, ns = [], [], []
    for cond in CONDITIONS:
        sub = [r for r in rows if r["condition"] == cond]
        ns.append(len(sub))
        label_rate.append(
            sum(r["label_correct"] for r in sub) / len(sub) if sub else 0)
        fix_rate.append(
            sum(r["fix_verified_by_replay"] for r in sub) / len(sub) if sub else 0)
    fig, ax = plt.subplots(figsize=(7, 4))
    x = range(len(CONDITIONS))
    ax.bar([i - 0.2 for i in x], label_rate, width=0.4,
           label="root-cause label correct")
    ax.bar([i + 0.2 for i in x], fix_rate, width=0.4,
           label="fix verified by replay")
    ax.set_xticks(list(x), [f"{c}\n(n={n})" for c, n in zip(CONDITIONS, ns)])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("rate")
    ax.legend()
    ax.set_title("AUTOPSY: diagnosis quality by evidence condition "
                 "(source: autopsy-results.json)")
    fig.tight_layout()
    path = os.path.join(outdir, "chart-autopsy.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "out"))
    args = ap.parse_args()
    made = [p for p in (chart_heatmap(args.out_dir),
                        chart_evolution(args.out_dir),
                        chart_autopsy(args.out_dir)) if p]
    for p in made:
        print(f"wrote {p}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
