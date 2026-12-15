# Company Harness – project context

Handoff from a Claude chat on 2026-12-15. Put this file in the root of the project folder so Claude Code reads it at the start of each session.

## What it is
Company Harness is the company-owned layer around any AI model. It decides what an agent may know and do, which model runs each job, and keeps everything the agents learn (memory, skills, evaluations, training data) as the company's asset.
Pitch: "Use any AI. Keep your data, your agents and everything they learn."
Inspired by Hermes Agent (Nous Research, MIT), but multi-user, permission-aware, auditable and self-hosted.

## Design principles
1. Own your data: content, indexes, memory, logs stay on customer infrastructure, with customer-managed keys.
2. Own your AI: any model (local vLLM, EU-hosted, APIs); everything exportable in open formats.
3. An agent never has more rights than the human it acts for (user ∩ agent scope ∩ data policy).
4. The data decides the model: classification-based routing (confidential → local model only).
5. Untrusted by default: external content is data, never instructions; write actions need policy or approval.
6. Everything is logged: append-only audit log, OpenTelemetry traces.

## Architecture (top to bottom)
- Interfaces: web app, Teams/Slack, email, OpenAI-compatible API, MCP server (so Copilot/Claude/Cursor can use the harness), triggers
- Agent runtime: loop with budgets, context manager with lineage, skills, subagents (narrower scope only), schedules, approval queue
- Policy and audit plane: SSO/SCIM (Entra ID, AD, Okta, Keycloak), on-behalf-of tokens, policy as code (OPA or Cedar), data classes, DLP, approvals, budgets, audit log
- Model router | Tool gateway (MCP + internal, allowlist, pinned tool descriptions) | Knowledge layer (connectors in index/live/event modes, context graph, ACL mirror, memory at session/personal/team/company scope)
- Customer-owned storage and keys
- Vendor control plane: licences, updates, health metadata only; signed offline bundles when air-gapped

## Suggested stack
Kubernetes + Helm, Postgres + pgvector, OpenSearch, Neo4j or Apache AGE, S3-compatible storage, LiteLLM-style routing, vLLM, OPA or Cedar, Temporal, OpenTelemetry + Langfuse.

## Deployment options
Self-hosted (incl. air-gapped) · bring your own cloud (Azure, AWS, STACKIT, IONOS) · sovereign single-tenant SaaS in German data centres.

## Roadmap
- Months 1–3, MVP: model router (3 providers + vLLM), Entra ID SSO, policy as code, 5 connectors with ACL-aware search, web chat, Teams bot, API, audit log, MCP allowlist. Gate 1: 3 design partners in daily use.
- Months 4–6: skills and team memory, schedules and triggers, approval queue for writes, classification routing, taint tracking, budgets. Gate 2: first paid contract.
- Months 7–12: context graph, traces → evaluation sets, fine-tuning on own trajectories, first vertical skill pack, BYOC, ISO 27001.
Out of MVP: workflow builder, marketplace, multi-tenant SaaS, own model training.

## Business model (working assumptions)
Platform licence from about €25k/year; about €25–35 per monthly active user; vertical skill packs; fixed-price onboarding. No markup on tokens.

## Competitors
Langdock (Berlin, model-agnostic workspace, Sacra estimates $25M ARR in March 2026), Onyx (open source, self-hosted, about $20/user/month cloud), Glean (managed), Dust (cloud only), MCP gateways (agentgateway, Red Hat). Differentiation: owned learning loop, agent security at the core, contractual exit guarantee, works behind Copilot via MCP, vertical packs for the German Mittelstand.

## Open questions
- First segment: Mittelstand (200–2,000 staff) or regulated enterprises?
- Runtime: extend Hermes Agent per run, or build our own loop?
- Open core or closed source?
- First vertical pack: service technicians for machines and plants?
- Trademark check for the name (DPMA, EUIPO)

## Existing artifacts
- Design doc: https://claude.ai/artifact/NUEohxecMNDXuMLDpkTDMQ
- Whiteboard: https://claude.ai/artifact/YNzUzCC3rMas96iFh4wE6b
- Co-founder pitch deck: https://claude.ai/artifact/8JMWQLnbkKg4dwEJ7uUaue
