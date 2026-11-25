# Audit: Journey Analytics — independent engineering review

**Date:** 2026-11-25  
**Scope:** read-only review of the Journey Analytics Foundation + Targeted Refinement as they stand at
carodo-ios `598821b` (HEAD). Code traced from source, not from the plans. No product code changed.  
**Baseline evidence read:** `plans/journey-analytics-foundation.md`, `…-implementation.md`,
`journey-analytics-foundation-controlled-bench/{controlled-verification, refinement-vs-final-verification,
refinement-vs-final-verification-quickselect-regression}.md`, `journey-detail-composition-2026-11-24/008-foundation-delta.md`,
`audits/2026-11-24-ios-hard-cornering-gps-audit.md`, TD-104, PV-50, carodo-ios ADR 0019,
`docs/architecture.md` (Derived insights, Concurrency R6), `docs/specs/journey-detail.md`.  
**New evidence:** one synthetic micro-benchmark (scratchpad only, no drive data): the `StableHash`
fingerprint loop and a 14 644-value sort, built with `-Onone` and `-O` on the Mac host.

**Status:** S1–S3 approved by the owner and shipped the same day (§8); M measured on the device and closed with PV-50 (§9); F13 recorded as TD-105.  
**Disposition key:** **Fix now** (approve once, one slice) · **Measure first** (no code until a number
says so) · **Accept** (known, kept on purpose) · **Defer** (recorded, revisit on a trigger).

---

## 1. Verdict

The Foundation's shape is sound and worth keeping: pure `nonisolated` algorithms with `@concurrent`
entries, one unpack per Detail open, unknown-is-not-zero everywhere, flight id + epoch on the
session, no analytics table, GPS cornering rejected. The controlled benches are honest about being
Debug Simulator.

