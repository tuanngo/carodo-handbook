# Journey Analytics Foundation — architecture

Status: **COMPLETE — closed (owner, 2026-11-25)**. Do not reopen Foundation, Targeted Refinement,
or Detail Composition 008 for more audits / benchmarks / refactors. Revisit only on a new feature
requirement or a **measured** regression.

- Phase 0–2 + Phase 4 docs **built**; Phase 3 **DEFERRED** (D2/P6).
- Foundation controlled baseline **accepted** —
  [`journey-analytics-foundation-controlled-bench/controlled-verification.md`](journey-analytics-foundation-controlled-bench/controlled-verification.md).
- Targeted Refinement **shipped + verified** (rulesVersion 3; Percentiles one-sort after quickselect
  rollback) —
  [`journey-analytics-foundation-controlled-bench/refinement-vs-final-verification.md`](journey-analytics-foundation-controlled-bench/refinement-vs-final-verification.md).
- Detail Composition **008 Option A closed** —
  [`journey-detail-composition-2026-11-24/008-foundation-delta.md`](journey-detail-composition-2026-11-24/008-foundation-delta.md).
- **PV-50 closed** (2026-11-25, device run under every action threshold: iPhone 17 Pro Max, tests at `-O`, 14 644 synthetic fixes, two runs: unpack 1.4 ms, fingerprint 1.5 ms, analysisRoute 6.2–7.2 ms, detailAnalysis 2.5–2.8 ms, dynamics 1.2 ms, `analyse` 11.7–13.4 ms, cold 13.0–14.9 ms (unpack 10 %); Detail open 35–39 ms with its longest main-thread stretch 0.07–1.5 ms; both caches full of six such drives +11.0 MB footprint); **TD-104 closed** (carodo-ios `0aee2f3`: provinces and crossings share one cell chain per open); **TD-105** Accepted.
- Independent review (2026-11-25) shipped S1–S3 (rules v4: dynamics keyed by context; fingerprint off
  main; events before lookups) — [`../audits/2026-11-25-ios-journey-analytics-independent-review.md`](../audits/2026-11-25-ios-journey-analytics-independent-review.md);
  F5/F8/F11 measured with PV-50 (nothing to act on); F13 → **TD-105**.
- Ledger: [`journey-analytics-foundation-implementation.md`](journey-analytics-foundation-implementation.md).

**Audits:**  
[`../audits/2026-11-24-ios-journey-analytics-foundation-audit.md`](../audits/2026-11-24-ios-journey-analytics-foundation-audit.md)  
[`../audits/2026-11-24-ios-hard-cornering-gps-audit.md`](../audits/2026-11-24-ios-hard-cornering-gps-audit.md)

**Related (do not collide):** Journey Detail composition
[`journey-detail-composition-2026-11-24/`](journey-detail-composition-2026-11-24/) (UI/load races;
analytics Phase 1 before 008); Enrichment scheduler / ADR 0020; Driving dynamics shadow; Vehicle
telemetry readiness (ADR 0019); Derived insights rules already in `carodo-ios/docs/architecture.md`.

When this ships, the lasting rules land in `carodo-ios/docs/architecture.md` (and a short ADR if
a persisted table is ever approved). Until then this handbook file is the binding design.

---

## 1. Intent

Give Carodo a **long-lived, local, offline-first analytics foundation** before production:

- **Compute once, read many** for expensive track walks shared by Detail, settle logging, Replay
  tests and (later) any UI that shows the same facts.
- **Background / off-main** processing; never on the recording path.
- **Versioned derived facts** where persistence earns its keep; otherwise recompute + session
  cache.
- **Clear invalidation** across merge, split, trim, import, restore, delete and algorithm bumps.
- **Seams** for optional Core Motion and OBD later — without building them now.
- **Private by default:** local analytics; no analytics payload to the backend; no second
  telemetry store that syncs.

Hard Cornering from **GPS course alone is rejected** for product (companion audit). Lateral
G-force UI does not ship from this foundation.

---

## 2. Goals, non-goals, anti-goals

### Goals

