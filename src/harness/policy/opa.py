"""OPA adapter: evaluates policy/harness.rego via a running OPA server.

NOT exercised by the test suite (no OPA binary in the dev container). Run
`opa test policy/` and the conformance cases against it before relying on it.
"""
from __future__ import annotations

import json
import urllib.request

from .models import Decision, Effect, PolicyRequest


class OpaPolicyEngine:
    name = "opa"

    def __init__(self, url: str = "http://localhost:8181/v1/data/harness/decision", timeout: float = 2.0) -> None:
        self.url, self.timeout = url, timeout

    def evaluate(self, req: PolicyRequest) -> Decision:
        body = json.dumps({"input": req.to_input()}).encode()
        r = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=self.timeout) as resp:  # errors -> caller fails closed
            result = json.load(resp)["result"]
        return Decision(Effect(result["effect"]), tuple(result.get("reasons", [])), self.name)
