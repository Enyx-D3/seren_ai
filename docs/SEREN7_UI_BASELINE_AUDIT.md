# WS-CP001 UI baseline audit
Source baseline: 18b38d36339361c0563e62e82c34e7c57cf9d466; prior successful run https://github.com/Enyx-D3/seren_ai/actions/runs/48024755154.
## Source-to-UI map (Git blob identities)
| Path | Blob SHA | UI role |
|---|---|---|
| reference/Seren_7_original.html | 7e4a4acb165f8e979bce285e98f18e78675c1a9d | Historical visual reference |
| app/index.html | c0c3136b8e69fda6aa10879cd07faf3b4079a832 | Sidebar, topbar, hero, composer, chat, right workspace |
| app/css/base.css | bae985ee3f81913708ce00de191e432e07a5d128 | Original dark/light tokens, shell and responsive rules |
| app/css/app.css | e1c32ed6ba3f0bdc3db2c12cabdd63ee42f4217c | Dialogs, status, model and accessibility styling |
| app/css/workspace.css | 1938c1750d3cc62cd70537a8cebe4bd349c5f006 | Scoped navy panel, responsive toolbar and split |
| app/js/main.mjs | 5661fa4413f5f5e59bf37561eae45c6aabeaf51a | Shell events, message rendering and existing result handoff |
| app/js/workspace.mjs | d11319625e9269ae4b741294072a29b3f3eff1b5 | Read-only evidence and document views, panel controls |
| app/js/orb.mjs | 0804ee7d1a5f4cc5a6e0737a7ef4d67187e10844 | Existing animated orb |
| app/js/store.mjs | 666541bd0929bff41305f04f3f80d1097cfec2ff | Existing local storage |
| app/js/deterministic-v1.mjs | 7db0c449dd388c6c30252bcdca99d0546cca8466 | Frozen summary/report engine |
| app/js/web-research.mjs | f7be4e042321db8c37b1d39738cdeb53e4facabd | Frozen research engine |
## Findings
Original shell tokens use dark near-black/purple with Fraunces display, Onest UI and DM Mono; workspace introduces navy/cyan palette with scoped variables. Original shell and orb should not be recolored wholesale. Workspace opens on completed results by default, manual toggle and auto-open preference exist. Desktop split starts above 1100px; smaller screens use modal overlay. Original 390px header overlap fixed in CP003.1. Existing document view supports reading/exact text; current web view shows excerpts and external links only. No new engine work needed for UI refinement.
## Evidence
CI now records actual dark shell, dark report, dark research, 320/390 mobile and light report screenshots plus layout JSON. Existing test covers nine viewport sizes, no model requests, source/report behavior, history, focus and override. Screenshot generation is not human visual acceptance. Current status PARTIAL: source audit recorded; new CI receipts and visual review pending. Full system audit (non-UI) and resource benchmarks deferred by owner direction.