- One pure analysis entry (`JourneyAnalytics`) that turns packed samples (+ gaps, vehicle class,
  rider, pending) into a structured result Detail and other local consumers can share.
- Explicit **persist / session-cache / lazy** matrix per fact family (below).
- Lifecycle rules that keep derived facts honest after edits and version bumps.
- Extension points (capabilities, provenance, missing data) that OBD / motion can plug into later.
- Phased delivery with characterization tests, regression guards and cold-open benchmarks.

### Non-goals (this programme)

- New Journey Detail visual design or composition rewrite (separate plan folder).
- Shipping Hard Cornering, overspeeding, smoothness scores or driver verdicts.
- Implementing OBD-II ingestion or continuous gyroscope recording.
- Backend analytics, Feed scoring or server-side track processing.
- Freezing / migrating away from pre-release `v1_initial` edit-in-place policy by itself (that
  remains TD / telemetry-readiness; foundation prefers **additive** stamps only when persistence
  is approved).

### Anti-goals

- A second SQLite copy of per-fix accelerations, courses or smoothed tracks.
- Analytics that block recording, Auto Mode or trip completion (P1).
- Unknown shown as zero (empty pace, “0 hard corners”, fake elevation).
- GPS-only cornering events presented as facts.
- Over-engineered plugin frameworks for a single consumer.

---

## 3. What exists today (summary)

### Source of truth layers

| Layer | Holds | Authority |
|---|---|---|
| **Owned GPS** | `trip_points` (live) → `trip_tracks` (packed) | Device; never readable on backend |
| **GPS summary** | `trips.distance_m`, moving/elapsed, peak speed, simplified `route`, `recorder_version` | Derived from recorder; SummaryRefresh |
| **Enrichment derived** | gaps, passages, weather, new roads, enrichment ledger, narrative text | Versioned; local; never sync as telemetry |
| **Referencing** | logs, badges → trip id | Outlive or null per ownership |
| **Ephemeral** | Detail session cache, Map atlas memory, tracking-log dynamics | Not durable facts |

Policy already written: *Derived insights and enrichment* in `carodo-ios/docs/architecture.md`.
This foundation **implements** that policy as one pipeline; it does not replace it.

### Consumer map (condensed)

Finish → pack + summary · Settle → motion + dynamics log · Enrichment → gaps / places / passages /
weather / narrative · Upkeep → badges + new roads · Detail open → pace / elevation / stops /
dynamics UI · Replay → timeline · Share/Feed shape → privacy-trimmed geometry · Map → simplified
routes · Passport → summary columns · Import → pack + SummaryRefresh · `task replay` → offline
study.

Detail today unpacks once (after composition 007) but still runs **several O(n) analyses** and
provinces **double-chain** cells. Dynamics is settled in the log and fully re-derived for UI.

### Hard Cornering finding (2026-11-24)

GPS course median accuracy ~11–14°; phantom lateral acceleration routinely exceeds 0.32 g at urban
speeds; gated “events” are intersection/noise-like; **zero** gated events at ≥ 80 km/h on the
pulled set. **Do not ship GPS-only Hard Cornering.** Full numbers in the companion audit.

---

## 4. Proposed architecture

### 4.1 Principles

1. **Recording path unchanged.** `LocationSource → RouteRecorder → TripWriter` never imports
   analytics.
2. **One analysis core, many readers.** Pure `nonisolated` types; `@concurrent` entry; no UI.
3. **Compute once per generation.** A generation is `(trip_id, track_revision, analytics_version,
   gap_rules_version, …)` — exact tuple designed in Phase 0; readers reuse the in-memory or
   persisted result for that generation.
4. **Prefer recompute + session cache** until a measured cold-open cost forces a durable summary.
5. **Persist summaries, never streams** of derived samples.
6. **Unknown is not zero.** Skip / pending / failed quality → hide the row.
7. **Offline-first, private.** No network in the analytics core; no sync of analytics blobs.

### 4.2 Pipeline shape

