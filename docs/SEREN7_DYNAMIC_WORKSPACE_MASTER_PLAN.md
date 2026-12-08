# Seren7 AI — Dynamic Workspace Integration Plan
Approved 2026-12-08. Preserve this plan across sessions.
Base: feat/v1-deterministic-research-writer. Implementation branch: feat/seren7-dynamic-workspace.
## Goal and guardrails
Keep existing Seren7 chat, sidebar, orb, model, research and deterministic writer. Dark navy premium style; Audio Lab is visual inspiration only, Genspark is workspace inspiration only. No full browser application, Electron, replacement dashboard, or public deployment/merge. Preserve existing light/system themes and offline local inference. Existing web research remains independent of browser rendering. No fake progress. Right panel closed by default, collapsible/resizable/expandable, responsive; automatic task routing with user override. Web preview with external-link fallback; do not circumvent embedding restrictions. Background browser only when needed and explicitly permitted; no new remote inference.
Palette: background #0D1420, workspace #111D2C, surface #233247, accent #67E8F9, text #E2EAF2. Subtle glass, smooth reduced-motion-aware transitions.
## Modules
| ID | Component | Priority |
|---|---|---|
| M01 | Application shell integration | P0 |
| M02 | Design system | P0 |
| M03 | Dynamic workspace | P0 |
| M04 | Source viewer | P0 |
| M05 | Web viewer | P0 |
| M06 | Document viewer | P0 |
| M07 | Workspace controller | P0 |
| M08 | Research activity | P1 |
| M09 | Background browser | P1 |
| M10 | Visual Director | P1 |
| M11 | Visual Cameraman | P1 |
| M12 | Boundary Lock | P1 |
| M13 | Data viewer | P2 |
| M14 | Presentation viewer | P2 |
| M15 | Audio viewer | P2 |
## Behavior
Normal chat: closed; research: sources/citations; show website: web viewer; report: live document; compare websites: source comparison; show evidence: highlight source; explain graph: graph view; close: full chat. User can disable automatic switching. No fabricated progress or data.
## Checkpoints (workspace namespace, do not renumber existing Seren7 checkpoints)
- WS-CP001: Audit existing frontend/backend/API/research and regression baseline.
- WS-CP002: Dark design system; preserve original UI.
- WS-CP003: Collapsible, resizable, responsive workspace.
- WS-CP004: Real research sources, citations, webpage preview and external fallback.
- WS-CP005: Live deterministic writer output.
- WS-CP006: Task-based switching and manual override.
- WS-CP007: Visual Director/Cameraman, smooth focus/zoom, boundary verification.
- WS-CP008: Functional, visual, performance, accessibility, privacy and regression verification.
- WS-CP009: Verified release candidate.
First target WS-CP001–006; later P1/P2 features. No MRS companion, B2D network, autonomous habit learning, full browser chrome or audio enhancement in first release.
## Acceptance
Develop → Run → Test → Identify failures → Fix → Retest → Promote only with evidence. No regression; chat retained while workspace changes; supported web preview and restricted-source fallback; real citations and writer output; actual status; responsive/mobile and keyboard; reduced motion; boundary lock; baseline performance comparison; permissioned access only. Record baseline, changes, test environment, exact commands/results, limitations and rollback. Never claim release from source inspection alone.

## 2026-12-08 pre-development gate
Owner requested all required plans updated first, multiple repositories anticipated, build recovery before further feature development. WS-CP000 (new prerequisite, no original WS renumbering): reconcile AGENTS/README and six canonical specs plus SRS, hosting, V1 product, traceability; register intake process; repair existing CI failure and obtain rerun evidence. See SEREN7_MULTI_REPO_INTEGRATION_PLAN.md. No unspecified repositories imported. Existing initial implementation remains a provisional candidate until regression passes.


## 2026-12-08 — Pages release policy correction
Owner requested a live GitHub Pages URL from the integration branch. Successful pushes on `feat/seren7-dynamic-workspace` now automatically deploy only after tests/build/Playwright/artifact gates pass; manual trigger also supported. No main merge or unrelated deployment authorized. GitHub repository metadata currently reports `has_pages: false`; repository admin must enable Settings → Pages → Source: GitHub Actions, and allow this branch in the `github-pages` environment if restricted. Default project URL expected: https://enyx-d3.github.io/seren_ai/ (not yet verified live). Deployment job prints actual URL to Actions summary. This supersedes prior manual-only Pages policy on this branch only. Never present an expected URL as verified deployment.


## UI-first scope directive (2026-12-08)
Owner requested UI only first. See [UI-only phase](SEREN7_UI_ONLY_PLAN.md) and [UI baseline audit](SEREN7_UI_BASELINE_AUDIT.md). Freeze research, writer, browser backend and external repo work. CP004 candidate archived, restore last verified UI baseline by forward commit. Preserve original checkpoint numbers and separately track scoped UI acceptance; no whole-product checkpoint promotion from UI-only results.


## Functional phase authorization — 2026-12-08
Owner approved existing premium UI and requested functional development. UI baseline 98f8a1ec2ded81aed302faaf088974d39c57fe0f verified in run 48043519025. Supersede UI-only freeze for research/writer/controller functional work; preserve visual appearance. Local test before source promotion; full app CI remains mandatory. See SEREN7_FUNCTIONAL_BASELINE.md. Reuse existing source, no imported unspecified repos or protected-branch merge. Native renderer and background browser are not enabled by this correction. Continue original WS checkpoints with explicit deferred gates; CP004.1 is first bounded research correction, not acceptance of all CP004 requirements.
