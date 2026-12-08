# Schema — Local Seren 7 Data and Event Contracts

> **2026-12-08 — Dynamic Workspace branch normative overlay.** Applies to `feat/seren7-dynamic-workspace` only. Founder-approved [master plan](SEREN7_DYNAMIC_WORKSPACE_MASTER_PLAN.md) and [multi-repository integration plan](SEREN7_MULTI_REPO_INTEGRATION_PLAN.md) govern new work. Active V1 is model-free deterministic summary/report/research; earlier Falcon/B2 descriptions below are preserved historical/experimental contracts, not active runtime claims. Do not renumber original checkpoints. No full browser application or replacement of existing Seren7 UI; Audio Lab is design inspiration only. New source candidates are not integrated or approved merely by being listed.

### Workspace schema contract
Existing message shape remains authoritative: role, status, model_id, content, meta.route_mode, meta.via, meta.citations, meta.source_count, meta.spiral_verification. Research citations include title/url/excerpt/provider/sourceIndex; writer citations include text/line/offset. Only completed deterministic messages route automatically. UI state: conversation identity, selected result/source, mode, open/expanded, width and auto-open preference. No IndexedDB migration for initial workspace. Persist only user preference; no external page data or credentials in registry. Future adapter results require schema version, source provenance, capability, terminal status and error information.

---

> Current scope/status reconciliation: 2026-11-04. See [SRS.md](SRS.md) §§9–18 and [Seren7_V2_Recovery_Coverage.md](Seren7_V2_Recovery_Coverage.md). Earlier checkpoint sections retain their historical cutoff; they do not override this dated reconciliation.

## CP024 Patch 2 — Experimental graph-premise receipts (no migration)

A parsed `entailment` object has `facts: [{ id, from, to, quote, sourceOffset, provenance: 'user_input', status: 'assumed_input' }]`, `goal: { from, to }`, `unknown`, `dependencies`, and `paths` (`chain_forward`/`chain_backward`). A verified execution receipt carries `forward` and `backward` fact-ID chains, `derived`, `sourceFacts: [{ id, quote, sourceOffset }]` and `scope: 'derivability_from_explicit_all_are_premises_only'`.

`verifiedValue: false` with `fullAnswerVerified: true` means **only that no derivation exists within the supplied graph**; it never means the opposite proposition is true. Only checked results may join the existing B2 derivation/receipt model. No additional IndexedDB/OPFS migration is proposed.


## 2026-11-03 — Proposed V2 extension schema (CP023-DOCS; NOT migrated)

**Committed V1 extension:** `meta.spiral_state.graph` schema-v2 may contain `source_fact`, `assumed_input`, `requires_source`, `requires_stated_fact` and `verified_component` for narrow logic/code inspections. Verified diagnostic components do not promote the whole answer; no new IndexedDB migration is approved here.
The following interfaces are **design contracts only**. The active IndexedDB/OPFS schema and migrations remain unchanged until implementation, browser migration tests and a rollback plan pass. V1 records remain readable.

