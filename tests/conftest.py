import pytest

from harness.audit import InMemoryAuditLog
from harness.classification import DataClass
from harness.router import CompletionRequest, Message, ModelRouter
from harness.router.providers import AnthropicProvider, MistralProvider, OpenAIProvider, VLLMProvider


class FakeTransport:
    """Records calls; `fail` makes the named host raise ProviderError."""
    def __init__(self, fail=()):
        self.calls, self.fail = [], set(fail)

    def __call__(self, url, headers, body, timeout):
        from harness.router import ProviderError
        self.calls.append(url)
        if any(f in url for f in self.fail):
            raise ProviderError("down")
        if url.endswith("/messages"):
            return {"content": [{"type": "text", "text": "hi"}]}
        return {"choices": [{"message": {"content": "hi"}}]}


@pytest.fixture
def audit():
    return InMemoryAuditLog()


def make_router(audit, transport):
    kw = {"transport": transport}
    return ModelRouter([
        AnthropicProvider("m", **kw), OpenAIProvider("m", **kw),
        MistralProvider("m", **kw), VLLMProvider("m", base_url="http://vllm.local/v1", **kw),
    ], audit)


def req(cls, **kw):
    return CompletionRequest("alice", cls, (Message("user", "SECRET-TEXT"),), request_id="r1", **kw)