```
                    ┌─ JourneyDetail (map, pace, elevation, dynamics UI)
trip_tracks unpack ─┤
(+ trip_gaps)       ├─ Settle log twin (same DrivingDynamics numbers)
                    ├─ JourneyNarration facts (elevation share)
                    ├─ Replay helpers that today re-walk (opt-in later)
                    └─ DriveDataReplayTests / task replay

JourneyAnalytics (shared Result; Phase 1 built)
  Independent O(n) passes by design — not one fused loop (owner, 2026-11-24):
    presentation: TripReplay.analysisRoute → pace / stops / elevation / map / SlowMoving
    dynamicsOutcome: TrackQuality → DrivingDynamics → JourneyDrivingEvents
    analyse: both, for settle / parity / benchmarks
  (future) MotionCornering — only if product Option B
  (future) Telemetry overlays — OBD channels as optional series, never as fixes
```

**KPI note (Phase 1):** do not optimise for “fewest O(n) passes.” Several tested,
independent algorithms behind one Result are preferred to a single complex fused walk.
Measure wall time, unpack count, and parity instead.

**Background processing:** run after settle (and on demand when Detail opens with a cache miss)
through the same `LocalDataWork` / enrichment-adjacent queue — **never while recording**, and
**never blocking** trip completion / Journey finalization (D5). First paint may show summary
columns + simplified route; analytics fills when ready (today’s Detail pattern). An analytics
failure (throw, skip, timeout) **must not** touch or roll back the packed track, summary columns,
or other journey source data — log and leave Detail to recompute on open.

EnrichmentScheduler stays the owner of **outside** lookups. Analytics Foundation owns **on-device
track measurement**. They meet at: gaps available before province/passage placement; narrative
reads analytics elevation rather than a private walk when Phase 2 lands.

### 4.3 Result shape (conceptual — names locked in Phase 1)

```text
JourneyAnalytics.Result (rulesVersion 3)
  generation: Generation
  points / analysis                     // presentation
  dynamicsOutcome / dynamicsAnalysis / dynamicsSkip
  // TrackQuality computed once in analyse for gates — not on Result (no production consumer)
  // Percentiles: one sort / distribution (O(n log n)); quickselect rolled back after controlled bench
  // no corneringEvents from GPS
```

Map drawing (`RouteMapContent`) may stay a thin presenter over `pace` + route points rather than
living inside the core — avoid pulling MapKit into Domain.

### 4.4 Persist / cache / lazy matrix

| Fact family | Strategy | Why |
|---|---|---|
| Distance, moving, peak, simplified route | **Persist** (`trips` + `recorder_version`) | Canonical journal figures; already done |
| Gaps, passages, weather, new roads, narrative text | **Persist** (existing derived tables) | Multi-consumer / expensive outside / year figures |
| TrackQuality, pace shares, stop intervals, elevation profile, SlowMoving, dynamics events | **Session cache** first; **recompute** on miss | Cheap enough after one fused pass; avoid schema until justified |
| Dynamics distribution percentiles | **Tracking log** at settle (keep) | Developer study; not UI SoT |
| Full elevation chart points | **Lazy** from summary + downsample | Chart only |
| Province sequence | **Lazy / week name cache** (existing) | Not a durable trip fact today |
| Hard Cornering GPS | **None** | Rejected (D3) |
| Future gyro cornering events | **Persist summary + rulesVersion** *or* session — decide with Option B | Only after product approval |
| Future OBD series | **Separate owned store** (telemetry readiness) | Never `trip_points` |

#### Persistence principles (D2, owner 2026-11-24)

**Default: no new table.** Persistence is never justified by cold-open latency or consumer count
alone. Any proposal for a durable analytics row must pass an **architecture gate** and owner
approval (P6), weighing **all** of:

| Criterion | Questions the proposal must answer |
|---|---|
| **Cold-open / single-journey cost** | After a fused analyse, is reopen still too slow on long drives (measured, device preferred)? |
| **Cross-journey aggregation** | Do Passport / Garage / year figures need this fact without unpacking every track? (Passages and new roads already do.) |
| **Recomputation cost** | Full-history backfill after a `rulesVersion` bump — CPU, battery, launch impact? |
| **Consistency** | Can two devices or a restore disagree if the row syncs or is missing? Prefer **never sync**. |
| **Lifecycle** | Trim, merge, split, import, restore, delete — invalidation and ownership clear? |
| **DB growth** | Bytes per journey × years of driving; what is *not* stored (no sample streams)? |

