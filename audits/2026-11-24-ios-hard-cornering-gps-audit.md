# Audit: Journey Detail analytics & GPS Hard Cornering (offline)

**Date:** 2026-11-24  
**Home:** this file under `carodo-handbook/audits/` (not `carodo-ios/plans/`).  
**Follow-on:** Journey Analytics Foundation — [`../plans/journey-analytics-foundation.md`](../plans/journey-analytics-foundation.md).  
**Scope:** Read-only audit + offline algorithm trial on pulled journals. **No** production schema, detection rules, or UI changes.  
**Data:** 35 unique completed journeys across `drive-data/carodo-*-tuanngo-iphone.sqlite` (10 car, 18 motorbike, 7 unknown vehicle). Offline scripts lived under `/tmp/carodo-cornering-audit/` (not committed).

---

## 1. Verdict

1. **Journey Detail already has a coherent but multi-pass analytics stack.** Recorder summary metrics are persisted; pace bands, stops, elevation, and hard brake/accel are recomputed from the packed track (by design: `docs/architecture.md` Derived insights). Heavy work is mostly `@concurrent`; cold open still walks the same track several times.
2. **GPS-only Hard Cornering is not product-ready.** This run reproduces the 2026-11-08 finding: course noise alone invents lateral accelerations in the same band as real corners. After quality gates, surviving “events” are almost all low-speed intersection-like or noise-like; **zero** gated events at ≥ 80 km/h.
3. **Do not ship Hard Cornering from course.** Keep the architecture.md Reference row. Next step is either a **gyroscope product decision** (battery for the whole drive) or leave cornering as distribution-only / Developer shadow — same pattern as motorbike hard accel today.
4. **Pipeline unification is still worth doing** (one unpack, one analytics version, optional memo of *event summaries* with `rulesVersion`) before adding any new dynamics feature — independent of cornering.

---

## 2. Metric inventory (Detail load)

| Metric / UI | Source | Persist in SQLite? | Recomputed on open? | Thread |
|---|---|---|---|---|
| Distance, moving, elapsed, avg speed | `RouteRecorder` → `trips.*` | **Yes** | Only if `recorder_version` stale (`SummaryRefresh`) | Write path |
| Peak speed value / `max_speed_at` | Recorder (trusted Doppler + one-fix confirm) | **Yes** | Same | Write path |
| Stopped (Pace card) | `elapsed − moving` | Derived O(1) | Every paint | Main |
| Peak mark on map | Nearest analysis point to `maxSpeedAt` | No | Analysis build | Off main |
| Speed bands + “Mostly …” shares | `JourneyAnalysis.speedShares` / `RouteMapContent` segments | No | Cold open (+ session cache) | `@concurrent` |
| Slow-moving overlay | `SlowMoving` | No | Same | Inside map build |
| Timeline stops | `JourneyAnalysis.stopIntervals` → `JourneyStops` | No | Same | `@concurrent` |
| Hard brake / hard accel | `DrivingDynamics` → `JourneyDrivingEvents` | No (log line only at settle) | After first paint | `@concurrent` |
| Elevation + chart + terrain gate | `JourneyAnalysis.elevation`, `ElevationChartSampling`, `ElevationTerrain` | No | Analysis build | `@concurrent` |
| Provinces / crossings | `RouteProvinceSource` / `ProvinceCrossings` | No (order never stored) | Open / enrichment | Off main |
| Tunnels / tolls | Enrichment → `trip_passages` | **Yes** | Rematch on rules/layer bump | Enrichment |
| Weather / new road / narrative text | Enrichment tables / `trips.narrative*` | Mixed | Cheap at detail | DB |
| **Hard Cornering / lateral G** | — | — | **Not built** | — |

**Policy already decided:** insights from the raw track are recomputed; a kept result must carry its rules version and never sync as a second telemetry store (`docs/architecture.md` Derived insights; `journey-detail.md` Data and privacy). Session `JourneyDetailCache` (capacity 6) is the only memo of pace/elevation/dynamics for reopen.

---

## 3. Load-time call graph (cold cache)

```
JourneyDetailViewModel.load
  └─ JourneyDetailRouteLoader.prepare
       ├─ detailTrack (unpack trip_tracks once)
       ├─ TripReplay.analysisRoute @concurrent     → [RoutePoint]  (1× metrics walk)
       ├─ JourneyDetailAnalysisBuilder.build @concurrent
       │    elevation + speedShares + stopIntervals + RouteMapContent(+ SlowMoving)
       └─ (optional) TrimTrack.full metrics walk
  ├─ light DB reads (details, places, logs, …)
  ├─ provinces / crossings  (each builds RouteCells.chain — duplicate)
  ├─ JourneyDetailDynamicsLoader @concurrent
  │    TrackQuality + DrivingDynamics on raw TripSamples  (another O(n))
  └─ JourneyDetailCache.store
```