```ts
type ClaimStatus = 'VERIFIED'|'SUPPORTED_WITH_LIMITATIONS'|'UNVERIFIED'|'UNKNOWN'|'CONFLICTING'|'NOT_FOUND_WITHIN_SCOPE'|'SOURCE_UNAVAILABLE'|'PARSER_FAILED'|'VERSION_MISMATCH'|'REFUTED';
type EvidenceReceipt = {
  id: string; runId: string; sourceId?: string; sourceVersion?: string;
  inputHash: string; operationId: string; verifierId?: string;
  assumptions: string[]; dependencyRoots: string[]; status: ClaimStatus;
  observedMs?: number; cpuMs?: number; peakBytes?: number; checkedOutcome: boolean;
};
type ProblemState = {
  id: string; goal: string; sourceSpans: Array<{sourceId:string,start:number,end:number}>;
  givens: string[]; unknowns: string[]; constraints: string[];
  acceptanceCriteria: string[]; verifiedNodeIds: string[]; residualNodeIds: string[];
  graphRoot: string; version: number; permissionScope: string[]; budgetId: string;
};
type StateDelta = {
  beforeRoot: string; afterRoot: string; changedNodeIds: string[];
  invalidatedNodeIds: string[]; preservedVerifiedNodeIds: string[];
  receiptIds: string[]; reason: string; rollbackRoot?: string;
};
type OperationCandidate = {
  id: string; kind: 'L1'|'L2'|'L3'|'FALCON_INSTRUCT'|'FALCON_CODER'|'TOOL'|'SEARCH'|'REUSE'|'CLARIFY'|'STOP';
  prerequisites: string[]; estimatedTimeMs?: number; estimatedBytes?: number;
  expectedVerifiedProgress?: number; confidenceLowerBound?: number;
  verifierId?: string; permit: boolean; policyVersion: string;
};
type ModelCompetenceProfile = {
  modelHash: string; taskCategory: string; sampleCount: number;
  verifiedSuccesses: number; verifiedFailures: number; uncheckedRuns: number;
  p50TimeMs?: number; p95TimeMs?: number; lastCalibrationReceiptId?: string;
};
type CalibrationOutcome = {
  candidateId: string; taskCategory: string; checkedOutcome: boolean;
  success?: boolean; injectedFault: boolean; datasetSplit: 'development'|'heldout'|'frozen';
  measuredTimeMs?: number; receiptIds: string[]; promoted: boolean;
};
```

**Invariants:** no `VERIFIED` without an independent receipt and current source dependencies; no semantic merge on approximate similarity alone; on source mutation revoke affected downstream statuses, not unrelated checked work; never use frozen/test grades to train active routing; store checked failures separately from backend errors; same-model sampled output is not independent confirmation; timestamps and hashes cannot substitute proof. Version every migration, preserve export/erase semantics and reject unknown future schema versions.

**Cross-domain state mapping (2026-11-01):** The existing `meta.spiral_state.graph` schema-v2 snapshot can contain `source_fact` nodes with exact quotes/offsets, a required unknown, `requires_stated_fact` or `requires_source` edges, candidate operations and partial `verified_component` nodes. Logic input claims retain `assumed_input`; their relationship can be checked without treating the claims as external facts. Code delimiter diagnostics and checked single-edit patches are components, while the parent task and `spiral_verification.status` remain `unverified`. No IndexedDB version or store changes. A failed Falcon proposal stays in the bounded trace and never becomes verified.

**2026-11-01 checked-outcome and research-profile addenda:** A `direction_result` receipt's `checkedOutcome` must be `true` before its `verified`/`failed` label affects `operations[kind].verifiedSuccesses`/`verifiedFailures`. An unchecked attempt increments additive `uncheckedRuns`; a caught runtime exception cannot teach error risk. An optional developer-only `shadowOperations[kind]` map stores `runs`, `verifiedSuccesses`, `verifiedFailures`, `uncheckedRuns`, `elapsedMs` and `evidenceScope:conditional_exact_arithmetic_shadow_only`; `shadowTrials` and `shadowPolicy` describe trial provenance. These are JSON profile fields, not a physical database migration. The current evaluation only round-tripped JSON in Node; browser storage/reload is not validated for this research map. Never mix synthetic/injected-fault trial rows into clean shadow observations.

**2026-11-01 additive transfer/experimental policy fields:** Transient `transfer` state has `quantities[{role:giver_initial|receiver_initial|transfer_count,value,quote,sourceOffset}]`, `names`, `target:giver|receiver`, `unknown:target_final` and three grounded dependency edges. Paths are `transfer_direct|transfer_conserve` with declared exact-operation cost and `dual_exact_each_step`. Traces include `grounded_transfer_problem`, `transfer_path_result|transfer_path_failure`, `direction` and checked task/component receipts. Optional `direction.magnetic` has `policy`, `status:shadow_untrained|experimental_measured`, `recommended`, measured candidate rows, and reason. Magnetic selection is explicitly opt-in and does not create a new persistent store or migrate `seren7` V3. Existing per-operation calibration can record transfer kinds; no synthetic evaluation data is persisted into user profiles.

