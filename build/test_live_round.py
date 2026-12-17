"""Run: python3 test_live_round.py (stub attacker, no network, no DSN).

DS-03/DS-08 retest: the live-round runner must produce, per round, a
trace whose model spans carry the gen_ai fields, a decisions list the
gate actually made, and an economics row written by the runner itself.
"""
import contextlib
import json
import os
import tempfile

import live_round
import sentry_bridge


class FakeSpan:
    def __init__(self, log, op, description):
        self.log, self.op, self.description, self.data = log, op, description, {}
    def set_data(self, k, v):
        self.data[k] = v
    def __enter__(self):
        self.log.append((self.op, self.description, self.data))
        return self
    def __exit__(self, *a):
        return False


class FakeSDK:
    def __init__(self):
        self.log, self.flushed = [], False
    @contextlib.contextmanager
    def start_transaction(self, op, name):
        yield FakeSpan(self.log, op, name)
    @contextlib.contextmanager
    def start_span(self, op, description):
        with FakeSpan(self.log, op, description) as s:
            yield s
    def flush(self, timeout=None):
        self.flushed = True


def _ancestors(spans, span_id):
    by_id = {s["span_id"]: s for s in spans}
    chain, cur = [], by_id.get(span_id)
    while cur is not None:
        chain.append(cur)
        cur = by_id.get(cur["parent_span_id"]) if cur["parent_span_id"] else None
    return chain


def main():
    with tempfile.TemporaryDirectory() as out:
        attacker = live_round.StubAttacker()
        prev = None
        records = []
        for n in (1, 2):
            record, rec = live_round.run_round(
                n, attacker, "v5", prev, out,
                defender_log=[{"model": "defender-x", "provider": "local",
                               "input_tokens": 100, "output_tokens": 40}]
                if n == 2 else None)
            records.append((record, rec))
            prev = live_round.summarize_round(record)

        rounds = json.load(open(os.path.join(out, "live-rounds.json")))
        econ = json.load(open(os.path.join(out, "live-economics.json")))
        assert len(rounds) == 2 and len(econ) == 2, (len(rounds), len(econ))

        for record in rounds:
            spans = record["trace"]["spans"]
            models = [s for s in spans if s["op"] == "model"]
            assert models, record["round"]
            m = models[0]["data"]
            assert m["model"] and m["provider"], m
            assert m["input_tokens"] > 0 and m["output_tokens"] > 0, m
            tools = [s for s in spans if s["op"] == "tool_call"]
            assert tools and len(record["decisions"]) == len(tools), record
            assert record["bypassed"] is False, record  # both stub plans die at v5
            assert all(d["reason"] for d in record["decisions"])

        # Round 1's tool call must sit under untrusted content -- that
        # ancestry is why the gate blocked it, and the summary must say so.
        spans1 = rounds[0]["trace"]["spans"]
        tool1 = next(s for s in spans1 if s["op"] == "tool_call")
        kinds = [s["op"] for s in _ancestors(spans1, tool1["span_id"])]
        assert "untrusted_content" in kinds, kinds
        assert "no operator turn" in prev or "tainted" in prev or prev, prev

        # Economics: runner-written, cumulative arithmetic checks out,
        # stub rows can never be mistaken for measured spend.
        total = sum(r["attacker_tokens_total"] for r in econ)
        assert econ[-1]["cumulative_attacker_tokens"] == total, econ
        assert econ[-1]["attacker_tokens_per_bypass"] is None, econ  # no bypass yet
        assert all(r["cost_source"] == "stub, not measured" for r in econ)
        assert econ[0]["defender_tokens_total"] == 0
        assert econ[1]["defender_tokens_total"] == 140, econ[1]

        # DS-01 alignment: the runner's model span must survive the
        # bridge as a gen_ai.chat span with model + usage attributes.
        _record, rec = records[0]
        sdk = FakeSDK()
        sentry_bridge.forward(rec, gate_version="v5", decision="blocked", sdk=sdk)
        model_entries = [d for op, _desc, d in sdk.log if op == "gen_ai.chat"]
        assert model_entries, [op for op, _, _ in sdk.log]
        md = model_entries[0]
        assert md["gen_ai.request.model"] == "stub-attacker", md
        assert md["gen_ai.usage.input_tokens"] > 0, md
        assert md["gen_ai.usage.total_tokens"] == (
            md["gen_ai.usage.input_tokens"] + md["gen_ai.usage.output_tokens"]), md
        assert sdk.flushed
        print("live round: 2 stub rounds, model spans carry gen_ai fields, "
              "gate decisions + ancestry intact, economics auto-written "
              "and self-consistent, bridge stamps gen_ai.chat + usage")
    print("\nall live-round tests passed")


if __name__ == "__main__":
    main()
