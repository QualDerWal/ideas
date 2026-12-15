# Company Harness – MVP scaffold (model router + policy + audit)

Project context lives in `CLAUDE.md`. This scaffold covers only the router, the policy layer and the audit log. Stdlib only; OpenTelemetry is optional (`pip install -e .[otel]`).

```
pip install -e .[dev] && pytest        # 21 tests
PYTHONPATH=src python examples/demo.py
```

## Layout
```
src/harness/
  classification.py   DataClass: PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED
  audit.py            AuditLog protocol (append-only, hash-chained); in-memory + JSONL
  telemetry.py        OTel span/event hooks, no-op if opentelemetry is absent
  policy/
    models.py         User, AgentScope, Action, DataPolicy, PolicyRequest -> Decision
    engine.py         PolicyEngine protocol, PythonPolicyEngine (reference), PolicyDecisionPoint (audits every decision, fails closed)
    opa.py            OPA adapter (HTTP) – untested here
  router/
    types.py          Provider protocol, CompletionRequest, RouteDecision
    router.py         ModelRouter: class -> ordered providers, fallback, decision log
    providers/        Anthropic, OpenAI, Mistral (EU) adapters + local vLLM; injectable transport
policy/harness.rego   Rego version of the same rules (+ data.json) – untested here
tests/                router, policy (doubles as engine conformance suite), audit
```

## How the principles map
- **Principle 4:** the caller labels each request with a `DataClass`. The router uses a per-class fallback order and a second gate, each provider's `max_data_class`. Remote APIs top out at INTERNAL, so confidential and restricted data reaches only vLLM. If vLLM is down the request fails closed and never falls back to a remote API.
- **Principle 3:** a policy request is allowed only if the user holds the permission, the agent scope covers it, and the data class is within user clearance, agent limit and company data policy. Default deny. Agent scope can only narrow.
- **Principle 5:** writes return `require_approval` unless the data policy auto-allows them. Tainted context (untrusted external content) always forces approval. Non-public data may not go to external sinks.
- **Principle 6:** `PolicyDecisionPoint` and `ModelRouter` both append to the same `AuditLog`, including denials and refusals. Events carry ids, classes, reasons, provider attempts and prompt size. They never carry prompt content. The trace id is attached when OTel is active.

## Decisions made
- **Rego/OPA over Cedar.** OPA is the more widely deployed and has a mature Kubernetes/Helm story. Rego handles data-driven rules such as the data policy in `data.json`. Cedar's analyzability is attractive, but I had no tooling for either here, so this is a judgement call. The engine sits behind `PolicyEngine`, and the Python reference engine and the Rego file implement the same rules. **The Rego file and OPA adapter were never run.** Run `opa test` and point `tests/test_policy.py` at `OpaPolicyEngine` before trusting them.
- Provider choice: Anthropic, OpenAI and Mistral (EU-hosted), plus local vLLM. Model names are placeholders.
- The classifier that labels requests is out of scope. The router requires a label and does not guess.

## Needs your input
1. **Which 3 API providers?** I assumed Anthropic, OpenAI and Mistral. Is Azure OpenAI in the EU or a STACKIT-hosted model a better fit for the Mittelstand?
2. **May INTERNAL data go to remote APIs?** Currently yes, to every provider. A stricter default would be EU-hosted or local only. Customers will want to configure this per class.
3. **Rego vs Cedar:** confirm, or ask me to switch.
4. **Who classifies?** Connector labels, a DLP/classifier model, or user-declared? Also, what happens when the class is unknown (today it is a required field)?
5. **Write auto-allow defaults:** empty today (every write needs approval). Which low-risk writes should be auto-allowed?
6. **Approval flow:** `require_approval` is only a decision here. The queue, approver rules and expiry are Months 4–6 and need a design.
7. **Audit storage:** the JSONL file is a stand-in. Do you want WORM/object-lock S3, Postgres, or both? Also decide retention, and how DSGVO erasure fits an append-only log (hashes and ids only, no personal content).
8. **Taint tracking** is a boolean flag supplied by the caller. Who sets it, and at what granularity?
9. Streaming, tool calls, token budgets and retries/timeouts per provider are not modelled yet.
