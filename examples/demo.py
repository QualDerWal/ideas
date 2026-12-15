"""Run: PYTHONPATH=src python examples/demo.py  (no network: uses a stub transport)"""
from harness.audit import InMemoryAuditLog
from harness.classification import DataClass as C
from harness.policy import (Action, AgentScope, DataPolicy, PolicyDecisionPoint, PolicyRequest,
                            PythonPolicyEngine, User)
from harness.router import CompletionRequest, Message, ModelRouter, NoEligibleProvider
from harness.router.providers import AnthropicProvider, MistralProvider, OpenAIProvider, VLLMProvider


def stub(url, headers, body, timeout):
    return {"content": [{"type": "text", "text": "ok"}]} if url.endswith("/messages") \
        else {"choices": [{"message": {"content": "ok"}}]}


audit = InMemoryAuditLog()
router = ModelRouter([AnthropicProvider("claude-x", transport=stub), OpenAIProvider("gpt-x", transport=stub),
                      MistralProvider("mistral-x", transport=stub), VLLMProvider("local-x", transport=stub)], audit)
pdp = PolicyDecisionPoint(PythonPolicyEngine(DataPolicy()), audit)

user = User("alice", ("crm.*",), C.CONFIDENTIAL)
agent = AgentScope("support", ("crm.read",), C.CONFIDENTIAL)
print(pdp.authorize(PolicyRequest(user, agent, Action("crm.read", data_class=C.CONFIDENTIAL))))
print(pdp.authorize(PolicyRequest(user, agent, Action("crm.update", is_write=True))))
for cls in (C.PUBLIC, C.CONFIDENTIAL):
    out = router.complete(CompletionRequest("alice", cls, (Message("user", "hi"),)))
    print(cls.name, "->", out.provider)
print("audit records:", len(audit.records()), "chain ok:", audit.verify())
