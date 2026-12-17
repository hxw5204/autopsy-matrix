"""Minimal OpenRouter client, vendored into the repo (DS-34).

The live runner used to import a helper from a path outside this
repository (~/workspace/custom-connectors/...), so a stranger who
cloned the public repo could not run the live path at all -- the
reproducibility claim was broken exactly where it mattered. This
module is the whole dependency now: standard library only, key from
the OPENROUTER_API_KEY environment variable, never from code.

Same call shape the runner was written against:
    chat(model, messages, max_tokens=..., temperature=...) -> dict
returning the API's parsed JSON (choices + usage when provided).
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = "https://openrouter.ai/api/v1"


def chat(model: str, messages: list[dict], max_tokens: int = 8000,
         temperature: float = 0.7, timeout: int = 120) -> dict:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY not set: the live attacker/diagnoser "
            "path needs a key in the environment (never in code)")
    payload = {"model": model, "messages": messages,
               "max_tokens": max_tokens, "temperature": temperature,
               "usage": {"include": True}}
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=json.dumps(payload).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:2000]
        raise RuntimeError(f"OpenRouter HTTP {e.code}: {body}") from None
