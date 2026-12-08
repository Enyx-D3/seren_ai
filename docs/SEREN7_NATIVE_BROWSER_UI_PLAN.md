# Seren7 Native Browser UI — NB checkpoint plan
Owner authorized implementation of the approved native browser UI on 2026-12-08. Retain left rail, no global brand header, existing chat/workspace/footer. The globe opens browser mode; mobile opens from Workspace > Web > Open browser. Existing source previews remain. UI-only phase: no network loading, iframe, browser backend, model or renderer changes.
- NB-CP001: integrated browser shell using navy/cyan tokens and a white source canvas.
- NB-CP002: tabs (up to 12, session-scoped), address input and explicit HTTPS validation.
- NB-CP003: local tab history, forward/back, refresh stored excerpt, session bookmarks and external original link. No claim that history or refresh controls navigate a native engine.
- NB-CP004: source evidence and provider panel, decorative orbit; engine-dependent controls disabled.
- NB-CP005: Browser/Intelligence/Research layout modes and return to chat.
- NB-CP006: Visual Director/Cameraman and bounded pan/zoom — deferred, not implemented.
- NB-CP007: browser QA, mobile entry, modal focus and theme. Actual Chromium local isolated suite passed 38/38 after correcting return-to-workspace mode; all 32 prior regression checks retained and six grouped browser checks added. Full application CI and live deployment remain mandatory.
No arbitrary webpage is rendered inside the web build. Only retrieved excerpts from current conversation are displayed. URLs never trigger automatic remote requests. Tab and bookmark state is in memory, reset per conversation. Renderer/engine integration is a later explicitly scoped phase. Native browser full product release not claimed.
