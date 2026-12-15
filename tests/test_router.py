import pytest

from conftest import FakeTransport, make_router, req
from harness.classification import DataClass
from harness.router import NoEligibleProvider
from harness.router.providers import VLLMProvider
from harness.router import ModelRouter


@pytest.mark.parametrize("cls", [DataClass.CONFIDENTIAL, DataClass.RESTRICTED])
def test_confidential_goes_only_to_local(audit, cls):
    t = FakeTransport()
    out = make_router(audit, t).complete(req(cls))
    assert out.provider == "vllm"
    assert all("vllm.local" in c for c in t.calls)


def test_confidential_refused_by_remote_when_local_down(audit):
    t = FakeTransport(fail=["vllm.local"])
    with pytest.raises(NoEligibleProvider) as e:
        make_router(audit, t).complete(req(DataClass.CONFIDENTIAL))
    assert e.value.decision.outcome == "error"
    assert not any("anthropic" in c or "openai" in c or "mistral" in c for c in t.calls)


def test_remote_providers_refuse_confidential_even_if_misconfigured(audit):
    """A bad order table must not leak: the provider's own ceiling still applies."""
    t = FakeTransport()
    bad = {DataClass.CONFIDENTIAL: ["anthropic", "openai", "mistral"]}
    r = make_router(audit, t)
    r.order = bad
    with pytest.raises(NoEligibleProvider) as e:
        r.complete(req(DataClass.CONFIDENTIAL))
    assert e.value.decision.outcome == "refused"
    assert set(e.value.decision.excluded) == {"anthropic", "openai", "mistral"}
    assert t.calls == []


def test_public_falls_back_in_order(audit):
    t = FakeTransport(fail=["anthropic", "openai"])
    out = make_router(audit, t).complete(req(DataClass.PUBLIC))
    assert out.provider == "mistral"
    rec = audit.records()[-1].event
    assert rec.kind == "route.decision" and rec.outcome == "routed"
    assert [a["provider"] for a in rec.data["attempts"]] == ["anthropic", "openai", "mistral"]


def test_decision_logged_without_prompt_content(audit):
    make_router(audit, FakeTransport()).complete(req(DataClass.CONFIDENTIAL))
    rec = audit.records()[-1].event
    assert rec.data["chosen"] == "vllm" and rec.data["data_class"] == "CONFIDENTIAL"
    assert "SECRET-TEXT" not in str(rec)
    assert audit.verify()


def test_refusal_is_logged(audit):
    r = ModelRouter([], audit)
    with pytest.raises(NoEligibleProvider):
        r.complete(req(DataClass.CONFIDENTIAL))
    assert audit.records()[-1].event.outcome == "refused"
