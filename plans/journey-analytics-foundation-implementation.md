# Journey Analytics Foundation — implementation plan

> **For agentic workers:** D1–D6 are **approved (owner, 2026-11-24)**. Implement phase-by-phase.
> Schema, detection-rule and UI changes outside an approved phase need a **separate review**.
> Prefer `superpowers:subagent-driven-development` or `executing-plans`.

**Goal:** Unify on-device journey track analytics (compute once, read many, versioned, lifecycle-
safe) without shipping Hard Cornering or new telemetry stores by default.

**Architecture:** [`journey-analytics-foundation.md`](journey-analytics-foundation.md) (binding).

**Tech stack:** Swift 6, GRDB, existing `TripReplay` / `JourneyAnalysis` / `DrivingDynamics` /
`TrackQuality`; XCTest + opt-in `DriveDataReplayTests` / `LongDrivePerformanceTests`; `task test` /
`task lint` / `task warnings`.

**Audits:**  
[`../audits/2026-11-24-ios-journey-analytics-foundation-audit.md`](../audits/2026-11-24-ios-journey-analytics-foundation-audit.md)  
[`../audits/2026-11-24-ios-hard-cornering-gps-audit.md`](../audits/2026-11-24-ios-hard-cornering-gps-audit.md)

**Global constraints**

- Offline-first, private by default; no analytics sync; no coordinates in logs (P5).  
- No recording-path imports of analytics.  
- **D3:** No GPS-only Hard Cornering / lateral G UI.  
- **D4:** No Core Motion yaw implementation here — separate plan later.  
- **D5:** Settle precompute is **background only**; must not block recording or Journey
  finalization; analytics failure must not affect journey source data.  
- **D2:** Default no new table; persistence only via architecture gate (full criteria in
  architecture §4.4).  
- **D6:** Analytics Phase 1 before Detail composition 008.  
- OBD/Core Motion: capability/provenance seams only — no over-engineering.  
- Do not add `carodo-ios/plans/`; update this handbook file’s status.  
- Stage only your paths; one finished outcome per commit; no AI attribution (P8).  
- Format/lint/warnings/tests per `carodo-ios/AGENTS.md` before claiming done.

**Review focus (cross-cutting)**

1. Behavioural parity: pace shares, stop counts, elevation terrain, dynamics confident counts.  
2. Main-thread: no new O(n) on MainActor; settle analytics never blocks finalize.  
3. Invalidation after trim / version bump.  
4. Ownership registry if any table appears (Phase 3 only, gated).  
5. Hard Cornering remains absent from UI and product specs.

---

## Status ledger

| Phase | Title | Depends | Status |
|---|---|---|---|
| 0 | Owner decisions + baseline benchmark | — | **DONE** (2026-11-24) |
| 1 | `JourneyAnalytics` core + Detail parity | D1 ✓, Phase 0 ✓ | **DONE** (2026-11-24) |
| 2 | Settle + narration; generation token | Phase 1 ✓, D5 ✓ | TODO |
| 3 | Persistence gate (optional schema) | Phase 2 + D2 architecture gate | TODO / likely SKIP |
| 4 | Docs landing + Hard Cornering citation | Phase 1+ | TODO |
| 5 | Motion cornering spike | D4 deferred | **OUT OF SCOPE** |

Status: TODO | IN PROGRESS | DONE | BLOCKED | SKIPPED | WAITING APPROVAL

---

## Phase 0 — Approval and baseline (no product code)

**Acceptance**

- [x] Owner answers D1–D6 (2026-11-24) — see Owner decisions below.  
- [x] Baseline cold-open cost written (Simulator, 2026-11-24) — see Phase 0 baseline.  
- [x] Composition plans 003–007 done (one `detailTrack` per open) — confirmed in
      [`journey-detail-composition-2026-11-24/README.md`](journey-detail-composition-2026-11-24/README.md).

**Steps**

- [x] Paste D1–D6 outcomes under “Owner decisions”.  
- [x] Update architecture doc with D2/D5 wording, persistence principles, extension policy,
      Cornering findings.  
- [x] Record `ANALYTICS_BASELINE|` figures in this file (Phase 0 baseline section).  
- [x] D1 approved — Phase 1 unblocked.

**Regression / perf**

- Baseline numbers become the Phase 1 comparison. No production code required to finish Phase 0.

### Phase 0 baseline (Simulator, 2026-11-24)

Host: iOS Simulator (`SIM_ID` from `.env`). Debug test build. Figures only (P5).

**Pulled trip** (`testJourneyDetailAnalyticsBaselineOfPulledDrives`, median of 5 runs after warm):

| Field | Value |
|---|---|
| Trip prefix | `10A8F867` |
| Fixes | 14 644 |
| Class | car |
| Unpack (`TrackCodec`) p50 | **37.1 ms** |
| `TripReplay.analysisRoute` p50 | **53.8 ms** |
| `JourneyDetailAnalysisBuilder` p50 | **60.2 ms** |
| `DrivingDynamics.analyse` p50 | **17.0 ms** |
| Sum (“fused-like”) p50 | **168.1 ms** |

