"""OpenTelemetry hooks. Works without opentelemetry installed (no-op)."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

try:  # optional dependency
    from opentelemetry import trace as _trace
except ImportError:  # pragma: no cover - exercised when otel is absent
    _trace = None


def _attrs(attrs: dict[str, Any]) -> dict[str, Any]:
    # OTel attributes must be primitives.
    return {k: (v if isinstance(v, (str, int, float, bool)) else str(v)) for k, v in attrs.items()}


@contextmanager
def span(name: str, **attrs: Any) -> Iterator[Any]:
    if _trace is None:
        yield None
        return
    with _trace.get_tracer("company-harness").start_as_current_span(name) as s:
        s.set_attributes(_attrs(attrs))
        yield s


def current_trace_id() -> str | None:
    if _trace is None:
        return None
    ctx = _trace.get_current_span().get_span_context()
    return format(ctx.trace_id, "032x") if ctx.is_valid else None


def record_event(name: str, **attrs: Any) -> None:
    if _trace is not None:
        _trace.get_current_span().add_event(name, _attrs(attrs))