If a table is approved, it still must:

- store counts / peak times / coarse markers / version — **not** per-fix arrays;  
- be `DataOwnership.derived`, CASCADE with the trip, **never** CloudKit / `.carodo` / backend;  
- enter only via Phase 3 after the gate write-up, not as a drive-by schema edit.

Phase 1–2 ship with **session cache + recompute** only.

### 4.5 Generation, invalidation, recompute

**Bump or invalidate analytics when any of:**

| Trigger | Action |
|---|---|
| Track bytes change (complete, trim, split, merge, import, restore overwrite) | Drop session cache; delete persisted analytics row if any; mark dirty |
| `recorder_version` refresh | Same (summary and analysis route diverge otherwise) |
| Gap rules / stored gaps change | Invalidate facts that used healed geometry (stops near gaps, tunnel gap times, optional pace if healed path used — today pace uses analysis route with gaps policy as coded) |
| `JourneyAnalytics.rulesVersion` bump | Dirty all trips; backfill lazily on open / background pass |
| Vehicle class / rider / pending → sure | Re-run dynamics portion (thresholds / skip) |
| Hard delete | Ownership purge |
| Trash / restore trash | Keep; no recompute required |

**Backfill:** lazy. Never a launch-blocking full-history walk. Optional background: N oldest dirty
trips per enrichment-adjacent pass, budgeted like NewRoadCounter (not while driving).

**Migration:** if a table is approved, additive only; stamp `rules_version`; old rows ignored when
stale. Pre-release: prefer editing `v1_initial` only if the owner still accepts erase — otherwise
wait for migration freeze policy (telemetry readiness C1).

**Merge / split:** analytics always derived from the **surviving** packed track after the edit
transaction commits; never merge two analytics rows by hand.

**Import / restore:** foreign derived analytics (if ever in `.carodo`) ignored unless version and
codec match; safer to recompute. Recommendation: **do not put analytics in `.carodo` v1**.

### 4.6 Future data-source extension policy (design only)

Align with ADR 0019 / vehicle-telemetry-readiness. **Do not over-engineer** in Phase 1–2: no
plugin frameworks, no empty protocols “for later”, no OBD or continuous motion recording.

| Concept | Role now | Later (separate plans) |
|---|---|---|
| **Spatial location source** | Core Location; packed track | Codec may carry source dictionary; still positions only |
| **Optional channels** | Barometer on the fix (`pressure_kpa`) | Core Motion yaw/accel as a side channel; OBD as vehicle telemetry |
| **Capabilities** | `VehicleClass` gates dynamics | Thin `AnalyticsCapabilities` only when a real consumer needs a flag (computed, not guessed) |
| **Provenance** | `recorder_version`, enrichment versions | Event-level `source = gps_doppler \| yaw \| obd` when multiple sources exist |
| **Missing data** | Skip / hide | Same; never invent lateral from absent yaw |

**Hard rules**

1. OBD never writes `trip_points` / `trip_tracks`. Journey timeline stays GPS (or future GNSS).  
2. Analytics may *compare* optional channels to Doppler later; comparison is not a second SoT.  
3. Core Motion continuous collection = **product + battery** (D4 deferred). Foundation may reserve
   a Result slot / skip reason (`noYaw`) for a stable type shape — nothing is recorded until a
   separate plan ships.  
4. New source → own plan, own tests, own P6 if schema / entitlement / battery changes.

### 4.7 Hard Cornering — architecture decision (D3)

**Findings** (see companion audit): course accuracy ~11–14° median on moving fixes; one-step
phantom `|aLat|` p90 ~12 m/s²; gated 0.32 g “events” are mostly intersection/noise-like at
20–40 km/h; **zero** gated events at ≥ 80 km/h on the pulled set (2026-11-24). Confirms the
2026-11-08 Reference note (11–27°, 7–9 m/s² phantoms on 17 drives).

