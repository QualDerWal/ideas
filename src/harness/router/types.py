from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol

from ..classification import DataClass


class Locality(str, Enum):
    LOCAL = "local"      # customer infrastructure (vLLM)
    EU = "eu"            # EU-hosted API
    REMOTE = "remote"    # other third-party API


@dataclass(frozen=True)
class Message:
    role: str
    content: str


@dataclass(frozen=True)
class CompletionRequest:
    user_id: str
    data_class: DataClass            # required: the caller/classifier must label the request
    messages: tuple[Message, ...]
    agent_id: str | None = None
    max_tokens: int = 1024
    request_id: str | None = None


@dataclass(frozen=True)
class Completion:
    text: str
    provider: str
    model: str
    raw: dict[str, Any] = field(default_factory=dict, repr=False)


class ProviderError(Exception):
    """Transient/upstream failure: the router may try the next eligible provider."""


class Provider(Protocol):
    name: str
    model: str
    locality: Locality
    max_data_class: DataClass        # highest class this provider may ever receive

    def complete(self, req: CompletionRequest) -> Completion: ...


@dataclass
class RouteDecision:
    """Everything needed to explain a routing choice. Contains no prompt content."""
    request_id: str | None
    data_class: DataClass
    order: list[str]                                   # configured fallback order for the class
    excluded: dict[str, str] = field(default_factory=dict)   # provider -> reason
    attempts: list[dict[str, str]] = field(default_factory=list)
    chosen: str | None = None
    outcome: str = "refused"                           # routed | refused | error

    def as_dict(self) -> dict[str, Any]:
        return {"request_id": self.request_id, "data_class": self.data_class.name,
                "order": self.order, "excluded": self.excluded, "attempts": self.attempts,
                "chosen": self.chosen, "outcome": self.outcome}


class NoEligibleProvider(Exception):
    def __init__(self, decision: RouteDecision) -> None:
        super().__init__(f"no eligible provider for {decision.data_class.name}: {decision.excluded}")
        self.decision = decision