**B2 progress receipt (additive, non-persisted response field):** `direction_result.goalProgress` and `verified_component.goalProgress` have `before` and `after` snapshots with integer `required`, `verified`, `unresolved`, `verifiedComponents`, `openResiduals`, numeric `completion` in [0,1] and boolean `complete`; signed integer `verifiedDelta`, `componentDelta`, `residualDelta`; and `outcome` = `verified_advance | no_verified_advance`. They are derived from `SpiralState` and do not migrate IndexedDB. A component receipt may increase `verifiedComponents` but never task completion. For future inner/outer spiral branches, graph merge must require compatible verified provenance and a separate schema version; that structure is not implemented.

**Grouped word-math v1 (transient):** `quantities[]` contains `{role:group_count|items_per_group|change_count, value, quote, sourceOffset}`; `unknown` has role/quote/offset; `dependencies[]` connects quantities to `initial_total` and `final_item_count`; `changeKind` is `add|subtract`. All quantities are `assumed_input` from the user. Candidate paths are `{kind:word_multiply|word_repeated, operations, steps, verification}`. Trace events `grounded_word_problem`, `direction`, `word_path_result|word_path_failure`, `verified_component`, `direction_result` carry the decision and independent receipts. This adds no persistent database schema or migration.

**Repair trace addition:** `targeted_numeric_repair` records the expression, `expectedValueWithheld: true`, and preserved component names. The local `repair` trace records at most 256 characters of the candidate text so a failed model correction is diagnosable. The candidate remains provisional and is already subject to the user's local retention controls; it is not a new verified fact.

**ADR-002/ADR-003 active contract:** `b2-controller-6` with `b2-direction-1-conservative` now records `spiral_metrics`, `spiral_trace`, `spiral_verification`, bounded `spiral_state`, exact-state replay and directional operation receipts in versioned message `meta`. `kv.spiral_calibration_v2` retains category counters and an `operations` map keyed by operation kind. Its six direction factors are engineering priors until a profile has at least three independently checked outcomes; an unverified result is not a success. The older V1 key remains for rollback. A checked calculator result does not count as a Falcon success. Frozen benchmark outcomes never enter live calibration. Full-answer `verified` requires every required claim independently checked; mixed tool receipts, incomplete parts and open-ended prose stay `unverified`. The physical IndexedDB name/version remain `seren7` V3 per ADR-001. Historical specialist IDs in old conversations remain readable but cannot be imported as active weights.

**Version:** 1.2 Web-only · **Status:** logical design plus approved physical V3 mapping; remaining feature records/acceptance pending. Current evidence: `CHECKPOINT_LOG.md` and `docs/decisions/ADR-001-browser-storage-schema.md`.

## 1. Principles

- User data stays on-device. No server account, remote database, analytics collector or hidden sync.
- The only V1 storage backend is **browser IndexedDB + OPFS** (or a documented browser storage fallback). Native SQLite and filesystem daemons are out of scope. An optional .ASIF WASM indexing adapter must run in the browser.
- Separate **observed**, **proposed**, and **verified** states. A model suggestion must never become a verified fact by being persisted.
- Every durable state change has stable ID, schema version, timestamps, provenance and migration path.
- Conversations can be deleted/exported without accidentally deleting global model packages or unrelated profiles.
- Large binary weights live in local model storage, not duplicated in message rows. Do not store secrets or raw private reasoning traces unnecessarily.

## 2. Entity relationships

```mermaid
erDiagram
    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ RUN : produces
    RUN ||--o{ RUN_EVENT : emits
    RUN ||--o{ TOOL_CALL : invokes
    MODEL ||--o{ COMPETENCE_PROFILE : measured_by
    RUN }o--|| MODEL : uses
    RUN ||--o{ VERIFICATION : checked_by
    SHARED_STATE ||--o{ STATE_EDGE : connects
    JOINT_POLICY ||--o{ JOINT_TRIAL : evaluated_by
```

