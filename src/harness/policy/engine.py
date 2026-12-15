"""Swappable policy engine interface plus a pure-Python reference engine.

The reference engine implements the SAME rules as policy/harness.rego so the
scaffold runs and tests without an OPA binary. `tests/test_policy.py` is the
conformance suite: run it against any engine you plug in.
"""
from __future__ import annotations

import fnmatch
from typing import Protocol

from ..audit import AuditEvent, AuditLog
from ..telemetry import span
from .models import DataPolicy, Decision, Effect, PolicyRequest


class PolicyEngine(Protocol):
    name: str

    def evaluate(self, req: PolicyRequest) -> Decision: ...


def match_any(patterns: tuple[str, ...] | list[str], name: str) -> bool:
    # fnmatchcase: '*' also crosses '.', same as glob.match(p, null, name) in Rego.
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def effective_rights(user_perms, agent_scope, candidates: list[str]) -> list[str]:
    """user ∩ agent scope, over a list of candidate action names (data policy applies per action)."""
    return [c for c in candidates if match_any(user_perms, c) and match_any(agent_scope, c)]


class PythonPolicyEngine:
    name = "python-reference"

    def __init__(self, data_policy: DataPolicy | None = None) -> None:
        self.data = data_policy or DataPolicy()

    def evaluate(self, req: PolicyRequest) -> Decision:
        a, u, ag, d = req.action, req.user, req.agent, self.data
        deny: list[str] = []
        # effective rights = user ∩ agent scope ∩ data policy; default deny
        if not match_any(u.permissions, a.name):
            deny.append(f"user lacks permission {a.name}")
        if ag is not None:
            if not match_any(ag.scope, a.name):
                deny.append(f"agent scope excludes {a.name}")
            if a.data_class > ag.max_data_class:
                deny.append(f"data class {a.data_class.name} above agent limit {ag.max_data_class.name}")
        if a.data_class > u.clearance:
            deny.append(f"data class {a.data_class.name} above user clearance {u.clearance.name}")
        if a.external and a.data_class > d.external_max_class:
            deny.append(f"data class {a.data_class.name} may not leave the company boundary")
        if deny:
            return Decision(Effect.DENY, tuple(deny), self.name)
        if not a.is_write:
            return Decision(Effect.ALLOW, ("read within effective rights",), self.name)
        # write actions: policy allow or approval; untrusted context always needs approval
        if req.tainted:
            return Decision(Effect.REQUIRE_APPROVAL, ("write with untrusted context",), self.name)
        if match_any(d.write_auto_allow, a.name) and a.data_class <= d.auto_allow_max_class:
            return Decision(Effect.ALLOW, ("write auto-allowed by data policy",), self.name)
        return Decision(Effect.REQUIRE_APPROVAL, ("write requires approval",), self.name)


class PolicyDecisionPoint:
    """Engine + audit: every decision is logged, including denials."""

    def __init__(self, engine: PolicyEngine, audit: AuditLog) -> None:
        self.engine, self.audit = engine, audit

    def authorize(self, req: PolicyRequest) -> Decision:
        with span("policy.authorize", action=req.action.name, user=req.user.id):
            try:
                decision = self.engine.evaluate(req)
            except Exception as exc:  # fail closed
                decision = Decision(Effect.DENY, (f"policy engine error: {type(exc).__name__}",), self.engine.name)
        self.audit.append(AuditEvent(
            kind="policy.decision", actor=req.user.id, agent=req.agent.agent_id if req.agent else None,
            outcome=decision.effect.value,
            data={"action": req.action.name, "is_write": req.action.is_write,
                  "data_class": req.action.data_class.name, "tainted": req.tainted,
                  "reasons": list(decision.reasons), "engine": decision.engine,
                  "request_id": req.request_id}))
        return decision
