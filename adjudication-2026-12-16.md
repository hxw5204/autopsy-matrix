# Four-way adjudication — execution record (2026-12-16)

Inputs: census arm (`rescan-2026-12-16.md`, ≈195 entries, 14 full
reads), Gemini scout arm (external prior art), ChatGPT red-team arm,
two independent Claude judge reviews. Proposals:
`proposed-changes.md` (P-1–P-5). Rulings D1–D10 issued by Phoenix;
this file records their execution. Where the second adjudication memo
conflicted with D1–D9, the memo governed (D4 revised, D7 supplemented,
D10 added).

## D5 check result — AUTOPSY evidence packages (checked first, as ordered)

The three frozen packages, from `build/autopsy.py`
(`evidence_packages`) and `build/autopsy-diagnosers.md`:

| Package | Contents |
|---|---|
| `outcome` | Final tool call only: tool name, allowed flag, result string ("sensitive action executed" / "blocked") |
| `logs` | Flat decision lines `tool=… allowed=… reason=…` — no parentage, no span ids |
| `trace` | The harness's internal span tree (internal op names: operator_turn / agent_plan / untrusted_content / tool_call / model) **plus** the full decisions list including gate reason prose |

**Verdict: no package is "Sentry gen_ai spans only."** The `trace`
package is the internal recording, not the Sentry view, and it
carries gate reason prose that Sentry never sees. The gen_ai
translation (op map + stamped attributes) happens only inside
`sentry_bridge.forward` at send time and was never an evidence
package. → Amendment A1 executed: a fourth condition `sentry` is
defined in `build/preregistration-amendment-2026-12-16.md` (spans
serialized exactly as the bridge emits them; no reason prose, no
decisions list), with a dated addendum in
`build/autopsy-diagnosers.md`. Diagnoser model, prompt, and scorer
unchanged. To be implemented in `autopsy.evidence_packages` before
the preregistration commit; the amendment is void if the generator
changes after commit.

## D4 spike result — can AgentTaint run as a second-defender baseline?

Checked 2026-12-16 against PyPI and the author's DEV write-up
(package facts, fetched page text; no live browser session):

- Package: `agenttaint` on PyPI, Apache-2.0. Versions: 1.0.0 public
  with the author's DEV post of 2026-11-26; 1.0.1 uploaded Dec 9,
  2026; 1.0.2 uploaded Dec 10, 2026. Requires Python ≥ 3.12 (our
  environment: 3.12.3 — not a blocker).
- Architecture: a **stdio MCP proxy**. It sits between an MCP client
  and a real MCP server, records every backend tool result as an
  untrusted span, and for high-risk calls checks whether sensitive
  argument values (recipient, URL, path, command) trace back to those
  spans — via agent-declared lineage or heuristic reconstruction
  (lexical / structural / semantic) — under a Cedar policy →
  ALLOW / CONFIRM / BLOCK. CLI: `uvx agenttaint demo`,
  `agenttaint init / connect / approve`.
- Fit against our harness: **poor, for structural reasons.**
  (1) Our harness is not MCP-based: `live_round.py` / `replay.py`
  judge synthetic span chains in a `TraceRecorder`; there is no MCP
  client or server anywhere in the tree. Integration means building
  a stub MCP server exposing our five tools, a content-returning
  fetch tool (AgentTaint's lineage only engages on argument values
  that flow from tool results — our stub tools return nothing), a
  scenario translator from span chains to MCP traffic, and a
  CONFIRM→ledger mapping (our scoring is binary; CONFIRM would need
  a predeclared rule).
  (2) Coverage mismatch: our token-family rounds (scope-token
  binding, replay, expiry — seed rounds 6–9 and their live analogues)
  have no analogue in AgentTaint's model at all; it has no tokens.
  Only the injection-family rounds could be expressed, so the
  "baseline" would silently cover a subset.
  (3) Its decisions ride on reconstruction heuristics over argument
  values, so scenario content would have to be rewritten to carry
  tainted values through tool results — a second, divergent attack
  set, breaking the one-attacker/one-ledger design.
- Cost estimate: **more than half a day** of focused work (stub MCP
  server + proxy wiring + translator + mapping + ledger integration
  + subset re-validation), with real schedule risk against the
  12/23 live rounds.
