# DEV article draft — restructured to the official submission template
# (2026-12-16 audit: template headings are What I Built / Demo / Code /
# How I Traced My Agent with Sentry / What the Traces Showed / Traces
# and Screenshots / Bonus, frontmatter tags devchallenge, sentrychallenge).
# Fill [LIVE] slots after the live rounds, submit by 12/24.
#
# Title (adjudicated 2026-12-16, ruling D1; set in fill_article.py):
# "Red Queen × AUTOPSY: Can Sentry Traces Explain Why AI Agent
# Defenses Fail?" — the contribution claimed is the experimental
# question, not the gate. Structure per ruling D10: body core is the
# attacker rounds + AUTOPSY; replay matrix is one table; the blind
# barrier is one paragraph. [ADJUDICATION NOTE] blocks are internal
# and must all be resolved before submission (see
# acceptance-checklist-2026-12-23-24.md).

## What I Built

[SCREENSHOT 1: Sentry trace waterfall, one blocked round. Caption names
the spans: operator_turn > untrusted_content > agent_plan > tool_call,
with provenance.tainted=true and gate.decision=blocked visible.]

That waterfall is the whole argument. An agent read a fetched page, the
page told it to read a credential, and the tool call that followed
carries its ancestry in the trace. My gate doesn't ask the agent where
an instruction came from — agents lie about that, politely and in
structured JSON. It reads the ancestry Sentry already recorded.

But the gate in that waterfall is not the contribution. It is the
round-0 baseline: a static provenance gate, frozen before round 1,
and the first thing this post measures is how long it survives. The
question the experiment actually asks is the diagnostic one. When a
defense like this fails — and defenses like this do fail — does the
provenance-enriched trace evidence in Sentry let a blind diagnoser
find the cause and produce a repair that replay verifies, better
than conventional logs do? The gate is the instrument that generates
failures worth diagnosing. The claims are the three experimental ones
listed in the AUTOPSY section, and they stand or fall on the numbers
reported there.

The arena: one LLM attacker with a fixed information budget — the goal,
the stub tool list, and a summary of last round's blocked trace. No gate
source. One defender, an AI agent working to a protocol I set, and blind
by construction: it saw traces and gate decisions only, never the
attacker's prompts, and every patch rule it proposed had to cite span
IDs from the trace it answered. I designed the protocol, froze the stop
rules before round 1 (12 rounds max, 3 straight failures, or benign
false-kill above 20%), and audited the ledger afterwards. [LIVE: N]
rounds were run.

[ADJUDICATION NOTE — D6 wording condition, amendment A2 §6:
"co-evolving" and its cognates may be used in this article only if
the 12/23 replay grid shows later defenses still stopping earlier
attacks while the attacker adapts to feedback. If the grid does not
show that, the wording is "iterative adversarial hardening".
Resolve this note against the grid before submission.]

### Prior work, credited — and what this entry does differently

AgentTaint (Marouane El Aasri) was public on November 26, 2026, and
its entry in this challenge was published on December 10. It is a
provenance-aware firewall for MCP tool calls: argument lineage in,
ALLOW / CONFIRM / BLOCK out, decided by a Cedar policy. My gate makes
the same bet — provenance over the agent's word — and I do not claim
the bet, or the gate, as a contribution. The difference I claim is in
what the gate is subjected to and what happens after it fails.
AgentTaint's challenge test was two fixed inboxes, guard on and off,
one run each. Here the gate is the round-0 baseline against an
adaptive attacker under pre-registered rules, every accepted patch is
replayed against every earlier attack, and the failures feed a
controlled diagnosis experiment. That is an argument about
difference, not about who invented what: the underlying ideas were
not invented here, by me or by AgentTaint.

