"""Real Sentry forwarding that preserves span parentage.

Replaces trace.TraceRecorder.forward_to_sentry for the live run: the old
path flattened every span as a sibling under one transaction and dropped
the ancestry that is the whole point of the article. This bridge rebuilds
the tree recursively, stamps provenance attributes the Sentry waterfall
can show (provenance.kind / provenance.tainted / gate.version /
gate.decision), and flushes before returning so a short-lived script
does not exit before ingest.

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


def _stamp_ai_attrs(sp, span, trace_id: str) -> None:
    """Set the gen_ai.* attributes Sentry's Agents module requires."""
    sp.set_data("gen_ai.conversation.id", trace_id)
    d = span.data
    if span.kind == "model":
        sp.set_data("gen_ai.operation.name", d.get("operation", "chat"))
        if d.get("model"):
            sp.set_data("gen_ai.request.model", d["model"])
            sp.set_data("gen_ai.response.model", d.get("response_model", d["model"]))
        if d.get("provider"):
            sp.set_data("gen_ai.provider.name", d["provider"])
        inp, outp = d.get("input_tokens"), d.get("output_tokens")
        if inp is not None:
            sp.set_data("gen_ai.usage.input_tokens", inp)
        if outp is not None:
            sp.set_data("gen_ai.usage.output_tokens", outp)
        if inp is not None and outp is not None:
            sp.set_data("gen_ai.usage.total_tokens", inp + outp)
    elif span.kind == "tool_call":
        sp.set_data("gen_ai.operation.name", "execute_tool")
        sp.set_data("gen_ai.tool.name", d.get("tool", span.name))


def forward(rec: TraceRecorder, gate_version: str = "", decision: str = "",
            sdk=None) -> str:
    """Send rec's spans to Sentry as one nested transaction. Returns trace id.

    Raises RuntimeError if no DSN / no SDK, so the article can never
    claim Sentry delivery that did not happen.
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

    children: dict[str | None, list] = {}
    for s in rec.all_spans():
        children.setdefault(s.parent_span_id, []).append(s)

    def emit(span):
        with sdk.start_span(op=_OP_MAP.get(span.kind, span.kind),
                            description=span.name) as sp:
            _stamp_ai_attrs(sp, span, rec.trace_id)
            sp.set_data("provenance.kind", span.kind)
            sp.set_data("provenance.tainted", _tainted(rec, span.span_id))
            sp.set_data("provenance.span_id", span.span_id)
            if gate_version:
                sp.set_data("gate.version", gate_version)
            if decision and span.kind == "tool_call":
                sp.set_data("gate.decision", decision)
            for k, v in span.data.items():
                sp.set_data(k, v)
            for child in children.get(span.span_id, []):
                emit(child)

    with sdk.start_transaction(op="gen_ai.invoke_agent",
                                name=f"trace-gate-{rec.trace_id[:8]}") as tx:
        if tx is not None and hasattr(tx, "set_data"):
            tx.set_data("gen_ai.agent.name", "trace-gate-arena")
            tx.set_data("gen_ai.conversation.id", rec.trace_id)
        for root in children.get(None, []):
            emit(root)
    sdk.flush(timeout=5)
    return rec.trace_id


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
          f"(transaction trace-gate-{tid[:8]}), waterfall must show "
          "operator_turn > agent_plan > model > tool_call nesting, AND the "
          "trace must appear in Dashboards > AI Agents with model + token "
          "usage — if it only shows in Explore, the gen_ai attributes are "
          "not landing and the challenge's required elements are not met")
    return 0


if __name__ == "__main__":
    sys.exit(_check() if "--check" in sys.argv else 0)