`ANALYTICS_BASELINE|trip=10A8F867|fixes=14644|class=car|unpack_p50_ms=37.1|analysisRoute_p50_ms=53.8|detailAnalysis_p50_ms=60.2|dynamics_p50_ms=17.0|fused_like_p50_ms=168.1|runs=5|host=simulator`

**Synthetic ~3.5 h @ 1 Hz** (`LongDrivePerformanceTests`, `CARODO_PERF=1`):

| Step | ms |
|---|---|
| Read raw track (14 129 fixes) | 83.1 |
| Journey Detail load (track + analysis + sections) | **193.6** |
| Trim load | 194.7 |

Phase 1 compares the same commands/hosts. Device Release cold-open still needed before any D2
persistence claim → **PV-50** in `technical-debt.md`.

**Note for D2:** fused-like ~170 ms on a 14k-fix car drive (Simulator) does **not** by itself
justify a new table; gate still requires cross-journey aggregation, recompute, consistency,
lifecycle and DB growth.

### Phase 1 benchmark (same trip / harness, 2026-11-24)

**Simulator Debug** — trip `10A8F867`, 14 644 fixes, car, median of 5:

| Metric | Phase 0 | Phase 1 |
|---|---|---|
| Unpack | 37.1 ms | 36.1 ms |
| analysisRoute | 53.8 ms | 49.2 ms |
| detailAnalysis | 60.2 ms | 48.7 ms |
| dynamics | 17.0 ms | 19.5 ms |
| Stepped sum | 168.1 ms | **153.5 ms** |
| `JourneyAnalytics.analyse` | — | **136.3 ms** |

Synthetic LongDrive Detail load: Phase 0 **193.6 ms** → Phase 1 **175.8 ms** (Simulator).

**Device Debug** (TuanNgo iPhone, synthetic LongDrive only — SampleJournal is Debug-only, so
Release+device not run for this harness): Detail load **353.1 ms**, raw track read 156.2 ms.
Confirms Simulator understates cold path; still no D2 table without the full gate.

`ANALYTICS_BASELINE|phase=1|trip=10A8F867|fixes=14644|…|stepped_sum_p50_ms=153.5|journeyAnalytics_analyse_p50_ms=136.3|host=simulator`

---

## Phase 1 — Domain core + Journey Detail adapter

**Goal:** Shared `JourneyAnalytics` API + Result; Detail loaders call it; **same numbers** as
today. Independent O(n) passes (not one fused loop).

### Files

| Path | Responsibility |
|---|---|
| `Carodo/Core/Domain/Journey/JourneyAnalytics.swift` | `presentation` / `dynamicsOutcome` / `analyse` + `Result` + `Generation` + `rulesVersion` |
| `JourneyDetailAnalysisBuilder` | Façade → `detailAnalysis` |
| `JourneyDetailRouteLoader` / `JourneyDetailDynamicsLoader` | Call Domain API; keep after-paint dynamics |
| `CarodoTests/.../JourneyAnalyticsTests.swift` | Parity + skips |
| DriveData baseline harness | Kept; reports `phase=1` stepped + `analyse` |

### Tasks

- [x] **1.1–1.5** Domain API, wire Detail, parity tests (passenger / moto / bicycle / empty).  
- [x] **1.6** Format + unit tests (JourneyAnalytics, Dynamics VM, builders).  
- [x] **1.7** Benchmark vs Phase 0 (Simulator) + device Debug LongDrive (see Phase 1 report).

**Acceptance**

- [x] No UX/copy/schema change.  
- [x] Parity tests green.  
- [x] No new SQLite table; D2 still “no table” (Simulator ~154 ms stepped; device Detail ~353 ms Debug — still no persistence case without full D2 gate).  
- [x] Dynamics after first paint unchanged; skip/gate behaviour preserved.  

**Architecture finding (Phase 1):** Prefer several maintainable O(n) passes behind one Result over a
fused loop. KPI = wall time, unpack-once, parity — not pass count. Recorded in architecture §4.2.

**STOP for Phase 2:** Settle background precompute (D5), narration share, generation invalidation
tests. No Hard Cornering / schema / UI redesign.

---

## Phase 2 — Compute once beyond Detail

**Goal:** Settle log and narration use the same dynamics/elevation facts; generation invalidation
tested. Honour **D5**.

### Tasks

- [ ] **2.1** Settle: `DriveDiagnostics.logDrivingDynamics` (and fused analyse) via
      `JourneyAnalytics` so log numbers match Detail.  
- [ ] **2.2** After settle, enqueue analytics on a **background** queue (`LocalDataWork` /
      enrichment-adjacent). **Must not** await on the finalize / `TripWriter.complete` path.
      Store Result in session cache keyed by trip id for the next Detail open (same process).  
- [ ] **2.2b** Wrap settle analytics in isolation: catch/log failures; **never** mutate journey
      rows, packed track, or summary on analytics failure.  