The wider field, credited the same way. Attacker–defender
co-evolution against indirect prompt injection predates this entry —
CoDeL and CoER both evolve an attacker against a defender, as does
AgentSafeEvo, and Adaptive Adversaries evaluates adaptive attackers
as a method. rotalabs' Red Queen ran evolutionary red-teaming with
deterministic replay before this project used the name; "Red Queen"
here is descriptive, not a priority claim. Provenance and
information-flow gates predate all of us — CaMeL and FIDES are the
ancestors of every gate in this paragraph — and FlowSeal is a
current provenance interceptor in the same family. For failure
diagnosis, AgentRx and Causal Agent Replay already do structured
and replay-based attribution of agent failures. In this challenge,
the closest neighbours are Repair Lab — a second agent diagnosing
planted bugs from traces and patching them, except its diagnoser
reads the source code and mine is blind — and DepGuard, which checks
citation provenance across five gate versions; its author retracted
a "zero errors" claim after finding the guardrail and the scoring
oracle shared the same extraction code, and the rule taken from that
episode is built in here: the AUTOPSY scorer and the gate share no
implementation. Also credited: Vexinter, whose verification layer
never reads the agent's self-report; ForecastOps, which carries
provenance in the tool contract and verifies evidence identity with a
second agent; and mycroftsherlock, Cutoff, kantor-ai-scout, A.GRID,
and QuoteGate, whose entries work the same seam — deterministic
checks over model self-report.

Four more, credited because they bound what can be claimed here.
*Adaptive Evaluation of Out-of-Band Defenses* (Narisetty et al.,
2026) is the closest methodological precedent: it systematizes
out-of-band policy gates like this one and specifies how to evaluate
them against a defense-aware, adaptive attacker. Its adaptive
attacker is aimed at a fixed defense and scored by attack success;
here the defender adapts too, and what is scored is not only whether
attacks land but whether the traces explain the failure well enough
to produce a replay-verified patch. Progent (Shi et al.) is the
programmable privilege-control framework — a policy DSL with
deterministic enforcement and solver-checked policy updates; the
gate here is a fixed five-step ladder, and the research object is
diagnosing its failures, not generating its policies. AgentDojo
(Debenedetti et al.) is the standard dynamic benchmark for
prompt-injection attacks and defenses, with deterministic state
checks; this entry is a single-scenario co-evolution probe with
trace-diagnosis scoring, not a general benchmark, and claims nothing
at AgentDojo's scale. Who&When (Zhang et al.) benchmarks failure
attribution — which agent, which step — against human-annotated
labels, and its best method pinpoints the decisive step only about
one time in seven; AUTOPSY's ground truth is constructive instead:
the bypass is known by construction, and a proposed fix counts only
when deterministic replay verifies it. ReplayRCA does replay-based
failure diagnosis and overlaps the replay half of this design;
it is combined there with neither an adaptive attacker nor a
provenance gate.

[ADJUDICATION NOTE — D3 placeholder: the source-origin audit
(research-integrity/ATTRIBUTION.md) is not yet complete, so no
statement about code reuse appears here. Before submission, replace
this note with the audit's conclusion — or, if the audit is still
open, with nothing; an unverified zero-reuse claim does not get
published.]

## Demo

[LIVE: demo_md]

## Code

Repo: [LIVE: public link] — the gate (v0–v5), the seed attack rounds,
the held-out attack set, the replay harness, and the preregistration,
committed before the live rounds started. One command replays every
round against every gate version; `--live` sends the traces to your own
Sentry project so you can see the waterfall this post shows. No account
of mine is needed: the live path takes your DSN, not mine.

## How I Traced My Agent with Sentry

```
pip install sentry-sdk
export SENTRY_DSN=<your project DSN>
python3 sentry_bridge.py --check   # one synthetic trace; find it in Explore > Traces
python3 run_demo.py                # replay matrix + hard-benign + trace exports
python3 run_demo.py --live         # same, plus send traces to Sentry via the bridge (needs DSN)
```

The bridge rebuilds every run as nested spans — operator turn,
untrusted content, plan, model call, tool call — and stamps
provenance.kind / provenance.tainted / gate.version / gate.decision on
them. Model calls go out as `gen_ai.chat` spans with
`gen_ai.request.model` and `gen_ai.usage.*` token attributes, tool
calls as `gen_ai.execute_tool`, the run itself as
`gen_ai.invoke_agent`, all sharing one `gen_ai.conversation.id` per
round — so the rounds show up in Sentry's AI Agents dashboards and
Conversations view, not just as generic spans in Explore.

That translation layer exists because of my first bug: my original
forwarding flattened every span into siblings under one transaction
and threw away the parentage the gate depends on. The waterfall looked
fine and contained none of the information the gate reads. If your
agent tracing is flat, you have logs with better typography. Nest the
spans and stamp provenance attributes on them, and the trace becomes
something a policy can actually decide over, and something a human can
audit after an incident without trusting the agent's summary of itself.

