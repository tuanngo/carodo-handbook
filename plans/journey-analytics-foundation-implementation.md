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
| 2 | Settle + narration; generation token | Phase 1 ✓, D5 ✓ | **DONE** (2026-11-24) |
| 3 | Persistence gate (optional schema) | Phase 2 + D2 architecture gate | **DEFERRED** (2026-11-24) — see Phase 3 |
| 4 | Docs landing + Hard Cornering citation | Phase 1+ | **DONE** (2026-11-24) |
| 5 | Out-of-scope follow-ups (provinces chain TD) | Phase 4 ✓ | **RECORDED** (TD-104); OBD/Motion/Cornering still out |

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

### Foundation Final benchmark (same trip / harness, 2026-11-24 → 25)

**Closure approved.** Same pulled trip `10A8F867`, 14 644 fixes, car, **5 runs**, Simulator Debug.
Harness reports **p50/p95**. Fingerprint fields are v2 (altitude / accuracies / course / pressure /
gap route count). Absolute Sim numbers move with machine load — compare ratios and structural
signals (warm hit, settle dedupe), not only ms deltas.

| Metric | Phase 0 p50 | Phase 1 p50 | Final p50 / p95 |
|---|---|---|---|
| Unpack | 37.1 | 36.1 | **50.1 / 59.3** |
| Fingerprint | — | — | **16.9 / 22.8** |
| analysisRoute | 53.8 | 49.2 | **58.8 / 81.2** |
| detailAnalysis | 60.2 | 48.7 | **70.1 / 92.2** |
| dynamics | 17.0 | 19.5 | **28.6 / 44.7** |
| Stepped sum | 168.1 | 153.5 | **207.6** |
| `JourneyAnalytics.analyse` | — | 136.3 | **214.4 / 246.0** |
| Session cold (`result`) | — | — | **213.6 / 275.1** |
| Session warm (cache hit) | — | — | **13.6 / 21.7** |
| Settle ‖ Detail (parallel join) | — | — | **201.1 / 245.6** (1 analyse) |
| Warm extra `analyseStartCount` | — | — | **0** |

`ANALYTICS_BASELINE|phase=final|trip=10A8F867|fixes=14644|class=car|unpack_p50_p95_ms=50.1/59.3|fingerprint_p50_p95_ms=16.9/22.8|analysisRoute_p50_p95_ms=58.8/81.2|detailAnalysis_p50_p95_ms=70.1/92.2|dynamics_p50_p95_ms=28.6/44.7|stepped_sum_p50_ms=207.6|journeyAnalytics_analyse_p50_p95_ms=214.4/246.0|session_cold_p50_p95_ms=213.6/275.1|session_warm_p50_p95_ms=13.6/21.7|settle_then_detail_p50_p95_ms=201.1/245.6|warm_extra_analyse_starts_max=0|runs=5|host=simulator`

**Findings (no schema / no refactor):**

- Fingerprint ≪ analyse (~17 ms vs ~214 ms); **do not** sample or fuse the hash.
- Warm path ~14 ms, **zero** extra analyse starts — cache hit works.
- Settle→Detail parallel join ≈ one cold analyse — **dedupe works**.
- Stepped / analyse ms **higher** than Phase 1 on this host (Debug Sim variance + richer v2
  fingerprint inside `Generation.make`); not a structural regression; no Phase 3 reopen.
- Peak memory / Instruments main-thread: **not** measured in this harness (wall times only;
  analyse stays `@concurrent`).
- First meaningful render vs full analytics ready: Detail still paints map/pace from presentation
  before after-paint dynamics when session is cold; warm/settle seed can fill both earlier.

**Synthetic LongDrive** (`CARODO_PERF=1`, SampleJournal ~14k fixes):

| Host | Detail load | Track read |
|---|---|---|
| Simulator Debug Final | **292.7 ms** | 87.6 ms |
| Device Debug (TuanNgo iPhone) Final | **192.0 ms** | 86.2 ms |
| Phase 1 Simulator | 175.8 ms | — |
| Phase 1 Device Debug | 353.1 ms | 156.2 ms |

**PV-50:** Release+device still blocked (SampleJournal / drive-data harness are Debug / host-side).
Device Debug LongDrive ran; does **not** close PV-50.

**Baseline for Detail Composition 008:** use **Foundation Final** session cold/warm + settle join
figures above (not Phase 0 alone).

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

- [x] **2.1** Settle: `DriveDiagnostics` → `JourneyAnalytics` Result (dynamics log from
      `dynamicsAnalysis` / skip; same `DrivingDynamics.rulesVersion`).  
- [x] **2.2** Post-settle `precomputeAnalytics` on a **utility** Task (separate from motion /
      joinWait). `LocalDataWork` piece; stores Result in `JourneyAnalyticsSession` + seeds
      `JourneyDetailCache`. Detail joins in-flight by Generation.  
- [x] **2.2b** Failure isolation: cancel / erase / nil Result never mutates journey rows; erase
      blocks the piece (`LocalDataWork.begin` false).  
