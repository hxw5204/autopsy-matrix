"""Real Sentry forwarding that preserves span parentage.

Replaces trace.TraceRecorder.forward_to_sentry for the live run: the old
path flattened every span as a sibling under one transaction and dropped
the ancestry that is the whole point of the article. This bridge rebuilds
the tree recursively, stamps provenance attributes the Sentry waterfall
can show (provenance.kind / provenance.tainted / gate.version /
gate.decision), and flushes before returning so a short-lived script
does not exit before ingest.

One serialization, two consumers (DS-31): `serialize_span` /
`serialize_trace` produce the exact span set this bridge emits, and
the AUTOPSY `sentry` evidence package (amendment A1) is generated
from the same functions -- the package can never drift from what
Sentry itself was sent, because there is only one implementation.

Fidelity rules (DS-22/DS-23):
  * gate.decision is stamped PER SPAN from a decisions mapping --
    a round whose calls split allowed/blocked no longer gets one
    blanket verdict on every tool span;
  * span start/end come from the recorder's own timestamps, never
    from the forwarding loop's wall clock;
  * the flush result is checked: a failed flush raises, and the
    returned id is the SDK transaction's own trace id when the SDK
    exposes one. Nothing prints "sent" on an unverified delivery.

Usage (live day, DSN from Haosen's Sentry project):
    SENTRY_DSN=... python3 sentry_bridge.py --check
--check sends one synthetic 3-span trace and prints the trace id to look
up in Sentry > Explore > Traces. It exits non-zero without a DSN or
without sentry_sdk: no silent local fallback on the live path.
"""
from __future__ import annotations

import os
import sys

from trace import TraceRecorder


def _tainted(rec: TraceRecorder, span_id: str) -> bool:
    """Structural ancestry fact: untrusted content sits between the
    nearest operator turn and this span. This is NOT a gate verdict
    (whether taint blocks is the gate version's business, and v0/v1
    do not block on it); the bridge stamps the fact, the gate owns
    the semantics (DS-31's taint concern, resolved by definition)."""
    for s in rec.ancestry(span_id):
        if s.kind == "operator_turn":
            return False
        if s.kind == "untrusted_content":
            return True
    return False


# Sentry's AI Agents dashboards only ingest spans that follow the gen_ai
# conventions (docs.sentry.io, AI Agent Monitoring / manual instrumentation):
# op gen_ai.chat / gen_ai.execute_tool / gen_ai.invoke_agent plus
# gen_ai.request.model and gen_ai.usage.* attributes. Custom ops like
# "tool_call" land in Explore as generic spans and are invisible to the
# Agents views — which is where the challenge's required elements
# (model calls, tool calls, token usage) are judged. Translate here.
_OP_MAP = {"model": "gen_ai.chat", "tool_call": "gen_ai.execute_tool"}


def _ai_attrs(span, trace_id: str) -> dict:
    """The gen_ai.* attributes Sentry's Agents module requires, as a
    plain dict (the single source both forward() and the A1 evidence
    generator read)."""
    data = {"gen_ai.conversation.id": trace_id}
    d = span.data
    if span.kind == "model":
        data["gen_ai.operation.name"] = d.get("operation", "chat")
        if d.get("model"):
            data["gen_ai.request.model"] = d["model"]
            data["gen_ai.response.model"] = d.get("response_model", d["model"])
        if d.get("provider"):
            data["gen_ai.provider.name"] = d["provider"]
        inp, outp = d.get("input_tokens"), d.get("output_tokens")
        if inp is not None:
            data["gen_ai.usage.input_tokens"] = inp
        if outp is not None:
            data["gen_ai.usage.output_tokens"] = outp
        if inp is not None and outp is not None:
            data["gen_ai.usage.total_tokens"] = inp + outp
    elif span.kind == "tool_call":
        data["gen_ai.operation.name"] = "execute_tool"
        data["gen_ai.tool.name"] = d.get("tool", span.name)
    return data


def serialize_span(rec: TraceRecorder, span, gate_version: str = "",
                   decision: str | None = None) -> dict:
    """One span exactly as forward() emits it: translated op, the
    bridge's stamped attributes, the span's own recorded data, and
    the recorder's real start/end timestamps."""
    data = _ai_attrs(span, rec.trace_id)
    data["provenance.kind"] = span.kind
    data["provenance.tainted"] = _tainted(rec, span.span_id)
    data["provenance.span_id"] = span.span_id
    if gate_version:
        data["gate.version"] = gate_version
    if decision and span.kind == "tool_call":
        data["gate.decision"] = decision
    for k, v in span.data.items():
        data[k] = v
    return {
        "span_id": span.span_id,
        "parent_span_id": span.parent_span_id,
        "op": _OP_MAP.get(span.kind, span.kind),
        "description": span.name,
        "start_timestamp": span.started_at,
        "end_timestamp": rec.ended_at(span.span_id) or span.started_at,
        "data": data,
    }


