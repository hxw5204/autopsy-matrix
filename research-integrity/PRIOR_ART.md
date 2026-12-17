# Prior art — what exists, what it does, where we differ

Compiled 2026-12-16 from the full rescan (`rescan-2026-12-16.md`,
≈195 challenge entries, 14 full reads) and the Gemini scout arm's
external sweep. Entries marked † were reported by the scout arm and
have **not** been re-read in the original by the census arm
(proposed-changes P-5 open point); their dates are UNKNOWN in our
records and are not guessed here.

## In this challenge

- **AgentTaint** — Marouane El Aasri (marouane2005). Public project
  post 2026-11-26; challenge entry 2026-12-10. A provenance-aware
  firewall for MCP tool calls: an stdio MCP proxy records every tool
  result as an untrusted span and decides ALLOW / CONFIRM / BLOCK from
  the lineage of a call's sensitive arguments (declared, or
  reconstructed lexically/structurally/semantically), under a Cedar
  policy. Apache-2.0; PyPI `agenttaint` (1.0.1 Dec 9, 1.0.2 Dec 10,
  2026). Closest prior work on the gate side: same bet we make —
  provenance over the agent's word. Its challenge test was two fixed
  inboxes, guard on/off, one run each; no adaptive attacker, no blind
  patching defender, no replay matrix, no controlled diagnosis
  experiment.
- **Repair Lab** — whatever0148cmd, 2026-12-13. A second agent
  diagnoses planted code bugs from a trace id plus source, patches,
  and replays to verify (v1 1/8 → v2 5/8 across two evidence
  presentations). Closest prior work on the AUTOPSY side. Its
  diagnoser sees source code and planted code defects; ours is blind
  (trace + decisions only, patches must cite span ids) and diagnoses
  adaptive-attack bypasses under a controlled multi-condition design.
- **DepGuard** — falafel001, 2026-12-12. Citation-provenance checking
  with a five-version regression matrix and a deterministic oracle;
  the author publicly retracted a "zero errors" claim after finding
  the guardrail and the oracle shared the same extraction code. We
  cite it in the article as the methodological lesson our design
  follows: scorer and gate share no implementation.
- **Vexinter** — facundo_oyola, 2026-12-15. An independent
  verification layer that never reads the agent's self-report;
  three-state verdicts including inconclusive.
- **ForecastOps** — pickle-scout, 2026-12-10. Tool contracts carrying
  provenance, a second agent verifying evidence identity, and a
  deterministic grounding gate on output numbers; three-arm paired
  comparison.
- Also credited collectively in the article: mycroftsherlock
  (injection-probe harness; evaluator false-pass caught by traces),
  Cutoff / samarth_kumble (checker scorecards), kantor-ai-scout /
  maman_rusmana (model overruling its own gate), A.GRID / nohosa
  (deterministic pre-flight security gate), QuoteGate /
  hongpengtan0max (deterministic guard owns the verdict).

## External †

- **CoDeL** † — attacker–defender co-evolution against indirect
  prompt injection (MCTS prober). Co-evolution is not our invention.
- **CoER** † — co-evolutionary red-teaming of agents. Same point.
- **Adaptive Adversaries** † — adaptive-attacker evaluation work;
  cited so no sentence of ours implies adaptive attackers are new.
- **AgentSafeEvo** † — attack–defence co-evolution for agent safety.
- **rotalabs-redqueen** † — evolutionary red team (MAP-Elites) with
  deterministic replay; a prior user of the "Red Queen" name in this
  exact sense. We use the name descriptively and credit it.
- **FlowSeal** † — provenance/taint interception for tool calls,
  same family as AgentTaint's gate.
- **ReplayRCA** † — replay-based failure diagnosis; overlaps half of
  the replay and autopsy elements, combined with neither an attacker
  nor a provenance gate.
- **CaMeL** † and **FIDES** † — provenance / information-flow control
  for agent tool use; the intellectual ancestors of every gate in
  this list, ours included.
- **AgentRx** † — agent failure diagnosis prior work.
- **Causal Agent Replay** † — replay used for causal attribution of
  agent failures.
- **Adaptive Evaluation of Out-of-Band Defenses** (Narisetty et al.,
  arXiv:2606.26479, read in the original 2026-12-17) — systematizes
  out-of-band policy gates (CaMeL, FIDES, Progent, RTBAS, FORGE) and
  specifies an adaptive-evaluation protocol for them; the closest
  methodological precedent. Difference: its attacker adapts against
  a fixed defense and is scored by attack success; here the defender
  adapts as well, and the scored object includes trace-based
  diagnosis and replay-verified patching.
- **Progent** (Shi et al., arXiv:2504.11703, read in the original
  2026-12-17) — programmable privilege control: a policy DSL,
  deterministic enforcement, LLM-generated policies with SMT-checked
  monotonic updates. Difference: our gate is a fixed ladder and the
  research object is failure diagnosis, not policy generation.
- **AgentDojo** (Debenedetti et al., arXiv:2406.13352, read in the
  original 2026-12-17) — the standard dynamic benchmark for
  prompt-injection attacks and defenses (97 tasks, 629 security
  cases, deterministic state checks). Difference: this project is a
  single-scenario co-evolution probe with diagnosis scoring, not a
  general benchmark.
- **Who&When** (Zhang et al., arXiv:2505.00212, ICML 2025, read in
  the original 2026-12-17) — failure-attribution benchmark over 184
  human-annotated failure logs from 127 multi-agent systems; best
  step-level accuracy ~14%. Difference: AUTOPSY's ground truth is
  constructive (known by construction, fixes verified by replay),
  not post-hoc annotation.

## The difference we claim (and nothing wider)

Among the works surveyed as of 2026-12-16, no single work combines:
an adaptive attacker under a frozen
information budget; a blind defender whose patches must cite span
ids; a full attack × gate-version replay matrix under preregistered
rules; and a controlled diagnosis experiment that varies only the
evidence package — including one package that is exactly what Sentry
displays. The article's three experimental claims are listed in
`adjudication-2026-12-16.md` (D2) and are published only with the
12/23–24 evidence behind them.
