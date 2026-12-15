"""Policy input/output types. These serialise 1:1 to the JSON an OPA/Cedar engine sees."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from ..classification import DataClass


class Effect(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


@dataclass(frozen=True)
class User:
    id: str
    permissions: tuple[str, ...]          # glob patterns over action names, e.g. "crm.read"
    clearance: DataClass = DataClass.INTERNAL


@dataclass(frozen=True)
class AgentScope:
    agent_id: str
    scope: tuple[str, ...]                # glob patterns; can only narrow, never widen
    max_data_class: DataClass = DataClass.INTERNAL


@dataclass(frozen=True)
class Action:
    name: str                             # "<system>.<verb>", e.g. "crm.update_contact"
    is_write: bool = False
    external: bool = False                # leaves the company boundary (email out, public API)
    data_class: DataClass = DataClass.INTERNAL   # class of the data the action touches/carries


@dataclass(frozen=True)
class DataPolicy:
    """Company-wide rules, loaded as policy data (policy/data.json for OPA)."""
    write_auto_allow: tuple[str, ...] = ()        # write actions allowed without approval
    auto_allow_max_class: DataClass = DataClass.INTERNAL
    external_max_class: DataClass = DataClass.PUBLIC


@dataclass(frozen=True)
class PolicyRequest:
    user: User
    agent: AgentScope | None              # None = the human acting directly
    action: Action
    tainted: bool = False                 # context contains untrusted external content
    request_id: str | None = None

    def to_input(self) -> dict[str, Any]:
        """JSON document handed to the policy engine (the OPA `input`)."""
        return {
            "user": {"id": self.user.id, "permissions": list(self.user.permissions),
                     "clearance": int(self.user.clearance)},
            "agent": None if self.agent is None else {
                "id": self.agent.agent_id, "scope": list(self.agent.scope),
                "max_data_class": int(self.agent.max_data_class)},
            "action": {"name": self.action.name, "is_write": self.action.is_write,
                       "external": self.action.external, "data_class": int(self.action.data_class)},
            "tainted": self.tainted,
        }


@dataclass(frozen=True)
class Decision:
    effect: Effect
    reasons: tuple[str, ...] = field(default_factory=tuple)
    engine: str = ""
