# Seren7 — Exa Search integration

## Canonical reference
Official Exa build-with-exa skill, v0.3.0, recovered from https://github.com/exa-labs/agent-skills/blob/main/skills/build-with-exa/SKILL.md (blob 9a217ae05af2998cf92065976f686fd982c52ecd), and references/search.md, http-requests.md, models-and-modes.md, prompting-and-patterns.md and common-mistakes.md. npm skills installation could not complete locally because registry DNS failed (EAI_AGAIN); source and references were read directly. Raw HTTPS is explicitly documented by the skill; use existing pinned aiohttp transport to preserve egress restrictions.

## Current use
The user-driven deterministic router calls POST https://api.exa.ai/search via server-side adapter, with the original query, pipeline objective, type lite (cost/latency requirement), numResults 8 (existing UI bound), and contents.highlights true. No other controls. No automatic fallback to paid search types or paid provider when Exa fails. Results map to source URLs, titles and supporting excerpts. Wikipedia remains explicitly labeled fallback. Fetch and Browse stay independent.

Exa Lite is cached retrieval, not proof of live article freshness. Original content must be independently checked by Fetch. A process-local cache holds at most 64 successful query results for 120 seconds; no disk cache. A process-local pilot cap permits 50 attempts per running instance, including failed calls. This is NOT a persistent monthly quota; restarts reset it. Configure the provider-side free plan and key budget in Exa dashboard; do not add a payment method or enable automatic top-up. A 401/402/403 provider refusal stops subsequent uncached calls in that process. Never log credentials or return them to frontend.

## Activation
Set EXA_API_KEY in Render service's Environment secrets and redeploy; do not commit or paste keys. Until configured, /api/research returns explicit 503 and Wikipedia fallback remains available. Legacy Brave only runs if independently configured and Exa is absent. No actual Exa request has been verified without a real credential.

## Future LLM tool use
Current local Falcon tool fabric is deliberately network-free. The deterministic router calls search directly; no LLM web_search tool is being registered now. If later explicitly enabled, require both query and objective and forward the model's objective unchanged; follow Exa's canonical tool schema. Add to that network-enabled model's system prompt: "Call web_search before answering unless you're certain the answer can't have changed since your training cutoff." Do not add that instruction to the current offline model without the actual tool and a privacy-policy update.

## Test gates
Local controlled component test 13/13, using reproduced URL validator and injected transport (not a live request). Verify exact source, Docker integrated regressions, and deployed no-key fallback. Full completion requires actual Exa provider acceptance after the owner's secret is configured.