### Performance / concurrency notes

| Risk | Evidence | Severity |
|---|---|---|
| Multiple O(n) passes over one open | Analysis builder walks points for elevation, shares, stops, map; dynamics walks samples again; provinces chain samples twice (`ProvincesCrossedSource.swift` ~46 and ~71) | Medium — within complexity budget *per pass*, but multiplies cold-open cost |
| Work largely off main | `TripReplay.analysisRoute`, `JourneyDetailAnalysisBuilder`, dynamics `analyse` are `@concurrent` | Good |
| Large analysis assigned on MainActor after await | ViewModel `apply` of map/elevation | Low if structures are value types; watch huge elevation point arrays |
| Fallback `points(for:)` metrics without `@concurrent` | `GRDBJourneyRepository` sync metrics path | Low if Detail uses `analysisRoute` |

---

## 4. Versioning today

| Domain | Version | Stored? |
|---|---|---|
| `RouteRecorder` | 4 | `trips.recorder_version` |
| `DrivingDynamics` | 2 | Tracking log only |
| Gap healing / passages / weather / narrative | 5 / 3 / 4 / 1 | Their tables |
| Speed bands / elevation / stops / SlowMoving | **None** | Always recompute |
| Cornering | — | Reference only |

There is **no** unified Journey Detail analytics `rulesVersion`.

---

## 5. Offline lateral-acceleration trial

Formula (as requested):  
`aLat = speed × ΔcourseRadians / Δtime`, `lateralG = |aLat| / 9.80665`,  
with wrap-aware `Δcourse` (`(b−a+180)%360−180`), segment breaks and `Δt > 1.5 s` treated as gaps.

### 5.1 Course quality (moving ≥ 3 m/s)

| Class | Drives | Median of per-drive courseAcc p50 | Median of per-drive courseAcc p90 |
|---|---|---|---|
| car | 10 (5 with courseAcc) | **11.5°** | **20.0°** |
| motorbike | 18 | **13.7°** | **28.6°** |
| all with courseAcc | 29 | **13.9°** | **28.6°** |

Matches architecture.md (11–27° / drive, 2026-11-08).  
**Codec v2 tracks have course but no `courseAccuracy`** (several long car pulls) → gating by accuracy is impossible on those journals until re-recorded on codec v3.

### 5.2 Phantom lateral acceleration (one-step, Nov-8 style)

Per-drive **max** `|aLat|` (speed ≥ 5 km/h, any courseAcc):

| Class | p50 max | p90 max | max |
|---|---|---|---|
| car | **5.2 m/s²** | **12.8 m/s²** | 14.9 m/s² |
| motorbike | **6.0 m/s²** | **11.5 m/s²** | 12.8 m/s² |

Noise model at 1 Hz: `v · σψ / Δt` — e.g. 60 km/h × 15° ≈ **0.44 g** phantom; 80 km/h × 20° ≈ **0.79 g**. Threshold 0.32 g sits **inside** typical course noise at urban speeds.

### 5.3 Hard Cornering candidates (Schmitt ≥ 2 windows, entry 0.32 g / 0.45 g)

Over ~874 km car + ~99 km motorbike:

| Gate | Car events @0.32 /100 km | Motorbike @0.32 /100 km |
|---|---|---|
| Raw (speed ≥ 20 km/h, Δt ≤ 1.5 s) | 1.7 | 11.1 |
| + courseAcc ≤ 25°, speedAcc ≤ 2.5 | **0.3** | **9.1** |
| + EMA course α=0.4 | 0.23 | 4.0 |
| 3-fix Δcourse (~3 s) + gates | 0.11 | 6.1 |
| Gated + speed ≥ 80 km/h | **0** | **0** |
| Gated @0.45 g | 0.1 | 3.0 |

**Character of the 12 gated 0.32 g events (heuristic, no map):**  
motorbike 6× intersection-like, 2× noise-like, 1× other; car 1× intersection-like, 2× noise-like.  
Almost all at **20–40 km/h** (motorbike pairs); car sparse pairs also mostly &lt; 60 km/h. No highway-curve survivors.

### 5.4 Car vs motorcycle

