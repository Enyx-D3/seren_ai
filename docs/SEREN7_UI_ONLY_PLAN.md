# Seren7 UI-first phase — owner direction 2026-12-08
## Scope
Preserve existing Seren7 dark UI, original orb, typography, navigation, composer, history, light/system option and deterministic three modes. Audio Lab is design inspiration only. Dynamic right workspace is the only new shell surface. Do not build browser chrome. Freeze changes to research, writer, models, browser backend and external repository adapters until UI-first acceptance. Existing app behavior is the test fixture, not fake new engine data.
## Baseline and isolation
Last verified candidate 18b38d36339361c0563e62e82c34e7c57cf9d466, CI run 48024755154, deployed on GitHub Pages. CP004 candidate f1be3c5893ed1733c26a28273c2ddf0ed73a8042 failed restricted iframe rendering browser test, run 48025479033. Preserve it unchanged at archive/ws-cp004-research-candidate. Restore only CP004-touched runtime/test files from verified baseline in a forward commit (no reset, no force push). Cache version advances to v63. CP004 is DEFERRED/FAIL, not passed.
## UI checkpoint order (original numbering retained)
- WS-CP001 UI audit and baseline: source identity, UI module map, current behavior, theme/viewport snapshots, measurable layout and regression evidence. Non-UI architecture and engine performance audit remain deferred.
- WS-CP002 dark design system: scoped reusable tokens, spacing, typography, accessible states, polished workspace visual identity consistent with original shell. Review actual rendered snapshots before acceptance.
- WS-CP003 dynamic workspace: revalidate split, resize, expand, close, focus, mobile overlay, reduced motion, existing chat. CP003.1 prior viewport gate PASS; full CP003 acceptance follows CP002.
- WS-CP005 UI presentation only: document reading and exact text, evidence and existing export. No writer algorithm or progressive output changes.
- WS-CP006 UI interaction only: existing explicit modes, panel control, local view state. No new task classifier or engine router.
- WS-CP007 visual presentation only after prior gates: focus and bounded pan/zoom of already available content. No browser backend.
- WS-CP008 UI acceptance: visual comparison, physical device and accessibility review, regression and layout/performance receipts. Full system gate deferred.
- WS-CP009 UI candidate: tested deploy on working branch; not whole-product acceptance.
CP004 remains deferred until backend phase; the UI-only path is an owner scope change, not permission to mark skipped full CPs as passed. Do not advance a UI checkpoint until its own acceptance gates pass. Report full checkpoints separately from UI sub-gates.
## Acceptance
No engine changes beyond baseline restoration. Build and existing browser regression pass. Dark/light theme and actual UI screenshots for desktop, report/source workspace and 320/390 mobile. No external iframe requests in UI-only phase. Keep failures visible. All new snapshots use synthetic local test inputs; no real user data. CI uploads screenshot and layout receipts even if test fails. Manual visual review remains mandatory.

## CP002 selected reference
Owner prefers premium navy/cyan three-column structure. See [CP002 visual target](SEREN7_UI_CP002_VISUAL_TARGET.md). This is the authoritative UI design direction for the next implementation; preserve original home orb and real controls.