- [ ] **2.3** `JourneyNarration` / `JourneyFacts` elevation: prefer analytics Result when available.  
- [ ] **2.4** Define `AnalyticsGeneration` (trip id + track identity +
      `JourneyAnalytics.rulesVersion` + relevant gap version). Drop cache on mismatch.  
- [ ] **2.5** Tests: trim invalidates cache; version bump invalidates; finalize succeeds when
      analytics throws (injected failure).  
- [ ] **2.6** Provinces: document or cheaply fix double `RouteCells.chain` as TD — do not fuse
      BoundaryIndex into Phase 2.  
- [ ] **2.7** Lint / warnings / tests; update handbook status.

**Acceptance**

- [ ] Settle dynamics log still carries `DrivingDynamics.rulesVersion`; values match Detail.  
- [ ] Finalize path has no await on analytics completion.  
- [ ] Injected analytics failure leaves journey source data intact.  
- [ ] Invalidation tests green.  
- [ ] EnrichmentScheduler / ProviderGate unchanged.  
- [ ] No analytics schema (D2 default).

**STOP:** No ReplayTimeline rewrite unless a tiny shared helper is risk-free.

---

## Phase 3 — Persistence gate (optional)

**Enter only if** a written architecture-gate memo answers **all** D2 criteria in
architecture §4.4 (cold-open, cross-journey aggregation, recomputation, consistency, lifecycle,
DB growth) **and** the owner approves a specific schema (P6). Cold-open alone is insufficient.

### Tasks (if entered)

- [ ] **3.1** Gate memo + exact columns (counts / peaks / version — no per-fix arrays).  
- [ ] **3.2** `DataOwnership.derived`; CASCADE; erase lists; tests.  
- [ ] **3.3** Writer after analyse; reader when version fresh.  
- [ ] **3.4** Lazy backfill budget (not launch-blocking).  
- [ ] **3.5** Exclude from CloudKit / `.carodo` / backend.  
- [ ] **3.6** Docs: `data-model.md`, architecture Derived insights.

**If gate fails closed**

- [ ] Mark Phase 3 **SKIPPED** with the memo; session cache remains the memo.

**Acceptance**

- [ ] Either SKIPPED with evidence, or table approved and ownership-tested with no sync.

---

## Phase 4 — Documentation landing

### Tasks

- [ ] **4.1** `carodo-ios/docs/architecture.md`: Derived insights describe `JourneyAnalytics`.  
- [ ] **4.2** Cornering Reference: cite 2026-11-24 audit; GPS-only rejected; reconsider
      conditions (gyro + battery + owner).  
- [ ] **4.3** `journey-detail.md` if load contract changes.  
- [ ] **4.4** ADR only if a table was approved or owner wants a numbered foundation ADR.  
- [ ] **4.5** Handbook status → built; `technical-debt.md` for device cold-open PV if only
      Simulator measured.  
- [ ] **4.6** Keep `audits/README.md` in sync.

**Acceptance**

- [ ] Repo docs match code; handbook does not claim shipped behaviour early.

---

## Phase 5 — Out of scope

| Item | When |
|---|---|
| Core Motion yaw spike + battery | Separate plan (D4) |
| Hard Cornering UI | Only Option B after spike |
| OBD channels in analytics | After telemetry readiness ingestion |
| ReplayTimeline consumes JourneyAnalytics stops | Optional DRY slice |
| Province single `RouteCells.chain` | Small follow-up |

---

## Regression suite (every phase that touches code)

| Suite | Command / focus |
|---|---|
| Unit | `JourneyAnalyticsTests`, `JourneyAnalysisTests`, `DrivingDynamicsTests`, Detail VM tests |
| Rules | Ownership / Architecture tests if schema |
| Format | `task lint` |
| Warnings | `task warnings` |
| Opt-in | `testDrivingDynamicsOfPulledDrives` after settle wire-up |
| Perf | Phase 0/1 baseline comparison |

---

## Owner decisions (approved 2026-11-24)

| # | Choice | Date |
|---|---|---|
| D1 Foundation direction | **Approved** | 2026-11-24 |
| D2 Persist table | **Default no**; architecture gate (full criteria) + approval before any schema | 2026-11-24 |
| D3 GPS Hard Cornering / lateral G UI | **No** | 2026-11-24 |
| D4 Motion yaw spike plan | **Deferred** (separate plan) | 2026-11-24 |
| D5 Precompute on settle | **Yes**, background only; no block finalize; failure isolated from journey data | 2026-11-24 |
| D6 Order vs Detail 008 | **Analytics Phase 1 first** | 2026-11-24 |

---

## Handoff notes for executors

1. Read architecture + this plan end-to-end before coding.  
2. Prefer extending `JourneyAnalysis` / `DrivingDynamics` over copying thresholds.  
3. If a task needs schema, stop and ask — do not “just add a table”.  
4. Hard Cornering offline scripts in `/tmp` are not product code; do not merge them.  
5. Vietnamese conversation with the owner is fine; every commit message and doc edit stays English.