| | Car | Motorbike |
|---|---|---|
| Longitudinal hard events today | Thresholds −0.30 g / +0.28 g | Distribution only (`thresholds: nil`) |
| GPS lateral event rate (gated 0.32 g) | Very low, mostly false | ~30× higher per km — urban turns look like “hard” corners |
| Recommendation if GPS-only were forced | Do not show events | Do not show events (even higher FP); distribution-only at most |

Separate thresholds cannot rescue GPS course: raising the bar kills the few survivors; lowering it floods intersections. Motorbike city geometry makes FP worse, not better calibration data.

### 5.5 What did help (still insufficient for product)

- Wrap-around handling: required (implemented).  
- Gap / segment break: required (same as `DrivingDynamics`).  
- CourseAcc + speedAcc gates: cut car FPs a lot; need codec v3.  
- EMA / multi-fix windows: modest further cut; remaining events still intersection/noise.  
- Min speed 20 km/h (architecture hypothesis): keeps crawl noise out; does not save highway signal.

---

## 6. Architecture proposal (before any implementation)

### 6.1 Hard Cornering product path

| Option | When | Store | UI |
|---|---|---|---|
| **A. Do not build (recommended now)** | No gyro decision | — | Keep Reference row; optional Developer shadow distribution only |
| **B. Gyro-gated inertial** | Owner accepts continuous motion for drives | Event summaries + `rulesVersion` after settle, *or* recompute if cheap | Same pattern as hard brake (confident only; skip passenger/bike; motorbike TBD on device data) |
| **C. GPS course events** | **Reject for product** | — | Would lie at junctions / roundabouts |

Gyroscope gate from architecture.md (≥ drop while `‖ω‖ > 1.0 rad/s` for phone handling) remains the right research next step **if** B is chosen — still needs device battery measurement.

### 6.2 Shared analytics pipeline (worth doing regardless)

Goal: one unpack → one offline analysis result → Detail + settle log + replay tests consume it.

```
TripSample[] (open track)
  └─ JourneyAnalytics.analyse(samples, vehicleClass, rulesVersion)  @concurrent
       single or few O(n) passes:
         TrackQuality
         RoutePoint walk (pace, stops, elevation, slow-moving, peak mark)
         DrivingDynamics (+ future Cornering if Option B)
       → JourneyAnalyticsResult
```

**Persist?**

| Keep recomputing (current policy) | Persist summary + version |
|---|---|
| Speed shares, elevation profile points, stop intervals, dynamics events for Detail | Only if measured cold-open cost on long drives (&gt;~1–2 s) becomes user-visible after unification still fails |
| If persist: store **counts / peak timestamps / coarse markers**, never smoothed tracks; bump `analytics_version`; invalidate on trim/edit/track change | Same ownership as `recorder_version` / enrichment ledger; **never sync** derived blobs |

Do **not** violate Derived insights: no second copy of per-fix accelerations in SQLite.

### 6.3 Suggested implementation order (when owner approves code)

1. Characterization tests + `task replay`-style `CORNERING|` shadow lines (distribution only) — optional, still no UI.  
2. Unify Detail builders into one `JourneyAnalytics` (refactor, same numbers).  
3. Product decision: gyro or abandon cornering events.  
4. Only then: thresholds, UI, docs/spec, `rulesVersion`.

---

## 7. Docs / code anchors

- `docs/architecture.md` — Algorithms (Change of speed, Cornering Reference), Derived insights, Complexity budget  
- `docs/specs/journey-detail.md` — Driving Pace, elevation, dynamics UI rules  
- `DrivingDynamics.swift` / `JourneyDetailDynamicsLoader.swift` / `JourneyDetailAnalysisBuilder`  
- Prior research already recorded: Cornering Reference (17 drives, 2026-11-08)

---

## 8. Not audited / limits

- No ground-truth IMU / OBD lateral reference on these drives.  
- No map matching of candidates to OSM junctions (coords intentionally not exported; heuristic context only).  
- Offline decoder is a Python reimplementation of `TrackCodec` (Apple zlib = raw DEFLATE); spot-checked point counts against `point_count`.  
- Production Swift / schema / UI untouched.

---

## 9. Follow-on (written 2026-11-24)

Expanded into **Journey Analytics Foundation** (not Detail-only):

- Architecture: [`../plans/journey-analytics-foundation.md`](../plans/journey-analytics-foundation.md)  
- Implementation phases: [`../plans/journey-analytics-foundation-implementation.md`](../plans/journey-analytics-foundation-implementation.md)  
- Foundation audit: [`2026-11-24-ios-journey-analytics-foundation-audit.md`](2026-11-24-ios-journey-analytics-foundation-audit.md)

GPS Hard Cornering UI remains **out of scope**; Core Motion yaw is a separate owner decision (D4).