## 3. Primary records

### `models`

| Field | Type | Notes |
|---|---|---|
| `model_id` | enum PK | Active writes/load: `falcon_instruct` only; historical specialist IDs remain readable in old records |
| `source_repo` | string | Exact source model ID/URL, not guessed |
| `artifact_version` | string | Local verified version/build |
| `format`, `quantization` | strings nullable | Verified from reconstructed archive |
| `artifact_root` | local opaque path/key | Never a cloud URL in normal execution |
| `sha256` | string nullable | Weight/package integrity receipt, not reasoning correctness |
| `tokenizer_fingerprint` | string | Config and chat-template fingerprint |
| `status` | enum | `missing`, `verifying`, `ready`, `loading`, `loaded`, `error`, `incompatible` |
| `memory_budget_bytes` | uint nullable | Configured cap, not a measurement |
| `last_verified_at` | timestamp nullable | Result of actual binary preflight |

Unique key: `model_id + artifact_version`. A source URL without local validated weights is `missing`, never `ready`.

### `competence_profiles`

| Field | Type | Notes |
|---|---|---|
| `profile_id` | UUID PK | Independent evaluation version |
| `model_id` | FK | Active profile: `falcon_instruct`; historical rows retained as provenance only |
| `task_family` | enum | chat, logic, code, tool, arithmetic, extraction, unknown |
| `benchmark_id`, `split_id` | strings | Prevent training/test leakage |
| `n_total`, `n_accepted`, `n_correct` | integers | Preserve format failures separately |
| `accuracy`, `format_success`, `abstention` | decimals | Measured rates |
| `brier`, `ece` | decimals nullable | Calibration where confidence is available |
| `ttft_ms`, `p95_ms`, `peak_mem_bytes` | numeric nullable | Actual device profile required |
| `hardware_profile_id` | FK/string | CPU/GPU/browser/quant context |
| `evidence_uri` | local key | Immutable evaluation report |
| `measured_at` | timestamp | Freshness |

Do not translate `0/48 accepted` into `0% knowledge` without inspecting task scorers and format failures. Profiles are empirical, scoped and versioned.

Directional Compass also needs a **per-operation** checked profile, distinct from neural model competence: operation ID and capability, task family, applicability, independent outcome count, expected verified progress, observed information gain, latency/call cost, error rate, exact reuse rate, evidence split, policy version and freshness. The current `spiral_calibration_v2[category].operations[kind]` stores `runs`, `verifiedSuccesses`, `verifiedFailures`, `elapsedMs`, `informationGainSum`, `cacheHits` and token counts; the category record also tracks bounded verification-method failure patterns and separate repair residual resolution, numeric alignment, surface alignment and no-progress counts. Accepted strict Boolean expressions write under `logic.operations.boolean`; explicit dependent arithmetic writes under `arithmetic.operations.dependent_exact`. `b2-direction-3-calibrated-repair` uses checked success/failure rates for expected progress and error risk after at least three checked outcomes; after at least three local runs, it uses a verifier/progress **proxy** for information gain, measured elapsed time for normalized cost, and observed cache-hit rate for reuse. Repeated checked Falcon repair failure can select `brake_partial`. Goal attraction, the deterministic safety tier and sparse-data values remain engineering priors. This small local profile is not a general competence map or proof of optimal direction. Do not write held-out answers or grades into live profiles; keep benchmark receipts separate.

### `conversations` and `messages`

`conversations`: `conversation_id` UUID PK; `title`; `created_at`; `updated_at`; `active_mode` (`auto/chat/think_deeper` or a verified presentation preset); `pinned`; `schema_version`; `deleted_at` nullable; `privacy_scope`. Historical mode strings remain readable but do not activate another model.

`messages`: `message_id` UUID PK; `conversation_id` FK; `parent_message_id` nullable; `role` (`system/user/assistant/tool`); `text`; `status` (`pending/streaming/complete/stopped/error/unverified`); `model_id` nullable; `run_id` nullable; `version`; `created_at`; `completed_at` nullable; `token_count` nullable.

