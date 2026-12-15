"""HTTP adapters. The transport is injectable so tests never touch the network.

OpenAI, Mistral and vLLM share the OpenAI chat-completions wire format;
Anthropic uses the Messages API. Model names are placeholders: set them in config.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable

from ...classification import DataClass
from ..types import Completion, CompletionRequest, Locality, ProviderError

Transport = Callable[[str, dict[str, str], dict[str, Any], float], dict[str, Any]]


def urllib_transport(url: str, headers: dict[str, str], body: dict[str, Any], timeout: float) -> dict[str, Any]:
    r = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.load(resp)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise ProviderError(str(exc)) from exc


class _Base:
    name: str
    locality: Locality
    max_data_class: DataClass

    def __init__(self, model: str, base_url: str, api_key: str = "", *, name: str | None = None,
                 max_data_class: DataClass | None = None, transport: Transport = urllib_transport,
                 timeout: float = 30.0) -> None:
        self.model, self.base_url, self.api_key = model, base_url.rstrip("/"), api_key
        self.transport, self.timeout = transport, timeout
        if name:
            self.name = name
        if max_data_class is not None:
            self.max_data_class = max_data_class


class _OpenAICompatible(_Base):
    def complete(self, req: CompletionRequest) -> Completion:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        body = {"model": self.model, "max_tokens": req.max_tokens,
                "messages": [{"role": m.role, "content": m.content} for m in req.messages]}
        raw = self.transport(f"{self.base_url}/chat/completions", headers, body, self.timeout)
        try:
            text = raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"{self.name}: malformed response") from exc
        return Completion(text, self.name, self.model, raw)


class OpenAIProvider(_OpenAICompatible):
    name, locality, max_data_class = "openai", Locality.REMOTE, DataClass.INTERNAL

    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1", **kw: Any) -> None:
        super().__init__(model, base_url, **kw)


class MistralProvider(_OpenAICompatible):
    name, locality, max_data_class = "mistral", Locality.EU, DataClass.INTERNAL

    def __init__(self, model: str, base_url: str = "https://api.mistral.ai/v1", **kw: Any) -> None:
        super().__init__(model, base_url, **kw)


class VLLMProvider(_OpenAICompatible):
    """Local vLLM OpenAI-compatible server on customer infrastructure."""
    name, locality, max_data_class = "vllm", Locality.LOCAL, DataClass.RESTRICTED

    def __init__(self, model: str, base_url: str = "http://localhost:8000/v1", **kw: Any) -> None:
        super().__init__(model, base_url, **kw)


class AnthropicProvider(_Base):
    name, locality, max_data_class = "anthropic", Locality.REMOTE, DataClass.INTERNAL

    def __init__(self, model: str, base_url: str = "https://api.anthropic.com/v1", **kw: Any) -> None:
        super().__init__(model, base_url, **kw)

    def complete(self, req: CompletionRequest) -> Completion:
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        system = "\n".join(m.content for m in req.messages if m.role == "system")
        body: dict[str, Any] = {"model": self.model, "max_tokens": req.max_tokens,
                                "messages": [{"role": m.role, "content": m.content}
                                             for m in req.messages if m.role != "system"]}
        if system:
            body["system"] = system
        raw = self.transport(f"{self.base_url}/messages", headers, body, self.timeout)
        try:
            text = "".join(b["text"] for b in raw["content"] if b.get("type") == "text")
        except (KeyError, TypeError) as exc:
            raise ProviderError("anthropic: malformed response") from exc
        return Completion(text, self.name, self.model, raw)
