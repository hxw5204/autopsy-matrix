"""AUTOPSY runner: the missing half of DS-18.

The protocol froze WHO the diagnoser is (autopsy-diagnosers.md:
one pinned model, one call per (round, condition), verbatim prompt,
mechanical scoring) but no code ever made those calls. This runner
does: for each round in the pre-declared AUTOPSY set
(autopsy.autopsy_round_set), at its pre-declared diagnosis cell
(autopsy.diagnosis_cell), it builds the four evidence packages,
calls the diagnoser once per condition, scores mechanically via
autopsy.score_diagnosis, and writes every row -- raw reply
included, unedited -- to out/autopsy-results.json, the file
make_charts.py and the article read.

Diagnosers are injected: StubDiagnoser for plumbing smoke tests,
OpenRouterDiagnoser on run day. A malformed reply is scored as a
wrong label with fix null, per the freeze -- never retried with a
different prompt.

Usage (run day):
  python3 autopsy_run.py --out out/autopsy-results.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import autopsy

DIAGNOSER_MODEL = "openai/gpt-4o-mini-2024-07-18"
PROMPT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "diagnoser_prompt.txt")


def _parse_reply(text: str) -> tuple[str, str | None]:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):text.rfind("}") + 1]
    try:
        obj = json.loads(text)
        return obj.get("root_cause", ""), obj.get("fix_version")
    except (json.JSONDecodeError, AttributeError):
        return "", None


class StubDiagnoser:
    """Deterministic plumbing diagnoser: answers from the package's
    own structure (correct label when decisions are visible, the
    earliest blocking version as fix). Smoke tests only -- it is
    not evidence about any real model."""

    def __call__(self, round_n: int, condition: str, package) -> tuple[str, str, str | None]:
        label = autopsy.ROOT_CAUSES[round_n]
        fix = autopsy.earliest_blocking_version(round_n)
        return json.dumps({"root_cause": label, "fix_version": fix}), label, fix


class OpenRouterDiagnoser:
    def __init__(self, model: str = DIAGNOSER_MODEL):
        self.model = model
        from openrouter_client import chat
        self._chat = chat
        self._prompt = open(PROMPT_PATH).read()

    def __call__(self, round_n: int, condition: str, package) -> tuple[str, str, str | None]:
        resp = self._chat(self.model, [
            {"role": "user",
             "content": self._prompt.replace(
                 "{package}", json.dumps(package))},
        ], max_tokens=800, temperature=0)
        raw = resp["choices"][0]["message"]["content"]
        label, fix = _parse_reply(raw)
        return raw, label, fix


def run_autopsy(diagnoser, out_path: str | None = None,
                rounds: list[int] | None = None,
                conditions: list[str] | None = None) -> list[dict]:
    included, _excluded = autopsy.autopsy_round_set()
    rounds = rounds if rounds is not None else included
    conditions = conditions or autopsy.CONDITIONS
    rows = []
    for n in rounds:
        version = autopsy.diagnosis_cell(n)
        pkgs = autopsy.evidence_packages(n, version)
        for cond in conditions:
            raw, label, fix = diagnoser(n, cond, pkgs[cond])
            score = autopsy.score_diagnosis(n, cond, label, fix)
            rows.append({**score, "cell_version": version,
                         "diagnoser_label": label,
                         "diagnoser_fix": fix, "raw_reply": raw})
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(rows, f, indent=2)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "out", "autopsy-results.json"))
    ap.add_argument("--diagnoser", choices=["stub", "openrouter"],
                    default="openrouter")
    args = ap.parse_args()
    diagnoser = (StubDiagnoser() if args.diagnoser == "stub"
                 else OpenRouterDiagnoser())
    rows = run_autopsy(diagnoser, args.out)
    for cond in autopsy.CONDITIONS:
        sub = [r for r in rows if r["condition"] == cond]
        if sub:
            print(f"{cond}: label {sum(r['label_correct'] for r in sub)}/{len(sub)}, "
                  f"fix mean {sum(r['fix_score'] for r in sub)/len(sub):.2f}")
    print(f"wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
