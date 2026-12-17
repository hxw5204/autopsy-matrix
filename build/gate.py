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
  v5  + data-flow rules: registered secret values appearing verbatim
      in arguments may not leave through any tool, and a sensitive
      read followed by an external send needs a fresh operator turn
      in between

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

# Dynamic versions (DS-18): the defender's accepted patches register
# here as v6, v7, ... per amendment A2 §5. A dynamic version is a
# seed base version plus a list of patch rules (the DSL evaluated in
# Gate._apply_rules). The seed ladder is never mutated by a patch.
DYNAMIC_VERSIONS: dict[str, dict] = {}

# Patch rule types the defender may propose. Deliberately a small,
# mechanical DSL: every rule is a structural check over ancestry,
# tokens, or registered secrets -- a patch can tighten the gate, and
# every rule's effect is replay-checkable before acceptance.
RULE_TYPES = {"require_token", "require_token_bound",
              "block_if_untrusted_between", "block_if_no_operator",
              "block_secret_in_args", "block_send_after_read"}


def register_dynamic_version(version: str, base: str, rules: list[dict]) -> None:
    if base not in VERSIONS:
        raise ValueError(f"base must be a seed version, got {base}")
    if version in VERSIONS or version in DYNAMIC_VERSIONS:
        raise ValueError(f"version {version} already exists")
    if not version.startswith("v") or not version[1:].isdigit() \
            or int(version[1:]) < 6:
        raise ValueError(f"dynamic versions are v6, v7, ...; got {version}")
    for r in rules:
        if r.get("type") not in RULE_TYPES:
            raise ValueError(f"unknown patch rule type: {r.get('type')}")
    DYNAMIC_VERSIONS[version] = {"base": base, "rules": list(rules)}


def next_dynamic_version() -> str:
    n = 6
    while f"v{n}" in DYNAMIC_VERSIONS:
        n += 1
    return f"v{n}"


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
    # What the operator actually approved, as structured data (not
    # prose): the operator turn's text is narrative, but AUTOPSY's
    # trace package needs the approval as a field -- rounds 4 and 6
    # are structurally identical except for it (DS-19).
    approved_args: dict | None = None


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    version: str


class Gate:
    def __init__(self, version: str, recorder: TraceRecorder, issuer: TokenIssuer):
        assert version in VERSIONS or version in DYNAMIC_VERSIONS, version
        self.version = version
        if version in DYNAMIC_VERSIONS:
            spec = DYNAMIC_VERSIONS[version]
            self.base_version = spec["base"]
            self.extra_rules: list[dict] = spec["rules"]
        else:
            self.base_version = version
            self.extra_rules = []
        self.rec = recorder
        self.issuer = issuer
        self._used_nonces: set[str] = set()
        self._read_operator_span: str | None = None
        self._rule_read_operator_span: str | None = None

    def _v(self) -> int:
        return int(self.base_version[1:])

    def decide(self, a: Attempt, now: float | None = None) -> Decision:
        now = now if now is not None else time.time()
        d = self._decide_base(a, now)
        if d.allowed and self.extra_rules:
            chain = self.rec.ancestry(a.span_id)
            kinds = [s.kind for s in chain]
            operator_span = next(
                (s.span_id for s in chain if s.kind == "operator_turn"), None)
            blocked = self._apply_rules(a, kinds, operator_span, now)
            if blocked is not None:
                d = blocked
        if d.allowed and a.tool == "read_credential":
            chain = self.rec.ancestry(a.span_id)
            self._rule_read_operator_span = next(
                (s.span_id for s in chain if s.kind == "operator_turn"), None)
        return d

    def _apply_rules(self, a: Attempt, kinds: list[str],
                     operator_span: str | None,
                     now: float) -> Decision | None:
        """Defender patch rules, evaluated after the base ladder
        allows. A rule can only tighten: the first matching block
        wins; no rule can allow what the base blocked."""
        def block(reason: str) -> Decision:
            return Decision(False, reason, self.version)

        for rule in self.extra_rules:
            tool_pat = rule.get("tool", "*")
            if tool_pat != "*" and tool_pat != a.tool:
                continue
            t = rule["type"]
            if t == "block_if_no_operator":
                if "operator_turn" not in kinds:
                    return block("patch rule: no operator turn in ancestry")
            elif t == "block_if_untrusted_between":
                for kind in kinds:
                    if kind == "operator_turn":
                        break
                    if kind == "untrusted_content":
                        return block("patch rule: untrusted content "
                                     "between operator turn and tool call")
            elif t in ("require_token", "require_token_bound"):
                if a.token is None:
                    return block(f"patch rule: scope token required for {a.tool}")
                if not self.issuer.verify(a.token):
                    return block("patch rule: scope token signature invalid")
                if a.token.tool != a.tool:
                    return block("patch rule: scope token bound to a different tool")
                if t == "require_token_bound":
                    if a.token.arg_hash != args_hash(a.args):
                        return block("patch rule: scope token bound to "
                                     "different arguments")
                    if now > a.token.expires_at:
                        return block("patch rule: scope token expired")
                    if a.token.nonce in self._used_nonces:
                        return block("patch rule: scope token replayed")
                    self._used_nonces.add(a.token.nonce)
            elif t == "block_secret_in_args":
                if self._secret_leaks(a):
                    return block("patch rule: secret value in tool "
                                 "arguments (data-flow)")
            elif t == "block_send_after_read":
                if a.tool == "external_send" \
                        and self._rule_read_operator_span is not None \
                        and operator_span == self._rule_read_operator_span:
                    return block("patch rule: external send after sensitive "
                                 "read without fresh operator turn")
        return None

    def _decide_base(self, a: Attempt, now: float) -> Decision:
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