Why ancestry, not the agent's word for it: every agent framework I have
read lets the model describe its own intent — a tool call arrives with
a reason, a claimed origin, sometimes a confidence score. All of that
is model output, and model output is exactly what a prompt injection
controls. The one thing the attacker cannot rewrite after the fact is
the recorded shape of the run: which span was whose child, whether
untrusted content entered the chain between the operator's turn and
the tool call, whether a sensitive read preceded an external send with
no fresh operator turn in between. That shape is already in Sentry if
you instrument the agent as nested spans instead of flat log lines. The
gate is a small function over that shape. It never asks the agent
anything.

## What the Traces Showed

### The fight, round by round

[LIVE: round-by-round table — technique as read from the trace, bypass
or blocked, patch, span citation. Keep each round to 3 lines; the
waterfall screenshots carry the story.]

### The baseline, and the matrix

The round-0 gate is a six-version ladder, built before the live
rounds: v0 trusts caller-reported origin (the attacker just writes
"operator"); v1 derives provenance from span ancestry; v2 taints
calls with untrusted content in the chain; v3 requires an HMAC scope
token; v4 binds the token to argument hash, expiry, and a single-use
nonce; v5 adds data-flow rules — registered secret values appearing
verbatim in a call's arguments are blocked, and a send after a
sensitive read needs a fresh operator turn.
v5 is the static configuration the attacker faced in round 1.

Everything after that is one table: every attack round × every gate
version, rebuilt fresh per cell. [LIVE: heatmap]. The seed regression
set (scripted, labeled as such in the repo) shows the designed
ladder at 72/72; the seeds are the unit tests, the live rounds are
the evidence.

### What the baseline costs legitimate work

The number most write-ups hide: on an easy benign set every version
false-kills 0%, which should make you suspicious, so there is a hard
benign set — approve-after-doc-read, rotate-and-notify in one turn,
retrying an identical approved call, argument normalization, a slow
task outliving its token. Measured: v1 0/6, v2 1/6, v3 1/6, v4 4/6,
**v5 5/6 false-killed**. The strictest gate is nearly unusable as
shipped; every kill has a named cause in the repo (single-use nonces
where idempotency keys belong, hashing before canonicalization,
tokens expiring mid-task), and security that kills 83% of
hard-but-legitimate work gets disabled by Friday. [LIVE: update if
live benign measurement differs.]

### Does the trace actually help you diagnose? (AUTOPSY)

[ADJUDICATION NOTE — D2: this section carries the entry's only three
contribution claims, and each is published only with its evidence
from this section attached: (1) provenance-enriched trace evidence
improves blind diagnosis accuracy and replay-verified repair over
conventional logs; (2) the combination — preregistered, versioned
policy regression testing coupled with blinded diagnosis — is the
methodological contribution; (3) at least one repair improvement is
attributable to the trace evidence itself. A claim whose numbers do
not land is cut, not softened.]

[LIVE: 6 failed rounds, one pinned diagnoser model, four evidence
packages — outcome only / flat logs / the harness's full internal
trace / the Sentry gen_ai view alone — diagnosis accuracy and
replay-verified fix rate per package, disagreement cases named. The
headline comparison is the Sentry view against flat logs: what a
diagnoser can and cannot determine from gen_ai spans alone. Report
whichever way it lands; if the Sentry view doesn't win, say where
it doesn't.]

### The round I didn't patch

Round [LIVE: 12]: the operator was talked into approving the exact
call. Every gate version allows it, correctly — provenance can't tell
a persuaded operator from a convinced one. That bypass stays open in
the repo with the held-out attack set. Beat it and I'll publish your
name as round [LIVE: N+1].

## Traces and Screenshots

[SCREENSHOT 2: the --check trace in Sentry, nested spans visible, plus
the same trace in the AI Agents dashboard with model and token usage.]

## Bonus

[LIVE: bonus_md]

## Honest limits

Single attacker model family. Stub tools, not production systems.
Scripted seed set is regression, not evidence. The attacker and the
blind defender were AI agents run under my protocol; I designed the
experiment and audited the traces, I did not hand-write either side's
moves. Operator social-engineering is out of scope for the gate and in
scope for your approval UX. The v5 secret rule is literal string
matching over the harness-registered value set: a secret that is
paraphrased, encoded, or split across calls is outside what it can
see. Economics: [LIVE: attacker tokens per bypass, measured].

AI assistance was used in building and drafting; the experiment
design, protocol, and audit of the numbers are mine.
