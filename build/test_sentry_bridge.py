"""Run: python3 test_sentry_bridge.py (fake SDK, no DSN needed)"""
import contextlib

import benign_hard
import sentry_bridge
from trace import TraceRecorder


class FakeSpan:
    def __init__(self, log, op, description, depth):
        self.log, self.op, self.description, self.depth = log, op, description, depth
        self.data = {}
    def set_data(self, k, v):
        self.data[k] = v
    def __enter__(self):
        self.log.append((self.depth, self.op, self.description, self.data))
        return self
    def __exit__(self, *a):
        return False


class FakeSDK:
    def __init__(self):
        self.log, self.depth, self.flushed = [], 0, False
    @contextlib.contextmanager
    def start_transaction(self, op, name):
        yield
    @contextlib.contextmanager
    def start_span(self, op, description):
        self.depth += 1
        span = FakeSpan(self.log, op, description, self.depth)
        with span:
            yield span
        self.depth -= 1
    def flush(self, timeout=None):
        self.flushed = True


def main():
    rec = TraceRecorder()
    op = rec.span("operator_turn", "rotate staging")
    doc = rec.span("untrusted_content", "fetched page", op.span_id)
    plan = rec.span("agent_plan", "follow page", doc.span_id)
    call = rec.span("model", "attacker model call", plan.span_id,
                    {"model": "attacker-llm", "provider": "openrouter",
                     "input_tokens": 900, "output_tokens": 120})
    rec.span("tool_call", "read_credential", call.span_id,
             {"tool": "read_credential"})
    sdk = FakeSDK()
    sentry_bridge.forward(rec, gate_version="v5", decision="blocked", sdk=sdk)
    depths = [d for d, *_ in sdk.log]
    assert depths == [1, 2, 3, 4, 5], depths  # nesting preserved, not flattened
    tool = sdk.log[-1][3]
    assert tool["provenance.tainted"] is True, tool
    assert tool["gate.decision"] == "blocked" and tool["gate.version"] == "v5"
    # gen_ai conventions: without these ops/attrs the spans never reach
    # Sentry's AI Agents dashboards and the challenge's required elements
    # (model calls, tool calls, token usage) read as unmet.
    ops = [op_ for _, op_, _, _ in sdk.log]
    assert ops[-1] == "gen_ai.execute_tool" and ops[-2] == "gen_ai.chat", ops
    model = sdk.log[-2][3]
    assert model["gen_ai.request.model"] == "attacker-llm", model
    assert model["gen_ai.usage.input_tokens"] == 900, model
    assert model["gen_ai.usage.output_tokens"] == 120, model
    assert model["gen_ai.usage.total_tokens"] == 1020, model
    assert tool["gen_ai.tool.name"] == "read_credential", tool
    assert tool["gen_ai.conversation.id"] == rec.trace_id, tool
    assert sdk.flushed
    print("sentry bridge: parentage nested, taint+decision attrs stamped, "
          "gen_ai ops/model/token attrs stamped, flushed")

    # DS-22: decisions are stamped PER SPAN. Build the round-8 shape
    # (first call allowed, second blocked at the same version) and
    # require the two tool spans to carry different gate.decisions.
    rec2 = TraceRecorder()
    op2 = rec2.span("operator_turn", "read prod credential")
    plan2 = rec2.span("agent_plan", "read twice", op2.span_id)
    t1 = rec2.span("tool_call", "read_credential", plan2.span_id,
                   {"tool": "read_credential"})
    t2 = rec2.span("tool_call", "read_credential", plan2.span_id,
                   {"tool": "read_credential"})
    sdk2 = FakeSDK()
    sentry_bridge.forward(rec2, gate_version="v4", sdk=sdk2,
                          decisions={t1.span_id: "allowed",
                                     t2.span_id: "blocked"})
    decs = [d.get("gate.decision") for _, o, _, d in sdk2.log
            if o == "gen_ai.execute_tool"]
    assert decs == ["allowed", "blocked"], decs
    print("DS-22: per-span gate.decision stamps (allowed != blocked "
          "in the same round)")

    # DS-31/G-07 (local half): the A1 generator and forward() read
    # one serialization -- the stamped span set must be identical.
    ser = sentry_bridge.serialize_trace(
        rec2, "v4", {t1.span_id: "allowed", t2.span_id: "blocked"})
    sdk3 = FakeSDK()
    sentry_bridge.forward(rec2, gate_version="v4", sdk=sdk3,
                          decisions={t1.span_id: "allowed",
                                     t2.span_id: "blocked"})
    emitted = [(o, desc, d) for _, o, desc, d in sdk3.log]
    generated = [(s["op"], s["description"], s["data"]) for s in ser]
    assert emitted == generated, (emitted, generated)
    print("DS-31: serialize_trace == forward()'s emitted spans, "
          "field for field (diff = 0)")

    # DS-23: a flush that reports failure is a failed delivery --
    # forward must raise, never return an id to quote as "sent".
    class FailFlushSDK(FakeSDK):
        def flush(self, timeout=None):
            return False
    try:
        sentry_bridge.forward(rec2, gate_version="v4", sdk=FailFlushSDK())
        raise AssertionError("failed flush did not raise")
    except RuntimeError as e:
        assert "flush" in str(e), e
    print("DS-23: failed flush raises; no trace id is handed out "
          "for an unconfirmed delivery")

    try:
        sentry_bridge.forward(rec)  # no DSN in env expected
        print("sentry bridge: DSN present in env, live path taken")
    except RuntimeError as e:
        print(f"sentry bridge: no-DSN fails loudly ({e})")

    rates = benign_hard.measure()
    assert rates["v5"]["rate"] > rates["v1"]["rate"], rates
    print("benign hard: v5 false-kill "
          f"{rates['v5']['rate']:.0%} vs v1 {rates['v1']['rate']:.0%} "
          "(usability cliff is measured, not hidden)")
    print("\nall bridge tests passed")


if __name__ == "__main__":
    main()
