# B2 Spiral architecture traceability — 2026-11-01

> **2026-12-08 — Dynamic Workspace branch normative overlay.** Applies to `feat/seren7-dynamic-workspace` only. Founder-approved [master plan](SEREN7_DYNAMIC_WORKSPACE_MASTER_PLAN.md) and [multi-repository integration plan](SEREN7_MULTI_REPO_INTEGRATION_PLAN.md) govern new work. Active V1 is model-free deterministic summary/report/research; earlier Falcon/B2 descriptions below are preserved historical/experimental contracts, not active runtime claims. Do not renumber original checkpoints. No full browser application or replacement of existing Seren7 UI; Audio Lab is design inspiration only. New source candidates are not integrated or approved merely by being listed.

### Workspace traceability (separate namespace)
WS-R01 → main.mjs/index.html and browser deterministic V1 smoke; WS-R02 → workspace.css/workspace.mjs and interaction/viewport regression; WS-R03/04 → web-research.mjs + meta.citations and workspace URL/source tests; WS-R05 → deterministic-v1.mjs and document equivalence check; WS-R06 → integration plan/registry and adapter qualification; WS-R07 → Pages workflow and checkpoint receipts; WS-R08/09 → future visual controls and manual deployment gate. Initial code candidate is not production-qualified.

---

> Current scope/status reconciliation: 2026-11-04. See [SRS.md](SRS.md) §§9–18 and [Seren7_V2_Recovery_Coverage.md](Seren7_V2_Recovery_Coverage.md). Earlier checkpoint sections retain their historical cutoff; they do not override this dated reconciliation.

## CP024 Patch 2 — source → operation → test mapping (prepared, not merged)

| Requirement | Code slice | Executable test | State/limitation |
| --- | --- | --- | --- |
| Source-grounded multi-hop semantics | `app/js/b2-entailment.mjs:parseEntailmentProblem` | `tools/b2_entailment_selftest.mjs` premise spans/negative grammar | Opt-in strict `All A are B` only |
| Forward and reverse independent traversal | `executeEntailmentPath` | both proof arrays and backward agreement | Checked inference, not premise truth |
| B2 multi-path Compass and fallback | `b2-direction.mjs`, `spiral.mjs` | first-path injected fault/rotation, checked profile ranking | No general reasoning gain established |
| Default-off V1 compatibility | `b2-cross-domain.mjs`, `spiral.mjs` | `interpretCrossDomain` and `planSpiral` off-path assertions | Existing Falcon route untouched |
| Regression and deployment gate | `package.json` test script | `npm test`, browser test manual on host | CI/physical phone/release not yet evidenced |


## CP023-DOCS — 2026-11-03 V1-main versus V2 handoff traceability overlay

**Source revision correction:** `d2fd6bc` contains `app/js/b2-cross-domain.mjs`, the existing concise `docs/Seren 7 SRS.md`, browser/unseen/A-B evidence and more. Logic and syntax diagnostics are narrow working contracts; independent JS behavioral checking and successful Falcon-led whole repair remain missing.
**Audit baseline:** GitHub main `d2fd6bc`; review of `main.mjs`, `spiral.mjs`, `compass.mjs`, `joint.mjs`, `tool-runner.mjs`, `AGENTS.md`, ADR-002/003, package tests and SRS. The 2026-11-02 CP010–CP022 handoff is source history only until its unmerged code is supplied/committed and independently replayed. This status table must not overwrite the older historical ledger.