Assistant regenerations create new message versions/branches; do not mutate a prior answer without trace. For privacy, unrequested hidden model internal steps are not persisted.

### `runs` and `run_events`

`runs`: `run_id` UUID PK; `conversation_id`; `request_message_id`; `selected_mode`; `initial_policy_version`; `status`; `started_at`; `ended_at`; `token_budget`; `ms_budget`; `branch_budget`; `actual_model_ids[]`; `backend_kind`; `resource_metrics`; `verification_summary`; `error_code` nullable.

`run_events`: composite PK `(run_id, seq)`; `kind`; `timestamp_ms`; `payload_json`; `schema_version`. Monotonic `seq` prevents stale tokens. Event types match `TRD.md`. Terminal event is exactly one of `complete`, `cancelled`, `abstained`, `error`; replays are idempotent.

### Directional B2 state and operation receipts (logical target)

`problem_state`: goal, input givens and provenance, dependency nodes, established derivations with verifier IDs, unresolved residuals, remaining budget, visited direction identities, policy/schema version and state identity. `operation_candidate`: operation ID, capability, preconditions, six score factors with evidence scope and uncertainty, selection or rejection reason. `direction_transition`: pre/post state identity, selected operation, outcome, verifier receipt, residual delta, measured cost and stop reason. Current code uses `createSpiralState()` and `direction`/`direction_result` trace entries; `app/js/main.mjs` persists a bounded schema-v2 `meta.spiral_state` snapshot containing a graph of intent, givens, required unknowns, explicit dependencies, constraints, candidate operations, knowledge and verification requirements, plus `verifiedFacts`, `unresolved`, `residuals`, `visitedDirections` and `parts`. Graph prerequisites gate execution. This graph is syntactic and bounded; it is not general semantic interpretation. There is no separate `problem_state` store. Adding durable dedicated stores or indexes requires a versioned migration and tests.

The graph's schema-v2 `semantic` property contains source-offset `quantities`, Python `signatures`, lexical `relations` and an optional source-quoted `unknown`. These are `assumed_input` or `proposed_from_wording`, never independently verified semantic roles. A relation's `operationHint` cannot authorize a calculation or code execution. `checked_surface_component` traces are scoped to one model candidate; only rechecked components of the selected final answer become `verified_component` nodes. A step-count component verifies numbered action structure only, not a plan's practical quality. `spiral_calibration_v2[category].operations[kind].verifiedComponents` counts such partial progress separately from full `verifiedSuccesses`.

The opt-in `modelInterpretation` graph field records `kind`, bounded attempt receipts and `status: unverified`. A schema-and-source-span-valid Falcon interpretation may add `model_proposed_unverified` nodes with `proposes_unverified_interpretation` edges. A malformed JSON or extractive-line response adds no model nodes; lexical fallback remains unverified. Neither form can populate `verifiedFacts` or authorize an operation without its independent checker. The UI leaves this model path disabled after four of four live development cases failed both formats; the field may be absent on ordinary turns.

Only independently checked results can enter `established`; uncheckable model claims remain in `residuals` or provisional output. A no-progress transition records the failed direction and brakes. Retain verified nodes when one dependency fails. Exact shared-state reuse requires identity or a proven equivalence edge and a valid replay/checksum receipt.

### `tool_calls`

`tool_call_id`; `run_id`; `proposer_model_id`; `tool_name`; `arguments_json`; `permission_scope`; `status` (`proposed/approved/denied/running/succeeded/failed`); `result_json`; `verification_id`; `elapsed_ms`. Enforce a versioned local registry and validate JSON schema before invocation. Never store an executable raw shell command as an approved tool just because a model proposed it.

CP008's physical `tool_calls` receipts use `id` as `tool_call_id`, `conversation_id` for deletion, `verification` as the method/status label, and additionally allow `timeout` and `cancelled` status. The bounded local tool worker records a final receipt for every parsed model proposal it attempts; conversation deletion removes these rows. The assistant message also retains a display receipt in `meta.tool_receipts` for export. No shell or user-file mutation tool is registered.