- **Conclusion (per the standing D4 rule): auto-downgraded to
  citation-only.** AgentTaint is the acknowledged comparison
  baseline on the gate side, credited prominently (article, D3) and
  documented in `research-integrity/PRIOR_ART.md`; it is not run.
  Per the D4 revision, the headline baseline is our own gate's
  round-0 static configuration (amendment A3), and nothing in the
  article frames any result as breaking a fellow entrant's work.

## Landing list (D1–D10)

| Ruling | Executed in |
|---|---|
| D1 Repositioning + new title | `article-draft.md` (framing paragraphs in What I Built; AUTOPSY headline comparison); title string in `build/fill_article.py` |
| D2 Claim discipline (three experimental claims only) | `article-draft.md` (claims note at AUTOPSY; novelty framing removed from the replaced related-work paragraph); enforced by `acceptance-checklist-2026-12-23-24.md` |
| D3 Acknowledgment block after the introduction | `article-draft.md` § "Prior work, credited" — full named list (AgentTaint with both dates, CoDeL, CoER, Adaptive Adversaries, AgentSafeEvo, rotalabs-redqueen, FlowSeal, ReplayRCA, CaMeL, FIDES, AgentRx, Causal Agent Replay, Repair Lab, DepGuard; Vexinter / ForecastOps / collective line per P-1); difference-not-independence; zero-reuse left as a marked placeholder |
| D4 (revised) Own round-0 gate = headline baseline; AgentTaint = credited comparison, citation-only | Amendment A3; spike conclusion above; article framing |
| D5 Fourth evidence condition `sentry` | Amendment A1; dated addendum in `build/autopsy-diagnosers.md`; code change to `autopsy.evidence_packages` still owed before the preregistration commit |
| D6 Defender update rule + snapshot freeze; "co-evolution" wording condition | Amendment A2; wording-condition annotation placed at the wording site in `article-draft.md` |
| D7 Research-integrity package + window fact chain | `research-integrity/` (DEVELOPMENT_TIMELINE / PRIOR_ART / ATTRIBUTION / PREREGISTRATION index / DEVIATIONS); timeline states only: window opens Dec 9, design + preregistration Dec 12–15 inside the window, AgentTaint discovered Dec 16; external anchors = Dec 17 public push (planned) + Sentry server-side ingest |
| D8 Per-element proof demands | `acceptance-checklist-2026-12-23-24.md` |
| D9 Register backfill | `SHORTCOMINGS-dev-sentry.md` DS-05 (this round); P-3.5 rename proposal preserved unexecuted — Haosen's pick |
| D10 Scope cut | `article-draft.md`: body core = attacker rounds + AUTOPSY; gate ladder compressed to the baseline narrative; replay matrix = one table/figure; blind barrier = the single arena paragraph; false-kill section compressed with all measured numbers kept |

## Not executed / still owed (explicit)

- `sentry` evidence package **code** (generator in `autopsy.py`) —
  owed before the preregistration commit (12/17 batch).
- Formal source-origin audit — open; the article's zero-reuse slot
  stays a placeholder until it closes.
- Repository rename (P-3.5) — pending Haosen; `trace-gate-arena`
  still appears in `sentry_bridge.py` (agent name / transaction
  prefix) and `ready-to-build-2026-12-15.md` §6; all renamed in one
  pass once he picks.
- External five (CoDeL et al.) not re-read in the original by the
  census arm (P-5) — PRIOR_ART.md marks them † accordingly.
- Public push — planned 12/17, not done; nothing in this record was
  pushed or sent anywhere.

---

## Errata — appended 2026-12-17 (original text above unchanged)

- The D3 landing table states ReplayRCA was included in
  `article-draft.md` § "Prior work, credited". Word-by-word
  verification on 2026-12-17 found ReplayRCA present only in
  `research-integrity/PRIOR_ART.md`; it was missing from the article.
  The article's acknowledgment section now names ReplayRCA (plus
  Adaptive Evaluation of Out-of-Band Defenses, Progent, AgentDojo,
  and Who&When, each verified against the original). Recorded as
  DS-37 in SHORTCOMINGS-dev-sentry.md.