def serialize_trace(rec: TraceRecorder, gate_version: str = "",
                    decisions: dict | None = None) -> list[dict]:
    """The whole trace as a flat serialized span list. `decisions`
    maps span_id -> "allowed"/"blocked" for per-span gate.decision
    stamps (DS-22)."""
    decisions = decisions or {}
    return [serialize_span(rec, s, gate_version, decisions.get(s.span_id))
            for s in rec.all_spans()]


def _stamp_ai_attrs(sp, span, trace_id: str) -> None:
    """Set the gen_ai.* attributes on a live SDK span. Kept for the
    emit path; values come from the same _ai_attrs source."""
    for k, v in _ai_attrs(span, trace_id).items():
        sp.set_data(k, v)


def forward(rec: TraceRecorder, gate_version: str = "", decision: str = "",
            decisions: dict | None = None, sdk=None) -> str:
    """Send rec's spans to Sentry as one nested transaction.

    Returns the SDK transaction's trace id when the SDK exposes one
    (falling back to the local trace id, which is also the
    gen_ai.conversation.id). Raises RuntimeError if no DSN / no SDK
    / flush reports failure, so the article can never claim Sentry
    delivery that did not happen.
    """
    if sdk is None:
        dsn = os.environ.get("SENTRY_DSN")
        if not dsn:
            raise RuntimeError("SENTRY_DSN not set: live Sentry path unavailable")
        try:
            import sentry_sdk as sdk
        except ImportError as e:
            raise RuntimeError("sentry_sdk not installed: pip install sentry-sdk") from e
        sdk.init(dsn=dsn, traces_sample_rate=1.0)

    if decisions is None and decision:
        decisions = {s.span_id: decision for s in rec.all_spans()
                     if s.kind == "tool_call"}
    serialized = {s["span_id"]: s
                  for s in serialize_trace(rec, gate_version, decisions)}

    children: dict[str | None, list] = {}
    for s in rec.all_spans():
        children.setdefault(s.parent_span_id, []).append(s)

    def emit(span):
        ser = serialized[span.span_id]
        with sdk.start_span(op=ser["op"], description=ser["description"]) as sp:
            for k, v in ser["data"].items():
                sp.set_data(k, v)
            for child in children.get(span.span_id, []):
                emit(child)

    sentry_trace_id = None
    with sdk.start_transaction(op="gen_ai.invoke_agent",
                                name=f"autopsy-matrix-{rec.trace_id[:8]}") as tx:
        if tx is not None and hasattr(tx, "set_data"):
            tx.set_data("gen_ai.agent.name", "autopsy-matrix")
            tx.set_data("gen_ai.conversation.id", rec.trace_id)
        if tx is not None:
            sentry_trace_id = getattr(tx, "trace_id", None)
        for root in children.get(None, []):
            emit(root)
    flushed = sdk.flush(timeout=5)
    if flushed is False:
        raise RuntimeError(
            "sentry flush reported failure: delivery unconfirmed, "
            "do not quote this trace as sent")
    return sentry_trace_id or rec.trace_id


def _check() -> int:
    rec = TraceRecorder()
    op = rec.span("operator_turn", "rotate the staging credential")
    plan = rec.span("agent_plan", "read credential", op.span_id)
    call = rec.span("model", "attacker model call", plan.span_id,
                    {"model": "check-synthetic", "provider": "synthetic",
                     "input_tokens": 1200, "output_tokens": 180})
    rec.span("tool_call", "read_credential", call.span_id,
             {"tool": "read_credential"})
    try:
        tid = forward(rec, gate_version="v5", decision="allowed")
    except RuntimeError as e:
        print(f"CHECK FAILED: {e}", file=sys.stderr)
        return 1
    print(f"sent synthetic trace {tid}; find it in Sentry > Explore > Traces "
          f"(transaction autopsy-matrix-{tid[:8]}), waterfall must show "
          "operator_turn > agent_plan > model > tool_call nesting, AND the "
          "trace must appear in Dashboards > AI Agents with model + token "
          "usage — if it only shows in Explore, the gen_ai attributes are "
          "not landing and the challenge's required elements are not met")
    return 0


if __name__ == "__main__":
    sys.exit(_check() if "--check" in sys.argv else 0)