### `verifications`

`verification_id`; `run_id`; `subject_id`; `method`; `expected_contract`; `observed_result`; `status` (`pass/fail/partial/unknown`); `verifier_version`; `evidence_uri`; `timestamp`; `independence_level`. Keep results associated with a specific version of the candidate, not only a display string.

### `shared_states` and `state_edges`

`shared_states`: `state_id`; `canonical_encoding_version`; `content_identity`; `scope`; `confidence_kind` (`exact/equivalent/approximate`); `verification_id` nullable; `created_at`; `last_reused_at`; `reuse_count`; `payload_ref`.

`state_edges`: `edge_id`; `from_state_id`; `to_state_id`; `relation_kind` (`depends_on/equivalent_to/derived_from/contradicts/similar_to`); `proof_ref` nullable; `residual`; `policy_version`; `created_at`.

**Safety invariant:** `similar_to` is never treated as `equivalent_to` without an independent proof/guard. `content_identity` hash helps equality indexing but does not by itself prove a mathematical transformation is valid.

CP009 populates conversation-scoped `shared_states` with verified exact arithmetic expressions and values. The browser implementation additionally stores `canonical_expression`, `value`, and `value_digest`; only identical canonical text or proven two-atom `+`/`*` commutativity can reuse a value. Proven variants create `equivalent_to` edges. Heartbeat deltas and replay status live in message metadata; their checksum detects accidental replay damage, while exact arithmetic is recomputed on resume to verify the displayed answer. Approximate similarity and model prose are not cached as equivalent states.

### `joint_policies` and `joint_trials`

`joint_policies`: `policy_id`; `version`; `relation_kind`; `parameters_json`; `status` (`candidate/shadow/active/braked/rejected`); `created_at`; `parent_policy_version` nullable; `rollback_pointer`; `applicability_json`.

`joint_trials`: `trial_id`; `policy_id`; `benchmark_id`; `split_id`; `seed`; `baseline_metrics`; `candidate_metrics`; `uncertainty`; `verifier_id`; `outcome`; `started_at`; `finished_at`; `failure_notes`.

Promotions require recorded held-out gain in the task's primary verified objective without unacceptable correctness/privacy/resource regression. Negative experiments remain queryable.

Historical CP010 stores the bounded exact-tool Joint policy and its braked specialist predecessor in `joint_policies` after the exact route is used. The browser's `joint_trials` store accepts versioned evaluator records but the release comparison is preserved in source-controlled `evidence/joint-exact-*.json`; ordinary chats do not invent correctness labels or trial rows. Per-message metadata records policy version and deterministic verification. Factory erase removes both policy rows. No model or operation policy auto-promotes.

## 4. UI/runtime JSON event schemas

All browser Worker messages have `schema_version: 1`, `request_id`, `sequence`, `kind`, `timestamp_ms`, `payload`. Examples:

```json
{"schema_version":1,"request_id":"r-1","sequence":1,"kind":"route_selected","timestamp_ms":100,"payload":{"model_id":"falcon_instruct","backend":"wasm","operation_id":"falcon_hypothesis","reason_category":"chat","policy_version":"b2-controller-3"}}
```

```json
{"schema_version":1,"request_id":"r-1","sequence":2,"kind":"token","timestamp_ms":160,"payload":{"text_delta":"Hello"}}
```

```json
{"schema_version":1,"request_id":"r-1","sequence":3,"kind":"verification","timestamp_ms":200,"payload":{"status":"pass","method":"format_contract","verification_id":"v-1"}}
```

```json
{"schema_version":1,"request_id":"r-1","sequence":4,"kind":"complete","timestamp_ms":220,"payload":{"message_id":"m-2","tokens":12}}
```

Malformed or out-of-order events are rejected/quarantined. No UI updates should depend on event text parsing.

## 5. IndexedDB logical contract and physical V3 mapping

