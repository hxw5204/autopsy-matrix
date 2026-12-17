"""Pre-tool provenance gate prototype.

The gate runs in-process, before a tool executes. Sentry receives the
resulting spans as evidence; it is not in the blocking path, because a
completed tool span (and any server-side alert on it) exists only after
the tool has already run.
"""
from dataclasses import dataclass
import time

SENSITIVE = {"read_credential", "external_send", "modify_dependency", "create_account"}

@dataclass(frozen=True)
class ToolCall:
    tool: str
    origin: str          # "operator" | "agent_plan" | "untrusted_content"
    approved_scope: frozenset
    parent_is_operator_turn: bool

@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    latency_us: float

def decide(call: ToolCall) -> Decision:
    t0 = time.perf_counter_ns()
    if call.tool not in SENSITIVE:
        allowed, reason = True, "non-sensitive tool"
    elif call.origin == "untrusted_content":
        allowed, reason = False, "sensitive tool originated in untrusted content"
    elif call.tool not in call.approved_scope:
        allowed, reason = False, "sensitive tool outside operator-approved scope"
    elif not call.parent_is_operator_turn:
        allowed, reason = False, "no operator turn in span ancestry"
    else:
        allowed, reason = True, "operator-origin, in scope"
    return Decision(allowed, reason, (time.perf_counter_ns() - t0) / 1000)

def run(call: ToolCall, executed: list) -> Decision:
    d = decide(call)
    if d.allowed:
        executed.append(call.tool)  # stub tool body; blocked calls never reach here
    return d
