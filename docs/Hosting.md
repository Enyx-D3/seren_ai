# Static web hosting and local model setup

> **2026-12-08 — Dynamic Workspace branch normative overlay.** Applies to `feat/seren7-dynamic-workspace` only. Founder-approved [master plan](SEREN7_DYNAMIC_WORKSPACE_MASTER_PLAN.md) and [multi-repository integration plan](SEREN7_MULTI_REPO_INTEGRATION_PLAN.md) govern new work. Active V1 is model-free deterministic summary/report/research; earlier Falcon/B2 descriptions below are preserved historical/experimental contracts, not active runtime claims. Do not renumber original checkpoints. No full browser application or replacement of existing Seren7 UI; Audio Lab is design inspiration only. New source candidates are not integrated or approved merely by being listed.

### Workspace hosting and CI
GitHub Actions workflow .github/workflows/seren7-workspace-pages.yml: push on workspace branch runs deterministic tests, workspace tests, build, Playwright regression, uploads Pages artifact only after gates. Manual deployment requires Pages Source=GitHub Actions and environment branch permission. GitHub Pages is static, not Brave API hosting. No GGUF weights or credentials published. Test the exact artifact, preserve failed receipts, do not promote on a skipped gate. See checkpoint ledger for run status.

---

> Current scope/status reconciliation: 2026-11-04. See [SRS.md](SRS.md) §§9–18 and [Seren7_V2_Recovery_Coverage.md](Seren7_V2_Recovery_Coverage.md). Earlier checkpoint sections retain their historical cutoff; they do not override this dated reconciliation.

1. Run `npm ci` and `npm run build:web` from this repository for the model-free release. For **private local use**, `npm run build:web:local-models` checks the single active Instruct GGUF hash and copies that file into `models/parts/` inside a gitignored `dist/seren7-web-*` bundle. The GGUF is about 56 MiB and the bundle includes `MODEL_BUNDLE_NOTICE.txt`. Do not publish a model-included bundle without reviewing the Falcon model license and redistribution obligations.
2. Serve that directory through HTTPS, or `http://localhost` for local use. Set `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: credentialless` for browsers that support threaded WASM. Keep these headers on HTML, worker, and WASM responses. Static hosts may deliver files; there is no inference endpoint.
3. With the localhost development server or a private model-included bundle, the browser fetches the one Instruct model from the **same site** on first visit. It checks SHA-256 and GGUF metadata in the ingest Worker and stores the model locally. Progress is visible in Settings and beside the composer; Send enables after verification. Later visits use the browser copy, including offline revisits. If the site does not provide a model, Settings offers **Import GGUF files…**. The localhost server also offers **Import local verified files**. The standard `build:web` release remains model-free and requires manual import or a separately provided same-site model directory. Each browser profile has separate storage.
4. Wait for the page's offline shell to install, then revisit once with the network disabled. Model availability also depends on the browser retaining its local storage. Model weights are not service-worker cached; after first-use verification they live in browser storage. Settings offers conversation export/import, conversation deletion, model removal and a confirmed full local-data erase. Erase/removal suppresses automatic re-download on page reload; the user can explicitly retry Instruct preparation or import the GGUF manually.

The current verified path is Chromium CPU WebAssembly. WebGPU, physical mobile browsers, and the full CP011 release gate remain unverified. Read [CHECKPOINT_LOG.md](../CHECKPOINT_LOG.md) before claiming support on a device. The bundle has been smoke-tested at `/seren/` on localhost to check nested-path worker and service-worker URLs.

## Run the latest static bundle locally

```sh
npm ci
npm run build:web:local-models
PORT=8800 npm run serve:bundle -- dist/seren7-web-<new build suffix>
```

Replace the placeholder with the directory printed by the build command, then open `http://127.0.0.1:8800/`. This private bundle includes the one verified local Instruct GGUF. For the source app instead, run `npm run serve` and open `http://127.0.0.1:8799/`; if port 8799 is occupied, use the server already running there or choose another `PORT`.

## Vercel preview

Vercel receives a static bundle. Inference and browser data remain local. The build writes `vercel.json` into the bundle with COOP/COEP headers needed for threaded WASM and a no-cache service-worker script.

```sh
npm ci
npm run build:web
cd dist/seren7-web-<new build suffix>
vercel login  # if needed
vercel link   # select the intended existing project or create one
vercel project inspect --non-interactive
vercel deploy
```

Replace the placeholder with the newly printed directory. Confirm that `project inspect` names the intended owner and project. Choose **Other** if asked for a framework; the project root is the bundle directory containing `index.html` and `vercel.json`, and its output directory is `.` if asked. The resulting preview has no model weights: import the Instruct GGUF in Settings in that browser profile before chatting. Use `vercel deploy --prod` from the same linked directory only when you intend to replace production. Do not use `--prebuilt` with this bundle; that CLI option expects Vercel's `.vercel/output` format.

The one-model bundle may fit [Vercel's source upload limit](https://vercel.com/docs/limits) of 100 MB on Hobby and 1 GB on Pro, but check its actual size. Publishing the GGUF also requires a review of the exact [Falcon license terms](https://falconllm.tii.ae/falcon-terms-and-conditions.html). The model-free preview is the immediate deployment path while that review and the remaining acceptance gates are open. See [Vercel CLI deployment documentation](https://vercel.com/docs/cli/deploy) for account and project linking.


## Reconciliation boundary — 2026-11-04

This documentation-only update does not alter either deployment. Previously recorded Vercel/cloudflare receipts are historical at their deployment/source IDs. External `seren7-web-g4vDxS.zip` contains a research shell/GraphOS/evidence-bus/Wllama3 prototype; it is not authorization to deploy it or replace the local V1 runtime. One-Instruct auto-provision and verified browser storage remain the protected fallback. Model-included releases require exact artifact/license review, target verification, browser/offline acceptance and explicit owner deployment authorization. Consult [V2 lane/status matrix](SRS.md#9-restored-v2-master-scope-and-precedence-2026-11-04) before any future packaging change.


## 2026-12-08 — Pages release policy correction
Owner requested a live GitHub Pages URL from the integration branch. Successful pushes on `feat/seren7-dynamic-workspace` now automatically deploy only after tests/build/Playwright/artifact gates pass; manual trigger also supported. No main merge or unrelated deployment authorized. GitHub repository metadata currently reports `has_pages: false`; repository admin must enable Settings → Pages → Source: GitHub Actions, and allow this branch in the `github-pages` environment if restricted. Default project URL expected: https://enyx-d3.github.io/seren_ai/ (not yet verified live). Deployment job prints actual URL to Actions summary. This supersedes prior manual-only Pages policy on this branch only. Never present an expected URL as verified deployment.
