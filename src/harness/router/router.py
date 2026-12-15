from __future__ import annotations

from ..audit import AuditEvent, AuditLog
from ..classification import DataClass
from ..telemetry import span
from .types import (Completion, CompletionRequest, NoEligibleProvider, Provider, ProviderError,
                    RouteDecision)

# Fallback order per data class (principle 4). Names refer to registered providers.
DEFAULT_ORDER: dict[DataClass, list[str]] = {
    DataClass.PUBLIC: ["anthropic", "openai", "mistral", "vllm"],
    DataClass.INTERNAL: ["mistral", "anthropic", "openai", "vllm"],
    DataClass.CONFIDENTIAL: ["vllm"],
    DataClass.RESTRICTED: ["vllm"],
}


class ModelRouter:
    """Picks a provider from the request's data class, then falls back in order.

    Two independent gates: the order table (what we prefer) and each provider's
    own `max_data_class` (what it may ever receive). A bad table entry therefore
    cannot send confidential data to a remote API. Failures never widen the set:
    if the local model is down, confidential requests fail closed.
    """

    def __init__(self, providers: list[Provider], audit: AuditLog,
                 order: dict[DataClass, list[str]] | None = None) -> None:
        self.providers = {p.name: p for p in providers}
        self.audit = audit
        self.order = order or DEFAULT_ORDER

    def plan(self, req: CompletionRequest) -> RouteDecision:
        names = self.order.get(req.data_class, [])
        d = RouteDecision(req.request_id, req.data_class, list(names))
        for n in names:
            p = self.providers.get(n)
            if p is None:
                d.excluded[n] = "not registered"
            elif p.max_data_class < req.data_class:
                d.excluded[n] = f"provider limited to {p.max_data_class.name} ({p.locality.value})"
        return d

    def complete(self, req: CompletionRequest) -> Completion:
        d = self.plan(req)
        eligible = [n for n in d.order if n not in d.excluded]
        with span("router.complete", data_class=req.data_class.name, user=req.user_id):
            try:
                if not eligible:
                    d.outcome = "refused"
                    raise NoEligibleProvider(d)
                for n in eligible:
                    try:
                        out = self.providers[n].complete(req)
                    except ProviderError as exc:
                        d.attempts.append({"provider": n, "result": f"error: {exc}"})
                        continue
                    d.attempts.append({"provider": n, "result": "ok"})
                    d.chosen, d.outcome = n, "routed"
                    return out
                d.outcome = "error"
                raise NoEligibleProvider(d)
            finally:
                self._log(req, d)

    def _log(self, req: CompletionRequest, d: RouteDecision) -> None:
        self.audit.append(AuditEvent(
            kind="route.decision", actor=req.user_id, agent=req.agent_id, outcome=d.outcome,
            data={**d.as_dict(), "prompt_chars": sum(len(m.content) for m in req.messages)}))
