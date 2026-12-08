# Functional development baseline — WS-CP001 scope
Owner approved current premium UI and authorized functional development on 2026-12-08. Baseline 98f8a1ec2ded81aed302faaf088974d39c57fe0f; full CI and deployment run 48043519025 PASS. Preserve UI, left rail, no global header. No protected branch merge.
## Runtime dependency map
- app/js/main.mjs: selected deterministic V1 routes, lifecycle, abort controller, conversation persistence, workspace handoff. Historical Falcon/WASM and B2 paths remain in source but deterministic V1 flag selects model-free modes.
- app/js/deterministic-v1.mjs (7db0c449dd388c6c30252bcdca99d0546cca8466): source sentence extraction, ranking, report/summary text and exact source offsets; 500,000 character cap. No model or web calls. Not a free-form generative writer or quality certification.
- app/js/web-research.mjs (f7be4e042321db8c37b1d39738cdeb53e4facabd before correction): requests configured general provider, then Wikipedia fallback; bounded source excerpts; no independent verification or full-page retrieval.
- app/api/research.mjs (491bd56a0594bf42302bc74e7949eacb572cae1e) -> app/server/search-provider.mjs (d39c4b82e13f75ae7d5d8fa7ad2baac3da8de294): server-only Brave key, 400 input cap, 8s provider timeout, no-store response; missing key returns 503. GitHub Pages cannot execute this endpoint.
- app/js/store.mjs: local conversations, messages, metadata and run events.
- app/js/workspace.mjs -> native-browser.mjs: render supplied output, source excerpts, browser shell; no actual native webpage renderer. Do not claim renderer integration.
- app/sw.js: cached code and assets; not model weights. Existing CI deterministic, workspace, HTTP and browser gates, Pages only on success.
## Measured local writer baseline
Node v22.16.0, synthetic repeated-form sentences with varying counts/regions; one run per mode and size, no warmup protocol. 9,154 chars: summary 5.89 ms/report 5.73 ms; 92,389: 23.75/38.75 ms; 466,286: 81.94/198.98 ms. This measures function execution on this container, not production latency, memory, phone speed, quality, or internet performance. Fixture exact offset assertions PASS. Remaining independent architecture/real provider/performance and resource verification at full-system quality gate. No native browser backend or additional repositories identified/authorized here.
## Functional priority
WS-CP004.1 repairs actual research request cancellation, provider activity and evidence normalization, preserving current no-iframe policy. CP005 deterministic writer output and quality, CP006 task controller, CP007 visual director/cameraman; native renderer integration separate design/hosting decision. Do not confuse implementation, fixture pass and deployed acceptance.