| Requirement | GitHub main source | Main status | V2 proof/remaining gate |
| --- | --- | --- | --- |
| B2 begins turn | `app/js/main.mjs`, `spiral.mjs` | bounded controller present | live Stage4 proof-carrying bus absent from main |
| Grounded semantic state | `b2-grounded-semantics.mjs`, `b2-problem-graph.mjs` | strict word/transfer plus narrow logic/JS delimiter | unseen code/planning natural-language translation |
| L1 exact math/Boolean | `exact-arithmetic.mjs`, `b2-boolean.mjs`, `b2-word-math.mjs` | independently tested narrow | matrix/extended operators and formal contracts |
| L2 GraphOS/matrix composition | `b2-dependent-arithmetic.mjs` | strict narrow graph; GraphOS main integration missing | CP015–CP022 replay + live app DAG |
| L3 Magnetic/elastic policy | `b2-magnetic.mjs`, `b2-direction.mjs`, `joint.mjs` | shadow/conservative; not general | measured unseen dynamic path improvement |
| Compass + reverse simulation | `compass.mjs`, `b2-direction.mjs` | conservative category/cost selection | true inverse branching and goal residual comparison |
| Flow Processor | `spiral.mjs`, `tool-runner.mjs` | bounded browser Worker | capability-aware concurrent model/tool resource routing |
| Falcon competence | `compass.mjs`, `b2-calibration-outcomes.mjs` | one Instruct; narrow checked outcomes | Coder verified GGUF and independent category profiles |
| R1 state reuse/version | `spiral.mjs`, `store.mjs` | exact scoped reuse | immutable cross-tool GraphOS, source invalidation |
| Cortex + residual repair | `spiral.mjs`, `b2-direction.mjs` | narrow independent numeric checks | full semantic/model-led repair; no false verification |
| V2 two-Falcon runtime | `app/js/main.mjs` names only Instruct | not implemented in main | real Chromium dual prototype is external handoff only |
| TinyLinux/code execution | `tool-runner.mjs` allowlisted Worker | no native sandbox in main | process-kill isolation, permissioned code lane |
| P4 semantic evaluation | `tools/b2_public_eval.mjs`, receipts | eight identical prior pairs, no comparative win | corrected intervention, human grades, frozen 31 set |
| UI/offline/mobile release | `app/js/main.mjs`, `orb.mjs`, `store.mjs` | desktop tests reported | physical phone, rotating orb, browser/load/energy gates |

**Promotion rule:** classify every row as IMPLEMENTED_IN_MAIN, EXPERIMENTAL_HANDOFF, PARTIAL, UNVERIFIED or BLOCKED; never claim Stage5 completion from checklist totals. Change source references only after comparing the exact latest Git revision and receipts.

**2026-11-01 executable cross-domain addendum:** `b2-cross-domain.mjs` and `spiral.mjs` now create source-quoted logic/code facts, a required unknown, dependencies, two eligible paths, a scored selection and checked execution. Existing `b2-word-math.mjs` supplies word math. In a local unseen fixture, 4/4 objective expected outcomes passed (three full math/logic outcomes and one partial code diagnostic); the same four ran in browser. A controlled first-path fault rotated logic from comparison to enumeration, and synthetic checked profiles changed a later choice in selftest. These are narrow effects, not a demonstrated broad Level 3 learned policy. A real Falcon code repair changed unrelated source and failed the single-edit verifier; no successful model-led repair or general same-Falcon A/B improvement is shown. Full executable-code verification, planning/conversation grading and mobile hardware acceptance remain open.

**Small A/B evidence added after the slice:** Same one Falcon Worker and settings, counterbalanced order, six locally authored prompts. A v1 logic scorer falsely failed a correct Falcon contradiction answer; raw v1 and failed first v2 rescoring remain preserved. Corrected v2 scores objective math/logic 1/3 Falcon-alone and 3/3 B2. Code is pending human review because Falcon's proposed correction and explanation conflict; planning/conversation output is identical between arms. These results establish only narrow deterministic system-level help, not general model-led reasoning gain.

**Subsequent evidence at fetched base `63c38a6` plus isolated working edits:** Bounded transfer/word path proofs and an opt-in measured `shadowOperations` profile now exist. A six-train/four-later locally authored trial initially favored higher-operation routes due timing noise; the retained negative result led to an operation-count cost floor. The corrected rerun retained the cheaper equal-correctness routes. This changes the experimental score but does not establish a cross-domain advantage. Independently checked mismatch failures now enter calibration, while unchecked runtime exceptions do not. Shadow profile browser persistence, Flow Processor, Level 3 broad composition, matrix operations and full Falcon-led repair are unproven. The historic audit baseline below is retained for provenance.