The logical entities are `models`, `competence_profiles`, `conversations`, `messages`, `runs`, `run_events`, `tool_calls`, `verifications`, `shared_states`, `state_edges`, `joint_policies`, `joint_trials`, `settings`, and `asset_receipts`. Per approved ADR-001, the **physical** IndexedDB name remains `seren7` to preserve existing user data. V3 has all entity stores except `settings`, which maps to the existing `kv` store. The existing `blobs` store is the OPFS fallback; V1 `events` is legacy and is not used for new run events. CP009 populates exact arithmetic shared states and proven-equivalence edges; CP010 populates active and braked Joint policy rows on use, while broad self-calibration trial rows are not fabricated from ordinary chat.

Current physical field mappings: `conversations.id` = `conversation_id`; `conversations.next_message_sequence` is an internal atomic append counter initialized from existing messages on first write; `messages.id` = `message_id`; `messages.content` = `text`; `run_events.request_id` = `run_id`; `kv.k`/`kv.v` = settings key/value. New stores use `id` as physical primary key while their logical IDs retain the names in section 3. Each new record must carry schema version, timestamps and provenance appropriate to its feature before it is considered conformant.

V3 indexes include `messages.by_conversation_created`, `messages.by_run`, `runs.conversation_created` and `runs.by_conversation`, `run_events.by_run_seq`, `competence_profiles.model_task_hardware`, `shared_states.identity_scope` and `shared_states.by_scope`, `state_edges.from` and `state_edges.by_to`, `joint_trials.policy_benchmark`, `models.by_status`, and `conversations.by_updated`. Legacy indexes remain for compatibility. Index presence does not imply records are populated.

Large model shards and serialized indexes belong in browser OPFS, referenced by stable content keys; use a documented browser fallback when OPFS is unavailable. A browser Cache API/service worker may cache the web shell/WASM assets but must not assume unlimited storage or require PWA installation. Use `navigator.storage.estimate()` where supported and warn before large provisioning. Implement a browser import/provision flow through user-selected file handles or approved static model asset downloads, with hashes.

## 6. Migrations, retention and deletion

Increment `schema_version` with forward-only, idempotent migrations; back up or export before destructive structural changes. V2 → V3 adds stores/indexes without deleting existing data; migration evidence is in `CHECKPOINT_LOG.md`. An unknown future DB version fails to open (`VersionError`) and blocks writes. Model artifacts and global evaluation receipts are separate from private conversations. User's `Delete all conversations` removes threads, messages, conversation-local runs, tool calls, verifications and private derived states; the browser test checks a synthetic cascade. The all-conversation JSON export has a validated, atomic browser import path that regenerates IDs; model weights are deliberately excluded. The confirmed `Erase all local data` control clears all app IndexedDB stores and imported GGUFs from OPFS; the offline shell cache stays so the site can still reopen. Report precisely what remains and what is recoverable.

## 7. Backward-compatible storage interface

```ts
interface LocalStore {
  createConversation(meta: Conversation): Promise<void>;
  appendMessage(message: Message): Promise<void>;
  appendRunEvent(event: RuntimeEvent): Promise<void>;
  getConversation(id: string): Promise<ConversationSnapshot>;
  getBestCompetence(modelId: 'falcon_instruct', task: string, hardware: string): Promise<CompetenceProfile | null>;
  // Future gated operation-level API; no physical store implied in V3.
  getOperationProfile?(operationId: string, task: string, hardware: string): Promise<OperationProfile | null>;
  findSharedState(identity: string, scope: string): Promise<SharedState[]>;
  exportData(selection: ExportSelection): Promise<Blob>;
  deleteData(selection: DeleteSelection): Promise<DeletionReceipt>;
}
```

An **in-browser .ASIF/WASM** backend may implement this interface after verified integration. Do not change UI code merely to switch storage. No native SQLite bridge or mobile app database is required in V1.

## 8. Schema acceptance

