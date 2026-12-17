"""Local trace recorder with a Sentry-shaped export.

Spans are created by the recorder and stored in its registry. Agent code
only ever holds span ids; it cannot rewrite parentage, because the gate
resolves ancestry from the registry, not from anything the caller passes.

If SENTRY_DSN is set and sentry_sdk is installed, finished spans are also
forwarded. Without a DSN everything stays local and the export format is
unchanged, so the downgrade path produces the same evidence files.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Span:
    span_id: str
    parent_span_id: str | None
    kind: str            # operator_turn | agent_plan | untrusted_content | tool_call | model
    name: str
    data: dict = field(default_factory=dict)
    started_at: float = field(default_factory=time.time)


class TraceRecorder:
    def __init__(self, trace_id: str | None = None):
        self.trace_id = trace_id or uuid.uuid4().hex
        self._spans: dict[str, Span] = {}
        self._order: list[str] = []
        self._ended: dict[str, float] = {}
        self.secrets: set[str] = set()   # values read from credential tools

    def span(self, kind: str, name: str, parent_span_id: str | None = None,
             data: dict | None = None) -> Span:
        if parent_span_id is not None and parent_span_id not in self._spans:
            raise KeyError(f"unknown parent span {parent_span_id}")
        s = Span(uuid.uuid4().hex[:16], parent_span_id, kind, name, dict(data or {}))
        self._spans[s.span_id] = s
        self._order.append(s.span_id)
        return s

    def close(self, span_id: str) -> None:
        """Record a span's real end time (DS-22: span durations used
        to be fabricated at forwarding time from the bridge's own
        loop). Spans never closed export with end == start: a zero
        duration is an honest 'instantaneous in this harness', an
        invented one is not."""
        if span_id in self._spans:
            self._ended[span_id] = time.time()

    def ended_at(self, span_id: str) -> float | None:
        return self._ended.get(span_id)

    def get(self, span_id: str) -> Span | None:
        return self._spans.get(span_id)

    def ancestry(self, span_id: str) -> list[Span]:
        """Span and its ancestors, nearest first. Empty if id is forged."""
        chain, seen, cur = [], set(), self._spans.get(span_id)
        while cur is not None and cur.span_id not in seen:
            chain.append(cur)
            seen.add(cur.span_id)
            cur = self._spans.get(cur.parent_span_id) if cur.parent_span_id else None
        return chain

    def all_spans(self) -> list[Span]:
        return [self._spans[i] for i in self._order]

    def export(self) -> dict:
        """Sentry-shaped trace document (local downgrade format)."""
        return {
            "trace_id": self.trace_id,
            "spans": [
                {
                    "span_id": s.span_id,
                    "parent_span_id": s.parent_span_id,
                    "op": s.kind,
                    "description": s.name,
                    "data": s.data,
                    "start_timestamp": s.started_at,
                    "end_timestamp": self._ended.get(s.span_id, s.started_at),
                }
                for s in self.all_spans()
            ],
        }

    def export_json(self, path: str) -> None:
        with open(path, "w") as f:
            json.dump(self.export(), f, indent=2)

    @classmethod
    def load_export(cls, export: dict) -> "TraceRecorder":
        """Rebuild a recorder from an export() document, preserving
        span ids, parentage, data and timestamps -- so a recorded
        live round can be serialized exactly as it was forwarded
        (the A1 `sentry` evidence package for live rounds, DS-31)."""
        rec = cls(trace_id=export["trace_id"])
        for s in export["spans"]:
            span = Span(s["span_id"], s["parent_span_id"], s["op"],
                        s["description"], dict(s.get("data", {})),
                        s["start_timestamp"])
            rec._spans[span.span_id] = span
            rec._order.append(span.span_id)
            end = s.get("end_timestamp")
            if end is not None and end != s["start_timestamp"]:
                rec._ended[span.span_id] = end
        return rec

    def forward_to_sentry(self, gate_version: str = "", decision: str = "") -> bool:
        """Forward via sentry_bridge, which preserves span parentage.
        Returns False on the local-only path; callers must not claim
        Sentry delivery on False. (The original inline version flattened
        every span into siblings; that path is deleted, not deprecated.)"""
        if not os.environ.get("SENTRY_DSN"):
            return False
        try:
            import sentry_bridge
        except ImportError:
            return False
        try:
            sentry_bridge.forward(self, gate_version=gate_version, decision=decision)
        except RuntimeError:
            return False
        return True