It has **one real correctness defect** (F1): the session cache's key describes the track, but the
cached `Result` also depends on who drove and in what — so after a pending drive is answered in
Journey Detail, driving events stay hidden (or use the wrong class) for the rest of the app session.
The design asked for this case (Foundation §4.5, "Vehicle class / rider / pending → sure: re-run
dynamics"); the code never implemented it and no test covers it.

Beyond that: an O(n) hash runs on the main actor two to three times per open (F2), driving events
wait behind a network lookup (F3), and a trimmed drive's held track keeps a second full copy (F4).
Each is a small, local fix. Nothing here justifies reopening the architecture, fusing passes, a
table, or another benchmark programme.

---

## 2. Current architecture and actual data flow (HEAD)

```
Settle (writer.onSettled)
  Task(.utility) → DriveDiagnostics.precomputeAnalytics            [main actor]
    journeys(ids:) + vehicles() + detailTrack(for:)                [DB read, off main]
    JourneyAnalyticsSession.result(…)                              [main actor]
      Generation.make  ← O(n) fingerprint ON MAIN                  (F2)
      Task { JourneyAnalytics.analyse(…, generation:) }           [@concurrent]
        TrackQuality(samples)          one pass + 4 sorts
        presentation: TripReplay.analysisRoute → detailAnalysis  (map, shares, elevation, stops)
        dynamicsFacts: skip(context) → skip(quality) → DrivingDynamics.analyse → JourneyDrivingEvents
      store Result in LRU(6) keyed by Generation (track content only)   (F1)
    log dynamics line; seed JourneyDetailCache.Entry(journey snapshot, analysis, dynamics, heldTrack nil)

Journey Detail open (JourneyDetailViewModel.load)                 [main actor]
  JourneyDetailRouteLoader.prepare
    DetailCache.entry(for: journey)  — key: full Journey equality → hit: analysis, dynamics, heldTrack
    miss → detailTrack (one unpack; trimmed drives also carry `untrimmed`)
         → Generation.make  ← O(n) ON MAIN (#1)                   (F2)
         → session cached / join in-flight → points, analysis (cachedDynamics returned but unused, F3)
         → else JourneyAnalytics.presentation (@concurrent)
    tunnelGapTimes, trimmedAway
  details / places / commute / vehicles / drive logs / milestones / parts / passages / merge
  loadProvinces(lookUp: true)  ← may wait on Apple (network)
  history, narrative
  loadDynamics → JourneyDetailDynamicsLoader
    Generation.make  ← O(n) ON MAIN (#2)                           (F2)
    session cached / join → dynamicsOutcome (context NOT compared) (F1)
    else JourneyAnalytics.dynamicsOutcome (@concurrent)
  DetailCache.store(Entry(…, heldTrack: openTrack ?? track))       (F4)
  weather

Context change (answer / assignVehicle) → refreshDynamicsForContextChange
  detailTrack again → DynamicsLoader → session hit with the OLD context's outcome   (F1)

Narration (enrichment) → Generation.make → session elevation if warm, else analysisRoute
```

Two in-memory caches overlap: `JourneyDetailCache` (key: `Journey` equality; holds analysis,
provinces, dynamics, raw track) and `JourneyAnalyticsSession` (key: `Generation`; holds the whole
`Result`; populated only by settle). F1 lives in that overlap.

---

## 3. Findings

### F1 — Session serves dynamics computed for another context · **High · Fix now**

- **Where:** `Core/Domain/Journey/JourneyAnalytics.swift:36-61` (`Generation` = trip, versions, counts,
  bounds, fingerprint); `Features/Journeys/ViewModels/Detail/JourneyDetailDynamicsLoader.swift:20-30`
  (returns `ready.dynamicsOutcome` without comparing `isPending` / `rider` / `vehicleClass`);
  `Core/Diagnostics/DriveDiagnostics.swift:170-173` (settle caches with the settle-time context);
  `JourneyDetailViewModel.swift:332-353` (`answer`), `:647-658` (`assignVehicle`), `:933-948`
  (`refreshDynamicsForContextChange`) — none invalidates the session.
- **Root cause:** `Result.dynamicsOutcome` is a function of (track, isPending, rider, vehicleClass),
  but the cache key covers the track only.
- **Failure:** an Auto Mode drive saved **pending** → settle caches `dynamicsOutcome = .hidden`
  (skip `.pending`). The person opens Detail and answers "I drove" (or picks a car) →
  `refreshDynamicsForContextChange` → `DynamicsLoader` hits the session → `.hidden`. Hard brakes and
  accelerations never show for that drive until LRU eviction or relaunch, and the Detail cache is
  then written with the same `.hidden`. Car → motorbike shows car-threshold events on a motorbike;
  motorbike → car keeps them hidden.
- **Evidence:** code trace above; Foundation plan §4.5 requires this re-run; no test (the session
  tests and `JourneyDetailDynamicsLoaderTests.testSessionCacheHitSkipsReanalyse` use one context).
- **Fix:** carry the context the dynamics were computed for on the `Result`
  (`DynamicsContext { isPending, rider, vehicleClass }`, `Equatable`) and use `dynamicsOutcome` from a
  session hit only when it equals the caller's; otherwise reuse the cached presentation and run
  `dynamicsOutcome` alone. The `Generation` stays a track key (presentation is context-free).
  No new invalidation calls needed.
- **Related, Accept:** `RouteMapContent.make` also reads `journey.maxSpeedAt` and `journey.route`
  (`Core/Journal/RouteMapContent.swift:25-31`), which the Generation does not cover. Only a summary
  re-derivation without a track change (a `recorder_version` refresh mid-session) could stale it;
  the top-speed mark would sit at the old fix. Too rare to key on now; note it in the doc.
- **Verify:** new tests — session seeded `isPending: true` then loader asked as `.driver/.car` →
  re-derives and returns `.ready`; car → motorbike → `.hidden`; same context still a hit with
  `analyseStartCount` unchanged. A VM test: pending journey, warm session, `answer(.drove)` →
  `drivingEvents` non-nil.

### F2 — O(n) fingerprint on the main actor, 2–3× per open · **Medium · Fix now**

- **Where:** `JourneyDetailRouteLoader.swift:53` and `JourneyDetailDynamicsLoader.swift:21` (both
  main-actor enums), `JourneyAnalyticsSession.swift:66` (main-actor class; settle calls it without
  `knownGeneration`), `JourneyNarration.swift:98`.
- **Root cause:** `Generation.make` walks every fix (≈12 fields × 8 bytes through byte-wise FNV-1a)
  but is synchronous and called from main-actor code. R6 ("heavy" = walks a whole drive's fixes)
  does not list it; the ledger's review focus says "no new O(n) on MainActor".
  `docs/architecture.md` claims "once per analysis context", but Detail computes it twice per open
  (route loader, then dynamics loader on the same track).
- **Cost:** controlled bench: **13.0 ms** p50 per call (Sim Debug, 14 644 fixes) — a warm session hit
  *is* this hash. Synthetic host: **16.1 ms** `-Onone` vs **3.0 ms** `-O`. On device Release that
  is likely ~3–5 ms per call on the main thread: a third to half of a 120 Hz frame, twice per open,
  while the reveal animation runs.
- **Fix (not forbidden by the acceptance — no sampling, fusing or dropping fields):** a `@concurrent`
  entry (`Generation.making(…)`), added to R6's heavy list; compute it **once** per Detail open in
  the route loader and hand it to the dynamics loader (`RouteLoader.Result.generation`, kept with
  `openTrack`); settle passes it as `knownGeneration`.
- **Verify:** R6 passes with the new entry; a loader test asserts one generation per open; Time
  Profiler on device (PV-50 run) shows no `trackFingerprint` frame on the main thread.

### F3 — Driving events wait behind network lookups; session dynamics dropped · **Medium · Fix now**

- **Where:** `JourneyDetailViewModel.swift:784-897` (`load(request:)`): `loadDynamics` runs after
  `loadProvinces` (Apple lookups, `lookUp: true`), the history read and the narrative; `:802-809`
  applies `prepared.cachedDynamics` only on a Detail-cache hit, so a session hit's dynamics
  (`JourneyDetailRouteLoader.swift:69`) are discarded and recomputed via F2's second hash.
- **Failure:** offline / throttled / slow geocoding → the Driving Events row and map pins appear
  seconds late, though they need only the open's track (spec: "Derived after first paint").
- **Fix:** apply `prepared.cachedDynamics` whenever present (after the F1 context check); run
  `loadDynamics` right after the vehicles read (it needs `vehicle?.vehicleClass`), before the
  network-bound steps.
- **Verify:** VM test with a province source that never returns → `drivingEvents` set anyway;
  session hit → no second dynamics analyse.

### F4 — A trimmed drive's held track keeps the whole recording too · **Medium-Low · Fix now**

- **Where:** `JourneyDetailViewModel.swift:892, 955` store `heldTrack: openTrack ?? track`; for a
  trimmed journey that `JourneyDetailTrack` carries `untrimmed` (every fix of the recording,
  `GRDBJourneyRepository.swift:428-433`). `untrimmed` is read only by `trimmedAway`
  (`JourneyDetailRouteLoader.swift:111`), whose result is already on the entry.
- **Cost:** the refinement doc's 9.4 MiB LRU bound (6 × 14 644 × 112 B) is ~2× for trimmed drives.
- **Fix:** hold the track with `untrimmed: nil`.
- **Verify:** cache test: entry stored for a trimmed journey has `heldTrack?.untrimmed == nil`, and a
  reopen still shows `trimmedAway`.

### F5 — Cache memory has no pressure valve · **Low · Measure first**

- Session `Result`s keep `points` (full-resolution analysis route) and `dynamicsAnalysis` (every
  window; read only once, by the settle log) for up to 6 drives, beside the Detail cache's tracks.
  Neither cache reacts to a memory warning. No peak-memory number exists (the bench's Allocations
  trace was malformed).
- **Measure:** Allocations on device: open 6 long drives, read persistent bytes of both caches.
  **Act only if** they exceed ~20 MB or a jetsam shows up: drop `dynamicsAnalysis` before storing,
  and clear both caches on `didReceiveMemoryWarning` in the composition root.

### F6 — Racy test counters inside production types · **Low · Fix now**

- **Where:** `JourneyAnalytics.swift:22-31, 48-50, 168-170, 193-195`: `nonisolated(unsafe) static var`
  counters incremented from `@concurrent` code. Settle and Detail can analyse at once → a data race
  in Debug builds (TSan would flag it); also "state only QA reads" in a production type and global
  mutable state, both against `AGENTS.md`.
- **Fix:** remove them; the tests assert structure through `JourneyAnalyticsSession.analyseStartCount`
  (instance, main actor) and through behaviour.

### F7 — Tests that cannot fail, and wall-clock asserts in the unit suite · **Low · Fix now**

- `JourneyAnalyticsTests.testPresentationMatchesLegacyDetailBuilder` / `…FromSamplesMatchesReplayThenBuilder`
  compare `JourneyAnalytics.detailAnalysis` with `JourneyDetailAnalysisBuilder.build`, which only
  calls it (`JourneyDetailAnalysis.swift:18-22`); the façade has no production caller left. Remove
  the façade; turn the tests into expectations on known shares / stop counts.
- `testFingerprintCostIsSmallVersusAnalyse` asserts `< 25 ms` and a 5× ratio in the regular suite on
  a shared simulator: flaky under load. Keep its cache-hit half; move timing to the opt-in
  Performance group.
- Missing: F1's context cases, F3 ordering, F4 trimmed hold.

### F8 — Benchmark conclusions drawn at `-Onone` · **Medium (decision quality) · Measure first**

- Every controlled number is Debug Simulator. The optimiser does not scale components evenly: on
  the synthetic host the fingerprint loop went 16.1 → 3.0 ms (5.4×) and a 14.6k sort 11.1 → 1.4 ms
  (8×). Relative calls — "quickselect 3.5× slower" (now a source comment in `Percentiles.swift:5-8`
  and in `docs/architecture.md`), "fingerprint small vs analyse" — are Debug facts, not Release facts.
- The sort decision stands on simplicity alone (≈1.4 ms per distribution at `-O`); do **not** reopen it.
- **Measure:** run the existing controlled harness once in an optimised test build
  (`SWIFT_OPTIMIZATION_LEVEL=-O` for the test run) on the device as part of PV-50; record
  per-component Release ms. Reword the comment to name its build ("Debug Simulator").

### F9 — Toll pins use the simplified route on a Detail-cache reopen · **Low · Accept**

- On a Detail-cache hit `points` stays nil (`JourneyDetailRouteLoader.swift:38`), so
  `JourneyPassageLine.make` interpolates a toll on `journey.route` instead of the analysis route; a
  pin may shift a few metres between first open and reopen. Holding `points` too costs memory (F5).

### F10 — Fingerprint covers a gap's route count, not its geometry · **Low · Accept**

- `JourneyAnalytics.swift:96` hashes `gap.route.count`. A re-heal with the same count *and* the same
  `distanceM` but another path is the only miss; practically impossible. State it in the doc comment.

### F11 — Unpack allocates per fix · **Low · Measure first**

- `TrackCodec.decode` builds `[Int64?](repeating: nil, count: 13)` per point
  (`Core/Persistence/TrackCodec.swift:117`): ~14.6k heap allocations per long-drive unpack (unpack ≈
  25 % of the cold path). A fixed-size `InlineArray` (iOS 26) would remove them. Act only if the
  Release profile shows `decode` allocation in the top frames.

### F12 — Small O(n) copies in dynamics · **Low · Accept**

- `DrivingDynamics.speedSpikes` copies every fix (`samples.map(\.fix)`) and builds a break array;
  `TrackSpikes.isReachable` allocates per call (Replay path). Linear, ~1–2 ms at `-O`. Not worth a change.

### F13 — Two caches, two keys · **Architecture · Defer**

- `JourneyDetailCache` (Journey equality) and `JourneyAnalyticsSession` (Generation) both hold
  analysis and dynamics. The session is populated only by settle, so in practice it is a
  settle → first-open hand-off plus narration's elevation. After F1 the overlap is explicit and
  correct. **Trigger to revisit:** another bug in the overlap, or F5 memory numbers — then reduce the
  session to an in-flight hand-off and let the Detail cache be the only reopen cache.

### F14 — Settle precompute may analyse a track about to change · **Low · Accept**

- `DependencyContainer+Connect.swift:136-145` starts precompute beside `joinWait`, and gap healing
  runs later in enrichment; a merged or healed drive wastes one utility-priority analyse. Correct
  (the new Generation misses), off main, rare.

---

## 4. Complexity and resource cost (per long drive, n ≈ 14.6k)

| Step | Time | Space | Note |
|---|---|---|---|
| Unpack | O(n), 1 alloc/fix (F11) | n × 112 B | ~36 ms Sim Debug |
| Fingerprint | O(n), serial byte FNV | O(1) | 13 ms Sim Debug, ~3 ms `-O` host; **main actor** (F2) |
| analysisRoute | O(n) recorder walk | n RoutePoints | largest pass |
| detailAnalysis | O(n) per sub-analysis + chart O(k log n) | lines, chart ≤ 250 | |
| TrackQuality | O(n) + 4 sorts O(n log n) | ≤ 4n doubles | ~1.4 ms per sort at `-O` |
| DrivingDynamics | O(n) two pointers, running sums from segment origin (stable) | windows ≈ n | spike flags O(n) |
| Events | O(w) | events | |
| Session hit | O(n) fingerprint + O(1) compare | | |
| Retained | Detail ≤ 6 tracks (~9.4 MiB, ~2× trimmed, F4) + session ≤ 6 Results (points + windows, F5) | | |

No quadratic path on the Detail or settle path. `RouteSimplifier` worst case O(n²) stays off main
at finish/recovery (accepted earlier).

---

## 5. What to keep

- Pure `nonisolated` algorithms, one `@concurrent` entry each, cancellation checks between passes.
- Separate tested passes behind one `Result`; not one fused walk.
- `Generation` as a content key (heal/re-import with the same bounds must miss) — keep the full
  fingerprint; only move it off main and compute it once (F2).
- Flight id + epoch: a superseded or erased flight never seeds.
- Unknown is not zero: nil percentiles, `.hidden` rows, failed read hides sections.
- `DrivingDynamics`: weighted LS with time measured from the segment start (keeps Σt² small),
  hysteresis, minimum windows, spike exclusion, gates from `TrackQuality`.
- No analytics table (D2); GPS-only cornering rejected (D3); OBD only beside GPS (ADR 0019).

## 6. Extensibility (OBD, Core Motion, cross-journey)

- F1's `DynamicsContext` is the natural seam for "what was this computed for" (class, rider, later
  available channels) — no protocol or plugin layer needed.
- A motion or OBD channel would enter as another pass behind `Result` with its own skip reason and
  version; `Generation` would add that channel's revision. Nothing to build now.
- Cross-journey analytics must not unpack every track: that is the D2 gate (persist a summary with a
  rules version). Nothing in this review moves it.

---

## 7. Proposed slices (approve once)

| Slice | Findings | Files (main) | Outcome / commit |
|---|---|---|---|
| **S1 Correctness** | F1 | `JourneyAnalytics.swift`, `JourneyDetailDynamicsLoader.swift`, `JourneyDetailRouteLoader.swift`, tests, `docs/architecture.md` | `fix(analytics): reuse cached dynamics only for the same rider and vehicle` |
| **S2 Main actor + timing** | F2, F3 | `JourneyAnalytics.swift` (`@concurrent` entry), both loaders, `JourneyAnalyticsSession.swift`, `DriveDiagnostics.swift`, `JourneyNarration.swift`, `JourneyDetailViewModel.load`, `ArchitectureTests` R6 list, docs | `perf(journey-detail): fingerprint once off the main actor; events before lookups` |
| **S3 Hygiene** | F4, F6, F7 (+ F8 comment) | `JourneyDetailViewModel.swift`, `JourneyAnalytics.swift`, `JourneyDetailAnalysis.swift`, tests, `Percentiles.swift` | `refactor(analytics): drop test counters and the façade; hold trimmed tracks once` |
| **M (no code)** | F5, F8, F11 | PV-50 device run in an optimised test build + Allocations | numbers into PV-50; act only past the stated thresholds |

Each slice: `task lint`, `task warnings`, `task test`. S2 also needs a device check (Time Profiler
during an open, part of PV-50). No schema, API, permission or dependency change in any slice.
Detail UI is unchanged except events appearing earlier (S2), so screenshots are not needed beyond
one Detail state with events.

Not proposed: fingerprint sampling, fusing passes, quickselect, a table, a third cache, splitting the
two caches now (F13).

---

## 8. Outcome (2026-11-25)

Owner approved S1–S3 at once and M as a PV-50 item. Each slice is one carodo-ios commit, made after
`task lint`, `task warnings` (clean build, no warnings) and the full `task test`.

| Slice | Commit | Findings | Full suite |
|---|---|---|---|
| S1 | `212a477` fix(analytics): reuse cached dynamics only for the same rider and vehicle | F1 | 3 072 tests, 0 failures (32 skipped) |
| S2 | `2bdb9b2` perf(journey-detail): fingerprint once off the main actor; events before lookups | F2, F3 | 3 076, 0 failures (32 skipped) |
| S3 | `eb9870b` refactor(analytics): drop test counters and the façade; hold trimmed tracks once | F4, F6, F7, F8 (comment) | 3 078, 0 failures (33 skipped: the new opt-in perf test) |

### Final dispositions

| # | Disposition | Where it landed |
|---|---|---|
| F1 | **Fixed** (S1) | `JourneyDynamicsContext` + `JourneyDynamics` (outcome with its context) on `Result`, the Detail cache entry and the settle seed; readers with another context derive dynamics again and reuse the presentation. Analytics rules version 4. Tests: pending → driver after a settle seed (VM, through `DriveDiagnostics`), car → motorbike with a warm session, class edited in the garage served from the Detail cache, passenger, both class directions, an answer while settle is in flight (loader). |
| F2 | **Fixed** (S2) | `Generation.making` (`@concurrent`), in R6's heavy list; the route loader makes it with its track read and hands it to the dynamics loader; narration and the session use it. Full fingerprint kept. |
| F3 | **Fixed** (S2) | Dynamics run right after the vehicle read, before drive logs, passages, provinces and the narrative; a session hit's dynamics are applied when the context matches. Tests: stalled lookup (events present when the lookup is asked), offline lookup, cached dynamics for the same context trusted (never re-derived). |
| F4 | **Fixed** (S3) | `JourneyDetailCache.store` keeps the held track without `untrimmed`; test on a trimmed entry. |
| F5 | **PV-50** | Thresholds: caches > 20 MB or a jetsam → drop `dynamicsAnalysis` before storing + clear on memory warning. |
| F6 | **Fixed** (S3) | DEBUG counters removed; tests assert that a handed-in Generation is the one kept. |
| F7 | **Fixed** (S3) | Façade removed; parity tests replaced by facts known from `TripFixtures.hardBrake` / `townThenHighway` (one stop of 90 s, cruise/highway 120 s each, ~60 m climb, one confident brake and its band split); fingerprint timing moved to opt-in `JourneyAnalyticsPerformanceTests` (ratio only). |
| F8 | **PV-50** + comment fixed (S3) | Optimised device run records per-part Release figures; `Percentiles` and `docs/architecture.md` now name the quickselect evidence as a Debug build. Quickselect not reopened. |
| F9, F10, F12, F14 | **Accepted** | Rationale in §3 unchanged. |
| F11 | **PV-50** | Act if `decode` allocation is in the top frames or unpack > 25 % of a cold open. |
| F13 | **Deferred** → TD-105 | Trigger: another defect in the overlap, or PV-50 caches > 20 MB. |

### Found while implementing

- **S2, `JourneyAnalyticsSession.result`:** moving the fingerprint off the main actor added a
  suspension before the flight registers, so an `invalidate` (trim, merge, split) landing in it
  would be missed and a stale `Result` stored. Fixed in the same slice: a per-trip invalidation
  count and the epoch are read before and after the fingerprint; if either moved, nothing starts.
  `testInvalidateDropsCacheAndCancelsInFlight` caught it and now passes on both paths.
- **Fixtures:** three files built the same hard-brake track; it is one `TripFixtures.hardBrake` now.

### Verification

- Focused: `JourneyAnalyticsTests`, `JourneyAnalyticsSessionTests`, `JourneyDetailDynamicsLoaderTests`,
  `JourneyDetailDynamicsViewModelTests`, `JourneyDetailRouteLoaderTests`, `JourneyDetailCacheTests`,
  `JourneyDetailViewModelTests`, `JourneyDetailPassagesTests`, `ElevationTerrainTests`, `ArchitectureTests` (R6): all pass.
- Opt-in, once: `JourneyAnalyticsPerformanceTests` on the shared simulator (Debug): fingerprint
  p50 10.8 ms vs analyse 152 ms on 10 800 synthetic fixes. No benchmark programme was run: nothing
  pointed to a regression.
- Device checks still required (PV-50): Release figures per part, Time Profiler (no
  `trackFingerprint` on the main thread during an open), Allocations of the two caches.
- No schema, API, permission, dependency, detection rule or privacy contract changed.

---

## 9. Device run — PV-50 closed (2026-11-25)

On the owner's iPhone 17 Pro Max (paired, model named only: P5), the Debug configuration with
`SWIFT_OPTIMIZATION_LEVEL=-O` and `ENABLE_TESTABILITY` (so `@testable` still links; the app's
`DEBUG` flags stay), opt-in `JourneyAnalyticsPerformanceTests` extended for this run (carodo-ios
`7bea58c`): a synthetic 14 644-fix drive with phone-like speed and course accuracies, each part the
median of 5. Before installing, the iPhone's database was pulled to `drive-data/` and its schema
checked against HEAD (`trip_passages` without `layer_version`, the last change), so the Debug
erase-on-schema-change could not fire; the 34 drives stayed. Two runs:

| Part | Run 1 | Run 2 |
|---|---:|---:|
| Unpack (`TrackCodec.decode`, 85 KB packed) | 1.45 ms | 1.37 ms |
| Fingerprint | 1.55 ms | 1.54 ms |
| `TripReplay.analysisRoute` | 6.25 ms | 7.18 ms |
| `detailAnalysis` | 2.54 ms | 2.75 ms |
| Dynamics (events shown) | 1.16 ms | 1.19 ms |
| `analyse` | 13.4 ms | 11.7 ms |
| Cold (unpack + analyse) | 14.9 ms | 13.0 ms |
| Detail open (in-memory journal, no views) | 39.0 ms | 35.1 ms |
| Longest main-thread stretch during the open | 0.07 ms | 1.53 ms |
| Both caches full, six such drives (footprint delta) | +11.0 MB | +11.0 MB |

`LongDrivePerformanceTests` in the same build: Detail load 13.0 ms on 14 128 fixes (Device Debug
without `-O` had been 353 ms, Phase 1 ledger).

| Threshold (PV-50) | Measured | Action |
|---|---|---|
| Main thread > 8 ms in one stretch during an open | ≤ 1.5 ms | none |
| Unpack > 25 % of a cold open, or `decode` allocation in the top frames (F11) | 10 % | none: per-fix array kept |
| Caches > 20 MB or a jetsam (F5) | +11.0 MB, no jetsam | none: `dynamicsAnalysis` kept, no memory-warning clear |

**Reading.** At `-O` on the device a long drive's cold analysis is ~13 ms, about a tenth of the
Debug simulator figure; the fingerprint is ~11 % of `analyse`, where Debug put it near 10 %, so the
F8 concern (Debug ranking parts unevenly) did not change a decision here. The main-thread probe hops
onto the main actor every millisecond from off it; it sees the analytics' own main-actor work, not
SwiftUI rendering (no views in the test). Its 11 ms reading while idle came from the host app's
launch running at the same moment, not from the open.

**Closed:** PV-50, F5, F8, F11. **Still deferred:** TD-105 (its memory trigger not reached),
TD-104. No product code changed for this run.

---

## 10. Before and after the Foundation, on the device (2026-11-25)

Same iPhone 17 Pro Max, same optimised test build (`SWIFT_OPTIMIZATION_LEVEL=-O`), the same
synthetic 14 644-fix winding drive with phone-like accuracies, generated inside the test on both
sides (the earlier controlled harness read host `drive-data/`, which a phone cannot). One bench file,
`DeviceFoundationBenchTests`, written into the temporary worktrees `carodo-ios-bench-p0` (`b2c7efd`,
before the Foundation) and `carodo-ios-bench-head` (`f0d6b78`, after S1–S3), differing only in the
API each phase calls (P0: `JourneyDetailAnalysisBuilder` and its inline dynamics path). Never on
`main`. Runs interleaved P0 → HEAD → P0 → HEAD; parts are medians of 15, opens medians of 5, after
2–3 warm-ups. No schema change lies between the two, so neither install could erase the phone's
drives (database pulled first).

| Measure | P0 (runs) | HEAD (runs) | Change |
|---|---|---|---|
| Algorithms of a cold analysis: unpack + route + detail + dynamics | 11.6 · 11.0 · 11.6 ms | 11.1 · 11.7 ms | none (same algorithms) |
| First open of a drive (nothing cached) | 13.0 · 12.6 · 12.6 · 11.6 · 11.9 ms (p50 12.6) | 13.2 · 15.1 · 13.5 · 13.9 ms (p50 13.7) | **+1.1 ms (~+9 %)** |
| Reopen in the same session | 0.31–0.39 ms | 0.30–0.36 ms | none (P0 had the Detail cache) |
| **Open right after the drive is saved** | = first open, 12.6 ms (no precompute) | **0.30–0.38 ms** | **−97 %** |
| Longest main-thread stretch of an open (host app settled) | 0.01–0.04 ms | 0.02 ms | none |

**Reading.**

- What the Foundation was for, a drive opened just after it is saved without walking the track
  again (settle precompute + session + seed), works: ~0.3 ms instead of ~12.6 ms.
- It did not speed up the algorithms, and was not meant to: their sum is equal within noise.
- A first open with nothing cached is ~1.1 ms slower: the Generation fingerprint (1.5 ms at `-O`,
  §9) now runs before the session can be asked, even when the session holds nothing for that drive
  (a drive from an earlier launch, the usual case). It runs off the main actor (S2), so nothing
  stutters; it is the price of the cache check.
- A first run showed 11–15 ms main-thread stretches on HEAD only; with the host app given 3 s to
  finish launching, both sides read ~0.02 ms, and the idle probe alone read 0.1–3 ms. It was the
  host app's launch, not the open.

**Possible follow-up (not done, needs the owner's call):** ask the session whether it holds
anything for the trip (an O(1) look at its cached slot or flight) before fingerprinting; with
nothing there, the hash cannot match and is skipped, so a cold open costs what P0 did. Coverage of
the fingerprint is unchanged when an entry exists. Expected: first open back to ~12.6 ms.

---

## 11. Cache-miss fast path — shipped and closed (2026-11-25)

Owner approved the §10 follow-up. carodo-ios `1a0f1cd` perf(analytics): skip the fingerprint when
the session holds nothing for the drive.

**What changed.** `JourneyAnalyticsSession.existingResult(tripID:samples:gaps:)` owns the policy:
an O(1), synchronous look at the cached slot and the flight for that trip on the main actor; with
neither it answers `(nil, nil)` with no suspension between the look and the answer, so nothing can
slip in between (no check-then-act window). With either, it fingerprints off the main actor
(`Generation.making`), then reads its state again (`existingResult(matching:)`: cache hit, else
join) — an invalidate or a finished flight during the hash is seen. It starts nothing. The route
and dynamics loaders and narration go through it; settle's `result` still always makes the
Generation, because it dedupes flights and stores the Result. Generation coverage, the dynamics
context, flight ids, epoch, cancellation and invalidation are unchanged.

**Tests** (`JourneyAnalyticsSessionTests`, `JourneyDetailRouteLoaderTests`): empty session and a
session holding only another drive (no Generation made), cache hit with its Generation, a changed
track of a held drive (fingerprinted, misses, Generation handed back), an in-flight analyse joined
with no second start, an invalidate during a lookup (nothing found, nothing left), a cold Detail
open (no fingerprint, the page's own analysis, nothing started in the session). `task lint`,
`task warnings` (none), full `task test`: 3 099 tests, 0 failures (35 skipped, opt-in).

**Device re-bench** — iPhone 17 Pro Max, `SWIFT_OPTIMIZATION_LEVEL=-O`, the same synthetic
14 644-fix drive; P0 `b2c7efd`, HEAD before `f0d6b78`, HEAD after `1a0f1cd`; three interleaved
rounds (P0 → before → after), 30 runs of the parts and 20 opens per round after warm-ups, the host
app given 3 s to finish launching. HEAD opens now carry an empty session, as the app does after a
launch. Median of the three rounds' p50 and p95, in ms:

| Measure | P0 p50 / p95 | Before p50 / p95 | **After** p50 / p95 |
|---|---|---|---|
| First open, nothing cached | 12.08 / 13.00 | 14.31 / 14.89 | **12.58 / 12.95** |
| Reopen in the session | 0.32 / 0.36 | 0.33 / 0.36 | 0.33 / 0.35 |
| Open right after saving | — (= first open) | 0.34 / 0.37 | 0.35 / 0.37 |
| Cold algorithms (unpack + route + detail + dynamics) | 11.65 / 11.96 | 11.68 / 12.15 | 11.43 / 11.81 |

Per round, first open p50: P0 11.73 · 12.08 · 12.54; before 13.38 · 14.31 · 14.45; after
11.87 · 12.60 · 12.58. The fast path removes the before-state's +2.2 ms; after sits within P0's own
round-to-round spread (+0.5 ms at p50, equal at p95). The parts are equal on all three.

Longest main-thread stretch of an open: ≤ 0.06 ms in 7 of the 9 runs (20 opens each); two runs
(one before, one after) read a single 10.95–10.97 ms stretch, the same duration the idle probe saw at the
host app's launch (§9: 11.0 ms). A fixed 11 ms that does not scale with the drive and appears on
the settle path at 0.03 ms is the host app's own main-thread work, not the open's; a Time Profiler
trace would name it if it ever matters.

**Closed:** the §10 follow-up. Temporary worktrees `carodo-ios-bench-head` and `carodo-ios-bench-new`
removed; the bench file and copied local signing files taken back out of `carodo-ios-bench-p0`.
TD-104 and TD-105 unchanged.

---

## 12. Debt sweep after the review (2026-11-25)

- **TD-104 closed** — carodo-ios `0aee2f3` perf(provinces): one cell chain for a detail open's
  provinces and crossings. `RouteProvinceSource.provincesAndCrossings` makes the chain and the
  boundary match once; the private places close cells for the provinces only (they never moved the
  chain); the cache is read for the crossings after the lookups. Other sources keep the two calls
  through the protocol's default. Tests: together equals apart with a private place, none and
  unread places; no samples. Full suite 3 101 tests, 0 failures; no warnings.
- **TD-105 Accepted** — trigger kept (another defect in the overlap, or caches past 20 MB; measured 11.0 MB).
- **PV-4 closed** — the `dynamics` line on the device, analysed and skipped (see the shadow plan).
- From the 2026-11-20 drives (pulls of 2026-11-20 21:09 and 2026-11-25 11:51, read locally): evidence
  added to PV-3, PV-17, PV-21, PV-25, PV-33, PV-46, PV-47; none of them closes on data alone. PV-21
  and PV-46 wait for the owner's eye (the banner, Undo and toast; the province moments against the
  road signs).
- **PV-21 and PV-46 closed** the same day on the owner's confirmation (province moments and names
  against the road; the summary, banner with Undo and toast seen).

**Review closed (2026-11-25).** Every finding has its disposition; PV-50, TD-104, PV-4, PV-21 and
PV-46 are closed, TD-105 is Accepted. What stays open waits for data only and gates no TestFlight or
App Store build (none is marked as a gate): PV-3 (a reference device), PV-17 (a hot drive), PV-25
(the figure on the Map), PV-33 (states not met yet), PV-47 (a drive through a tunnel after the install).