This audit compares the user's B2 master mission and earlier Bengali B2 description with the local repository at Git `ac9efbf` plus preserved uncommitted work. The pasted descriptions are **conceptual requirements**, not recovered binaries or proof of historical implementation. The Brain2 AI Miner exporter is unavailable in this session, so original R1/Heartbeat Delta, Joint Table, Flow Processor, Level 3 and B2CCP contracts cannot be independently recovered. Existing local code and receipts are the implementation evidence. The frozen 31-case confirmation fixture remains untouched.

| Component | Original requirement | Existing code | Current behavior and evidence | Status | Missing work |
|---|---|---|---|---|---|
| Goal and problem state | Explicit goal, givens, unknowns, constraints, acceptance and residual | `b2-problem-graph.mjs`, `b2-direction.mjs` | Bounded graph, exact literal/source hints, explicit dependencies; unit graph tests. New `measureGoalProgress` counts independently verified task results only. | Implemented but partially verified | Grounded semantic relationships, nonnumeric acceptance criteria and fresh behavioral tests |
| Inner/outer spiral and multidirectional search | Interconnected goal search and resource strategy, branching, rotation, merge, reverse | `spiral.mjs`, `b2-direction.mjs`, `joint.mjs` | One bounded forward controller with some candidate/repair paths; action names in Joint are not a general executable search geometry. | Proposed or missing | Bounded branch-state representation and actual transitions, compared with direct/static routes |
| Compass | Choose eligible path by goal progress, information, cost, error and reuse | `b2-direction.mjs`, `compass.mjs` | Choices affect exact/Falcon/repair/brake paths; scores begin as engineering priors. Calibration showed a narrow repair brake, not generalized benefit. | Implemented but partially verified | Measured goal-conditioned value, decision receipts, unseen cross-category improvement |
| Level 1 calculators | Exact, mathematical, Boolean, matrix operations with contracts | `spiral.mjs`, `b2-boolean.mjs`, `tool-runner.mjs` | Exact arithmetic and strict Boolean have independent checks; matrix unavailable. Development evaluation 7/23 Falcon versus 13/23 B2 objective, all gain deterministic. | Implemented but partially verified | Matrix contract/proof; precise applicability and cost comparison |
| Level 2 composition | Executable dependency/calculation graphs and shared work | `b2-problem-graph.mjs`, `b2-dependent-arithmetic.mjs`, `b2-word-math.mjs` | Explicit earlier-result arithmetic and a bounded per-group word-problem graph execute; general relation hints are not executable equations. | Implemented but partially verified | General semantic graph composition and equivalent-subgraph proof |
| Level 3 magnetic path selection | Adaptive composition with measured advantage | `b2-magnetic.mjs`, `b2-direction.mjs` | Opt-in, browser-compatible software scoring requires checked per-path profiles; synthetic profiles change a path choice on unseen arithmetic inputs. No real measured advantage or automatic production activation. | Experimental/shadow, not accepted | Real-world independent quality/cost win, full path composition, device regression |
| Flow Processor and B2CCP | Allocate browser-safe resources; prove compatible neural execution | `runtime-worker.mjs`, `spiral.mjs` | One pinned Falcon GGUF runs locally in browser CPU WebAssembly; B2CCP port absent. | Blocked by external dependency | Original contract/source and browser-compatible port/benchmark, if available |
| Falcon competence | Category, format, repair and cost profiles | `main.mjs`, `compass.mjs`, `spiral.mjs` | Persisted local operation counts; live structured JSON 0/4, one-word operation selection 0/4; no general measured profile. | Implemented but partially verified | Reliable independent category outcomes; leakage-safe calibration |
| Semantic interpretation | Grounded facts, relations, code contracts and operation impact | `b2-grounded-semantics.mjs`, `b2-structured-interpretation.mjs`, `b2-word-math.mjs`, `b2-transfer.mjs` | Strict per-group grammar selected checked operations on 4/4 local browser tasks; a new named-person transfer grammar passed 4/4 local Node examples and rejected 2 ambiguous/invalid inputs. Falcon interpretation still 0/4. | Implemented but partially verified | Wider language and code semantics, new browser regression, independent validation |
| Forward/reverse simulation | Compare bounded candidate paths before cost | `spiral.mjs` | Limited second candidate for explicit plan constraints; no general reverse deduction/oscillation. | Proposed or missing | Candidate-state simulation and independent quality/cost gate |
| R1 and Joint shared state | Verified identity/equivalence, reuse and recovery | `joint.mjs`, exact storage and tests | Scoped exact arithmetic reuse and corruption repair tested. Original broader contract unavailable. | Implemented but partially verified | Proven semantic equivalence and original contract audit |
| Residual-only repair | Keep verified work, target failed node, independently verify | `spiral.mjs`, `b2-direction.mjs` | Controlled word-path fault selected the alternative and retained checked work. New same-Falcon numeric repair probe 0/3 with expected answer withheld; explanation remained unverified. | Experimental or failed | Full independently checked Falcon-led repair on fresh task |
| Self-calibration | Persist measured outcomes and change later selection | `main.mjs`, `b2-direction.mjs` | Persisted failure profile changed one later repair to brake. No demonstrated quality gain. | Implemented but partially verified | Cost/accuracy gain on untouched tasks and policy comparison |
| Evaluation | Same Falcon alone/B2, objective and blind semantic outcomes | `tools/b2_complete_eval_v2.mjs`, evidence | Eight earlier semantic pairs identical rendered; v2 excludes identical pairs. Objective gain deterministic only; frozen confirmation unrun. | Implemented but partially verified | Discriminating semantic intervention, independent human grades, untouched confirmation |
| UI and browser runtime | Local one-model web app with truthful status | `main.mjs`, `app/index.html`, `runtime-worker.mjs` | Desktop/browser/offline smoke previously passed; physical-phone acceptance unavailable. | Implemented but partially verified | Mobile hardware acceptance and future B2 progress UI after validated behavior |

