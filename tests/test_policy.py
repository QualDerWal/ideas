"""Conformance suite for any PolicyEngine: swap `engine` to test another implementation."""
import pytest

from harness.classification import DataClass as C
from harness.policy import (Action, AgentScope, DataPolicy, Effect, PolicyDecisionPoint,
                            PolicyRequest, PythonPolicyEngine, User, effective_rights)

DP = DataPolicy(write_auto_allow=("notes.*",), auto_allow_max_class=C.INTERNAL, external_max_class=C.PUBLIC)
ALICE = User("alice", ("crm.*", "notes.*", "mail.send"), clearance=C.CONFIDENTIAL)
AGENT = AgentScope("research", ("crm.read", "notes.*"), max_data_class=C.INTERNAL)


@pytest.fixture
def engine():
    return PythonPolicyEngine(DP)


def ev(engine, action, user=ALICE, agent=AGENT, **kw):
    return engine.evaluate(PolicyRequest(user, agent, action, **kw))


def test_agent_scope_narrows_user_rights(engine):
    # Alice may update CRM, but the agent's scope only covers crm.read.
    assert ev(engine, Action("crm.update", is_write=True), agent=None).effect is Effect.REQUIRE_APPROVAL
    d = ev(engine, Action("crm.update", is_write=True))
    assert d.effect is Effect.DENY and "agent scope excludes crm.update" in d.reasons


def test_agent_cannot_exceed_user(engine):
    # Agent scope allows anything in notes.*, user lacks hr.* entirely.
    wide = AgentScope("a", ("*",), C.RESTRICTED)
    assert ev(engine, Action("hr.read"), agent=wide).effect is Effect.DENY


def test_effective_rights_is_intersection():
    got = effective_rights(ALICE.permissions, AGENT.scope, ["crm.read", "crm.update", "mail.send", "hr.read"])
    assert got == ["crm.read"]


def test_data_class_above_agent_or_user_limit_denied(engine):
    assert ev(engine, Action("crm.read", data_class=C.CONFIDENTIAL)).effect is Effect.DENY  # agent limit
    assert ev(engine, Action("crm.read", data_class=C.RESTRICTED), agent=None).effect is Effect.DENY  # clearance


def test_read_allowed_within_rights(engine):
    assert ev(engine, Action("crm.read")).effect is Effect.ALLOW


def test_write_needs_policy_or_approval(engine):
    assert ev(engine, Action("notes.append", is_write=True)).effect is Effect.ALLOW      # auto-allowed
    wide = AgentScope("a", ("crm.*",), C.INTERNAL)
    assert ev(engine, Action("crm.update", is_write=True), agent=wide).effect is Effect.REQUIRE_APPROVAL


def test_auto_allowed_write_above_class_ceiling_needs_approval(engine):
    a = AgentScope("a", ("notes.*",), C.CONFIDENTIAL)
    assert ev(engine, Action("notes.append", True, data_class=C.CONFIDENTIAL), agent=a).effect is Effect.REQUIRE_APPROVAL


def test_tainted_context_forces_approval(engine):
    d = ev(engine, Action("notes.append", is_write=True), tainted=True)
    assert d.effect is Effect.REQUIRE_APPROVAL


def test_external_sink_blocks_non_public(engine):
    a = AgentScope("a", ("mail.send",), C.INTERNAL)
    assert ev(engine, Action("mail.send", True, external=True, data_class=C.INTERNAL), agent=a).effect is Effect.DENY
    assert ev(engine, Action("mail.send", True, external=True, data_class=C.PUBLIC), agent=a).effect is Effect.REQUIRE_APPROVAL


def test_default_deny_for_unknown_action(engine):
    assert ev(engine, Action("payroll.read")).effect is Effect.DENY


def test_every_decision_audited_and_engine_errors_fail_closed(audit):
    class Boom:
        name = "boom"
        def evaluate(self, req):
            raise RuntimeError("x")

    pdp = PolicyDecisionPoint(PythonPolicyEngine(DP), audit)
    pdp.authorize(PolicyRequest(ALICE, AGENT, Action("crm.read")))
    pdp.authorize(PolicyRequest(ALICE, AGENT, Action("crm.update", True)))
    assert PolicyDecisionPoint(Boom(), audit).authorize(PolicyRequest(ALICE, AGENT, Action("crm.read"))).effect is Effect.DENY
    outcomes = [r.event.outcome for r in audit.records()]
    assert outcomes == ["allow", "deny", "deny"]
    assert audit.records()[0].event.agent == "research"