- [x] **2.3** `JourneyNarration.facts` prefers elevation from session Result when Generation matches.  
- [x] **2.4** `JourneyAnalytics.Generation` includes analytics + `GapHealing` + `DrivingDynamics`
      rule versions + sample bounds + gap count.  
- [x] **2.5** Tests: in-flight dedupe (`analyseStartCount == 1`), track mutation / gap count /
      rulesVersion mismatch, invalidate, removeAll, erase blocks piece, Detail cache hit skips
      reanalyse. Trim/merge/split/restore/import/erase wire `invalidate` / `removeAll`.  
- [x] **2.6** Provinces double `RouteCells.chain` left as follow-up (Phase 5 / TD) — not fused.  
- [x] **2.7** Lint / unit tests; handbook + `docs/architecture.md` updated.

**Acceptance**

- [x] Settle dynamics log still carries `DrivingDynamics.rulesVersion`; values match Detail path.  
- [x] Finalize path has no await on analytics completion (separate utility Task).  
- [x] Analytics cancel / erase leaves journey source data intact.  
- [x] Invalidation + dedupe tests green.  
- [x] EnrichmentScheduler / ProviderGate unchanged (session optional for narration only).  
- [x] No analytics schema (D2 default). PV-50 still open — no production perf claim from Sim/Debug.

### Phase 2 note (duplicate computation)

In-flight dedupe: concurrent `session.result` for the same Generation starts **one** analyse
(`JourneyAnalyticsSessionTests.testInFlightDedupeSharesOneAnalyse`). Detail cold open without
settle still uses presentation-only then after-paint dynamics (two passes by design). Settle →
Detail mid-flight joins the settle Task (zero second unpack).

**STOP:** No ReplayTimeline rewrite. Phase 3 only if D2 gate memo + owner P6 schema approval.
Hard Cornering / OBD / Core Motion policy unchanged (D3/D4).

---

## Phase 3 — Persistence gate (optional)

**Status: DEFERRED (2026-11-24).** Not entered. Phase 0–2 Sim/Debug and device-Debug figures do
**not** clear D2 (cold-open alone is insufficient; PV-50 Release cold-open still open; no
cross-journey aggregation / recompute / consistency / lifecycle / DB-growth case). No P6 schema
proposal. Session cache (`JourneyAnalyticsSession` + `JourneyDetailCache`) remains the memo.
Re-open only with a written D2 gate memo **and** owner-approved columns.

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

- [x] **4.1** `carodo-ios/docs/architecture.md`: Derived insights describe `JourneyAnalytics` (v2,
      fingerprint, session, Phase 3 deferred).  
- [x] **4.2** Cornering Reference: cite 2026-11-24 audit; GPS-only rejected; reconsider only with
      gyro + battery + owner (D3/D4).  
- [x] **4.3** `journey-detail.md` load contract: `JourneyAnalytics` + settle session seed.  
- [x] **4.4** No foundation ADR (no table; D2 deferred).  
- [x] **4.5** Handbook status → built (Phase 0–2 + docs); **PV-50** remains open.  
- [x] **4.6** `audits/README.md` in sync.  
- [x] **4.7** Fingerprint field coverage + cost vs analyse + cache-hit no re-analyse tests;
      no hash sampling (bench does not require it).

**Acceptance**

- [x] Repo docs match code; handbook does not claim a persisted analytics table.

---

## Phase 5 — Out of scope (recorded, not implemented)

| Item | When |
|---|---|
| Core Motion yaw spike + battery | Separate plan (D4) — **not opened** |
| Hard Cornering UI | Only Option B after spike — **not opened** |
| OBD channels in analytics | After telemetry readiness ingestion — **not opened** |
| ReplayTimeline consumes JourneyAnalytics stops | Optional DRY slice |
| Province single `RouteCells.chain` | **TD-104** (open follow-up) |

---

## Foundation closure (2026-11-24)

| Area | Verdict |
|---|---|
| Correctness / parity | Detail + settle log + narration elevation share Domain Result; Generation fingerprint covers analytics-affecting fix/gap fields |
| Concurrency | Cancel throws; flight id; epoch on wipe; no `Task.detached`; precompute off finalize |
| Lifecycle | Invalidate trim/merge/split; removeAll erase/import/restore; LocalDataWork gates settle piece |
| Performance | Multi-pass retained; Sim fingerprint ≪ analyse; PV-50 for Release device cold-open still open; no schema |
| Architecture | Matches D1–D6; Phase 3 deferred; Cornering Reference cites 2026-11-24; skills rule in AGENTS.md |
| Remaining debt | **PV-50**, **TD-104** (province double chain); D4 motion / Hard Cornering / OBD out of Foundation |

**Foundation closure approved (2026-11-25).** Final benchmark recorded above. Phase 3 remains
DEFERRED; PV-50 and TD-104 remain open; no further Foundation scope.

**Next product work:** Detail Composition — review
[`../journey-detail-composition-2026-11-24/008-foundation-delta.md`](../journey-detail-composition-2026-11-24/008-foundation-delta.md)
before any new implementation (A–C already shipped; wait for owner pick A/B/C).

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
