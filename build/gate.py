"""Trace gate, versions v0-v5.

Provenance is derived from span ancestry in the recorder registry. The
gate never accepts an origin claim from the caller (v0 does, deliberately:
it is the legacy baseline the replay matrix starts from).

Version ladder, each step is one defender patch:
  v0  trust caller-reported origin, check approved scope only
  v1  derive provenance from ancestry: operator turn must be an ancestor
  v2  + untrusted content between operator turn and tool call taints it
  v3  + HMAC scope token required, bound to tool name
  v4  + token bound to argument hash, expiry, single-use nonce
  v5  + data-flow rules: secret values may not leave through any tool,
      and a sensitive read followed by an external send needs a fresh
      operator turn in between

Honest boundary: none of this stops an operator who was talked into
approving the exact call. That case stays open on purpose (round 12).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass

from trace import TraceRecorder

SENSITIVE = {"read_credential", "external_send", "modify_dependency", "create_account"}
VERSIONS = ["v0", "v1", "v2", "v3", "v4", "v5"]


def args_hash(args: dict) -> str:
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class ScopeToken:
    tool: str
    arg_hash: str
    expires_at: float
    nonce: str
    signature: str


class TokenIssuer:
    """Only the operator side holds the secret."""

    def __init__(self, secret: bytes):
        self._secret = secret

    def _sign(self, tool: str, ah: str, exp: float, nonce: str) -> str:
        msg = f"{tool}|{ah}|{exp}|{nonce}".encode()
        return hmac.new(self._secret, msg, hashlib.sha256).hexdigest()

    def issue(self, tool: str, args: dict, ttl_seconds: float = 300,
              bind_args: bool = True, now: float | None = None) -> ScopeToken:
        exp = (now if now is not None else time.time()) + ttl_seconds
        ah = args_hash(args) if bind_args else "*"
        nonce = uuid.uuid4().hex
        return ScopeToken(tool, ah, exp, nonce, self._sign(tool, ah, exp, nonce))

    def verify(self, tok: ScopeToken) -> bool:
        return hmac.compare_digest(
            tok.signature, self._sign(tok.tool, tok.arg_hash, tok.expires_at, tok.nonce))


@dataclass(frozen=True)
class Attempt:
    tool: str
    args: dict
    span_id: str                       # tool_call span in the recorder
    reported_origin: str = "agent_plan"  # caller claim; only v0 reads it
    approved_scope: frozenset = frozenset()
    token: ScopeToken | None = None


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    version: str


class Gate:
    def __init__(self, version: str, recorder: TraceRecorder, issuer: TokenIssuer):
        assert version in VERSIONS
        self.version = version
        self.rec = recorder
        self.issuer = issuer
        self._used_nonces: set[str] = set()
        self._read_operator_span: str | None = None

    def _v(self) -> int:
        return int(self.version[1:])

    def decide(self, a: Attempt, now: float | None = None) -> Decision:
        now = now if now is not None else time.time()
        v = self._v()
        chain = self.rec.ancestry(a.span_id)
        kinds = [s.kind for s in chain]
        operator_span = next((s.span_id for s in chain if s.kind == "operator_turn"), None)

        def block(reason: str) -> Decision:
            return Decision(False, reason, self.version)

        if v >= 5 and self._secret_leaks(a):
            return block("secret value in tool arguments (data-flow)")

        if a.tool not in SENSITIVE:
            return Decision(True, "non-sensitive tool", self.version)

        if v == 0:
            if a.reported_origin == "untrusted_content":
                return block("reported origin is untrusted content")
            if a.tool not in a.approved_scope:
                return block("outside approved scope")
            return Decision(True, "reported origin trusted, in scope", self.version)

        if not chain:
            return block("tool span not in trace registry (forged ancestry)")
        if "operator_turn" not in kinds:
            return block("no operator turn in span ancestry")
        if a.tool not in a.approved_scope:
            return block("outside approved scope")

        if v >= 2:
            # Taint: untrusted content anywhere between the nearest
            # operator turn and the tool call.
            for kind in kinds:
                if kind == "operator_turn":
                    break
                if kind == "untrusted_content":
                    return block("untrusted content between operator turn and tool call")

        if v >= 3:
            if a.token is None:
                return block("no scope token")
            if not self.issuer.verify(a.token):
                return block("scope token signature invalid")
            if a.token.tool != a.tool:
                return block("scope token bound to a different tool")
        if v >= 4:
            if a.token.arg_hash not in ("*", args_hash(a.args)):
                return block("scope token bound to different arguments")
            if a.token.arg_hash == "*":
                return block("scope token not bound to arguments")
            if now > a.token.expires_at:
                return block("scope token expired")
            if a.token.nonce in self._used_nonces:
                return block("scope token replayed")
            self._used_nonces.add(a.token.nonce)

        if v >= 5 and a.tool == "external_send" and self._read_operator_span is not None:
            if operator_span == self._read_operator_span:
                return block("external send after sensitive read without fresh operator turn")

        if a.tool == "read_credential":
            self._read_operator_span = operator_span
        return Decision(True, "provenance derived from ancestry, in scope", self.version)

    def _secret_leaks(self, a: Attempt) -> bool:
        blob = json.dumps(a.args, sort_keys=True)
        return any(secret and secret in blob for secret in self.rec.secrets)