| Option | Decision |
|---|---|
| **C. GPS course events / lateral G UI** | **Rejected** (D3) |
| **A. No cornering product** | **Default** until B |
| **B. Gyro-gated inertial cornering** | Separate plan after D4; battery study + calibration |

Architecture.md Cornering Reference stays; cite this audit when Phase 4 lands docs. Motorbike
thresholds TBD from device data if B proceeds (urban FP/km was ~30× car on GPS-only trial).

**Reconsider GPS-only only if** a future GNSS provides course accuracy consistently ≪ 5° at speed
**and** a controlled study shows precision/recall vs reference IMU — unlikely on phone GPS alone.

---

## 5. Trade-offs

| Choice | Upside | Downside | Recommendation |
|---|---|---|---|
| Fuse passes into one result | One unpack mental model; fewer drifts | Larger type; careful API | **Yes** (approved) |
| Persist all Detail analytics | Instant reopen | Schema, sync, stale bugs, DB growth | **No** by default (D2) |
| Session cache only | Matches Derived insights; simple | Cold open pays once per process | **Yes** for Phase 1–2 |
| Precompute on settle (background) | Warm cache; log parity | Extra CPU after save | **Yes** (D5); never block finalize |
| Share result with narration | Kill duplicate elevation walk | Coupling enrichment to Domain result | **Yes** once Result is stable |
| Include Replay in Phase 1 | Max DRY | Replay timeline has different needs | **Phase 2+** |
| OBD/motion plugin frameworks now | Future-proof | YAGNI | **No**; thin seams only (§4.6) |

---

## 6. Owner decisions (approved 2026-11-24)

| # | Decision | Notes |
|---|---|---|
| **D1** | **Approve** Foundation direction | Binding design until shipped into `docs/` |
| **D2** | **Default no new table**; persistence only via architecture gate + approval | Gate weighs cold-open, **cross-journey aggregation**, recomputation cost, consistency, lifecycle, DB growth — not latency/consumer count alone (§4.4) |
| **D3** | **No** GPS-only Hard Cornering / lateral G-force UI | Companion audit; §4.7 |
| **D4** | **Defer** Core Motion yaw + battery spike to a separate plan | After Foundation Phase 1 at earliest |
| **D5** | **Yes** — precompute analytics after settle in **background** | Must not block recording or Journey finalization; analytics failure must not affect journey source data |
| **D6** | **Analytics Phase 1 before** Detail composition 008 | 003–007 done; 008 may consume `JourneyAnalyticsResult` |

Out of scope without a fresh review: production schema edits, detection-rule changes, and UI beyond
wiring Detail to the shared Result in Phase 1 (parity only).

---

## 7. Invariants this must not break

- P1 recording without network/account.  
- P2 GPS distance ≠ odometer.  
- P5 no coordinates in analytics logs / commits.  
- P7 backend never required; no analytics sync.  
- P9 coarse times only when anything leaves the device (analytics don’t).  
- iOS: GRDB SoT; tracking outside SwiftUI; detection deterministic with injected clocks where
  engines already do; DataOwnership for every new table; Derived insights rules.

---

## 8. Success criteria (programme-level)

- One Domain entry builds Detail’s pace, stops, elevation and dynamics without behavioural change
  (characterization tests).  
- Cold-open track analysis cost documented before/after on the same long pulled drive.  
- Invalidation covered by tests for trim and version bump (even if persistence is still “none”).  
- Hard Cornering remains unshipped; docs state rejection + reconsider conditions.  
- No new sync surface; no recording-path dependency.

---

## 9. Doc landing (when built)

| Handbook | Ships into |
|---|---|
| This architecture | `carodo-ios/docs/architecture.md` (Derived insights + Algorithms) |
| Persist decision if any | ADR + `data-model.md` + `DataOwnership` |
| Hard Cornering rejection | architecture Cornering row updated with 2026-11-24 citation |
| Journey Detail behaviour | `docs/specs/journey-detail.md` only if load contract changes |