## Deviation and dependency order

The current system often follows a direct calculation or Falcon answer and check. The original destination-directed, multidirectional architecture is a research target, not an established capability. Its most consequential gaps are semantic interpretation, a measured goal-relative objective, executable alternative paths, and independently verified model-led repair. Implement these as bounded vertical slices: (1) progress receipts and strict acceptance, (2) grounded operation-changing semantic state, (3) candidate path comparison, (4) residual-only verified repair, (5) persisted calibration with unseen quality gains, (6) independent confirmation. Keep the direct path as the comparator and retain all failures.


### 2026-11-03 — CP024 local browser/source hardening

CP024 LOCAL_UNCOMMITTED / EXPERIMENTAL_ONLY at base `c41da5b`: `b2-entailment.mjs` → `b2_entailment_selftest.mjs` (330 independent graph/query checks, both routes; coordinates/tampering/rotation/default-off) → `browser_b2_entailment_smoke.mjs` (opt-in real chat, zero model calls, offline reload). Receipts: `evidence/cp024-browser-2026-11-03T16-49-47.994Z.json`, `evidence/cp024-source-span-regression-2026-11-03.json`. First harness-label timeout retained separately. General GraphOS and P1–P4 gates remain open.


## Complete restored requirement/source/code/test overlay — 2026-11-04

The [recovery coverage matrix](Seren7_V2_Recovery_Coverage.md) is the detailed current overlay: 20 mechanism rows, 10 cross-cutting decisions, all 20 original research topics, source line coordinates, artifact hashes, scoped status, code/tests, acceptance gaps and SRS sections. [Source manifest](Seren7_V2_Source_Manifest.md) pins local source and inspected ZIP members. This updates older “source unavailable” statements only for the exact locally found artifacts; final TinyLinux, official TRM, full CP022 repository and other originals remain unverified/unavailable.

Current source base is `c41da5b` plus preserved staged/unstaged CP024. Bounded contradiction/code diagnostics are ACTIVE_MAIN; CP024 is EXPERIMENTAL_LOCAL. External GraphOS/evidence-bus/Wllama3 bundle source is HISTORICAL_PROTOTYPE, not active main or newly tested integration. Broader semantic understanding, successful full Falcon-led repair and held-out calibration benefit remain partial/unverified. No historical failure or prior acceptance record below is superseded by a blanket completion claim.