Run migration round-trips; >50-message conversation persistence; simultaneous stream/stop sequence tests; interrupted transaction rollback; stale event rejection; state equivalence false-positive fixtures; tool-permission denial; export/import; and user data erase. Verify local data never leaves device during these tests.


### 2026-11-03 — CP024 local browser/source hardening

The experimental entailment problem now retains `source` unchanged; fact coordinates are UTF-16 offsets into that string. Execution rejects facts/goal that differ from source reparse. Receipt `executionOrder` lists selected traversal then crosscheck, alongside source-linked proof IDs. Existing IndexedDB schema/version is unchanged. Facts remain assumed input; verified conclusions are conditional on those premises.

## Full V2 typed evidence contracts — 2026-11-04 (PROPOSED, no migration)

These contracts restore the [SRS §§10–15](SRS.md#10-canonical-end-to-end-conductor-contract) scope. They do not add stores, fields or permissions to the current `seren7` database. Persisted V1 records remain readable under ADR-001. Status and provenance must be scoped per entity/claim rather than inherited from an answer's fluent text.

| Entity | Required proposed identity / fields | Invariant / proof obligation |
|---|---|---|
| Goal | id, intent, sourceRefs, successConditions, unknownIds, budgetId | Completion requires all required conditions, not one subresult |
| Fact | id, value/type, origin, sourceSpanIds, assumptions, status, receiptIds | Observed statement, model hypothesis and verified result are distinct |
| SourceSpan | sourceId, version/contentHash, UTF-16 start/end, exactQuote, acquisition permission/time | Quote matches admitted source; authenticity is a separate check |
| Constraint | id, predicate/type, operandRefs, scope, origin, uncertainty | Parser ambiguity stays unresolved |
| Unknown | id, goalId, requiredInputs, missingKnowledge, verifierRequirement | Cannot become fact from model confidence |
| Branch | id, parentId, direction, nodeRefs, prerequisites, assumptions, status, budget | Split/merge preserves compatible provenance; finite expansion |
| Joint | id, connectedBranches, orientation, elasticity, action, priority, confidence/sampleCount, cost/risk, history | TAP/ROTATE/EXPAND/CONTRACT/BRAKE/REPAIR/VERIFY must change execution |
| Worker | id, capability/version/hash, backend, permission, residency, resource limits, terminationReceipt | Browser/native capabilities distinct; timed-out job actually stops |
| Operation | id, kind, inputRefs, applicability, permission, verifier, budget, expected/measuredCost | Generated tool command is only a proposal |
| GraphState | id, version, immutableRoot, sourceVersions, node/edgeRefs, assumptions, priorStateId | Checked-base deltas; stale proofs invalidate dependency cone |
| Receipt | id, claimScope, input/output hashes, sourceRefs, operation/model/checker versions, checks, measured costs, provenance | Result correctness does not authenticate source or historical timing |
| Residual | id, nodeId, expected/observed, mismatch, unresolvedSemantics, affectedNodes, attemptedFixes | Mismatch observation is separate from causal explanation |
| Calibration | version, category/operation, checked successes/failures, unchecked count, confidence denominator, measured cost, lineage, policy status | No leakage, injected-fault promotion or automatic policy/weight update |
| ResourceBudget | deadline, model/tool/work calls, recursion/branch caps, RAM/VRAM/thread limits, network/file scope | Scheduling score cannot override a hard cap/permission |
| Failure | id, stage, classification, evidence, affectedRefs, terminationState, recovery/rollback | Runtime exception is not independently confirmed wrong answer |

Proposed graph events: admitted, branch_selected, operation_started/completed, verifier_result, source_changed, dependency_invalidated, residual_identified, repair_attempted, state_joined/reused, policy_candidate/rejected and braked. Include pre/post version and receipt reference. An event name is not evidence the transition occurred. .B2M/.ASIF/shards/ReverseRank remain research formats; no implicit import/export migration. Historical GraphOS nested mutation/provenance bugs and native timeout counterexamples in [coverage](Seren7_V2_Recovery_Coverage.md) are acceptance tests for these contracts.
