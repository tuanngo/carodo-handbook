# Audit: Journey Analytics Foundation (schema, consumers, pipelines)

**Date:** 2026-11-24  
**Repo:** `carodo-ios`  
**Status:** Foundation **built** (owner D1–D6). Phase 0–2 + Phase 4 docs done; Phase 3 **DEFERRED**;
Phase 5 follow-ups recorded (TD-104 backlog). Controlled perf baseline **accepted** (2026-11-25);
PV-50 open until Release/device. Detail Composition **008 Option A closed**.  
**Companion:** Hard Cornering GPS trial — [`2026-11-24-ios-hard-cornering-gps-audit.md`](2026-11-24-ios-hard-cornering-gps-audit.md).  
**Architecture / plan:** [`../plans/journey-analytics-foundation.md`](../plans/journey-analytics-foundation.md), [`../plans/journey-analytics-foundation-implementation.md`](../plans/journey-analytics-foundation-implementation.md), [`../plans/journey-analytics-foundation-controlled-bench/controlled-verification.md`](../plans/journey-analytics-foundation-controlled-bench/controlled-verification.md).

This audit expands the Journey Detail analytics look into a **foundation** for every track-derived insight before production. No production schema, UI or detection rules were changed.

---

## 1. Verdict

1. **Source of truth is clear and should stay:** GRDB owns vehicles, trips and GPS (`trip_points` → `trip_tracks`). Summary columns on `trips` are GPS-derived with `recorder_version`. Enrichment writes versioned **derived** tables. Insights that are “measurement of the track” are meant to recompute (Derived insights, `docs/architecture.md`).
2. **Consumers are many; pipelines are fragmented.** Detail, settle diagnostics, enrichment, Replay, Share, Map heat, narration, GPX import and `task replay` each unpack or walk tracks with their own entry points. Cold Detail alone multiplies O(n) passes.
3. **Persistence strategy is already selective** — do not default to new tables. Persist only when recompute cost, multi-consumer need or “year’s figures without GPS” justify it (passages, weather, new roads, narrative text already do).
4. **GPS-only Hard Cornering must not ship** (companion audit). Keep as Reference; reconsider only with inertial (gyro) evidence and a product battery decision.
5. **Foundation work is a refactor + versioning + lifecycle contract**, not a second telemetry store. Optional OBD / Core Motion are extension *seams*, not this build.

---

## 2. Schema and ownership (trip aggregate)

### 2.1 Tables touching trips

| Table | `DataOwnership` | Source of truth? | Lifecycle notes |
|---|---|---|---|
| `trips` | independent aggregate | **Yes** — identity, times, summary, simplified `route`, narrative*, feed, sync markers | `recording` → `completed` / `dropped` / `held`; trash; tombstone; hard erase |
| `trip_points` | **owned** | Live fixes only | CASCADE; emptied into track on complete |
| `trip_tracks` | **owned** | Packed raw samples (ADR 0004) | CASCADE; iCloud `CKAsset`; `.carodo` |
| `trip_gaps` | **derived** | Healed / tunnel / straight gaps | CASCADE; `rules_version`; rematch on bump |
| `trip_passages` | **derived** | Tunnel / toll passages | CASCADE; `RoadMatch.rulesVersion` |
| `trip_weather` | **derived** | Weather facts | CASCADE; ADR 0021 |
| `trip_new_roads` | **derived** | First-time road metres | CASCADE; heat index |
| `trip_enrichments` | **derived** | Ledger / backoff per step | CASCADE; ADR 0020 |
| `vehicle_logs` / `fuel_logs` `.trip_id` | **referencing** | Person’s logs | Survive trip delete (nulled / kept by policy) |
| `badge_unlocks.trip_id` | **referencing** | Milestone outlives drive | No FK; id kept |
| `trips.parent_id` | **referencing** | Joined parts | Soft link; sync order |

Registry: `DataOwnership.swift` + `DataOwnershipTests` (every `trip_id` / `vehicle_id` / `parent_id` must be classified).

### 2.2 What is *not* a second telemetry store

- No table of per-fix accelerations, smoothed speeds or lateral G.  
- `JourneyDetailCache` is **session memory** (capacity 6), not SQLite.  
- Tracking log (`tracking_events`) may hold Developer dynamics lines; not UI source of truth.

### 2.3 Version stamps already in use

| Stamp | Gates |
|---|---|
| `trips.recorder_version` | SummaryRefresh |
| `trip_gaps.rules_version` | GapHealing |
| RoadMatch / PlaceDetection / PlaceNaming / weather / JourneyFacts / NewRoads | Their enrichment rows |
| `DrivingDynamics.rulesVersion` | Log only — **not** stored on the trip |

**Gap:** no stamp for pace bands, elevation profile, stop intervals, Detail dynamics UI, SlowMoving.

### 2.4 Lifecycle events that must invalidate derived work

| Event | Today | Foundation must keep |
|---|---|---|
| Complete / settle | Pack track; onSettled diagnostics; enqueue enrichment | Same; analytics may run after settle off path |
| Launch recovery / SummaryRefresh | Re-derive summary if recorder stale | Invalidate any analytics stamp tied to track/summary |
| Gap heal / rematch | Rewrite gaps / passages | Recompute dependents that read healed geometry |
| Trim / split / wait-join / merge | Rewrite track + summary | Full analytics invalidate |
| GPX import / `.carodo` restore | Insert track; derive summary | Fresh analytics; never trust foreign derived blobs as gospel without version |
| Trash | Soft | Keep derived (still owned by row) |
| Hard delete / tombstone | `DataOwnership` purge lists | Every new derived table registered |
| Algorithm bump | Per-domain enrichment | Unified invalidation when a shared analytics version bumps |

---

## 3. Analytics consumers (beyond Journey Detail)

| Area | Runs when | Input | Persist |
|---|---|---|---|
| **Finish** | End drive | Live recorder → summary + simplify + pack | `trips.*`, `trip_tracks` |
| **Settle diagnostics** | `onSettled` | Packed samples | Motion columns; dynamics **log** |
| **EnrichmentScheduler** | Launch / foreground / journal | Track + gates | gaps, passages, places, weather, narrative, ledger |
| **JournalUpkeep** | Journal change | Summary + simplified routes | badges, `trip_new_roads` |
| **Journey Detail** | Open | `detailTrack` | Session cache only for pace/elevation/dynamics |
| **Replay / Recap / Camera** | Open / export | Samples + gaps → timeline | None |
| **Share card map / DriveShape** | On demand / publish | Track (privacy trim) | Publish payload shape only |
| **Map atlas / heat / footprint** | Map | **Simplified** routes | Memory / new-roads table |
| **Passport** | Open | **Summary columns** (+ regions) | None for analytics |
| **GPX import** | On demand | External samples | Track + SummaryRefresh |
| **DriveData / `task replay`** | Opt-in | Pulled DBs | Stdout only |
| **Live Activity / widgets** | Live | Session metrics | **No** track analytics |

Full inventory detail: architecture doc §3. Primitive callers cluster on `TripReplay`, `JourneyAnalysis`, `DrivingDynamics`, `TrackQuality`, province/passage helpers.

### Cold Detail duplication (measured structurally)

1. `TripReplay.analysisRoute` (metrics walk)  
2. `JourneyDetailAnalysisBuilder` (elevation, shares, stops, map + SlowMoving)  
3. `DrivingDynamics` + `TrackQuality` on raw samples  
4. Provinces: `RouteCells.chain` twice (`ProvincesCrossedSource`)  
5. Optional trim “left out” metrics walk  

Heavy work is mostly `@concurrent` (good). Cost is **multiplied passes**, not main-thread by default.

---

## 4. Hard Cornering (decision recorded)

See companion audit for numbers (35 journeys, ~874 km car / ~99 km moto).

| Decision | Rationale |
|---|---|
| **Do not ship GPS-only Hard Cornering or lateral G-force UI** | Course accuracy ~11–14° median; phantom `|aLat|` p90 ~12 m/s²; gated survivors are intersection/noise; **0** events ≥ 80 km/h |
| Keep architecture.md Cornering as **Reference** | Gyro gate still the research path |
| Motorbike | Even higher FP/km; stay distribution-only if anything |
| Reconsider when | (1) continuous yaw available for the drive, (2) battery cost measured on device, (3) owner P6/product approval, (4) calibration vs reference IMU/OBD optional |

---

## 5. Gaps the foundation must close

| # | Gap | Risk if ignored |
|---|---|---|
| G1 | No single `JourneyAnalytics` result type | Detail / narration / settle / replay diverge |
| G2 | No unified analytics `rulesVersion` for recompute-only insights | Silent drift when algorithms change |
| G3 | Duplicate unpack / chain / walk | Cold open cost on long drives; battery heat |
| G4 | Lifecycle invalidation not named for analytics | Stale session cache or future persisted facts after trim/merge |
| G5 | Multi-source provenance incomplete | `trip_points.source` not in packed track (telemetry readiness); OBD must never become GPS |
| G6 | Journey Detail composition 008 vs analytics foundation | Two refactors collide unless ordered |

---

## 6. Files read (representative)

`DataOwnership.swift`, `DatabaseManager.swift` (trip tables), `docs/architecture.md` (Derived insights, Algorithms, Cornering Reference), `docs/data-model.md`, `docs/specs/journey-detail.md`, `JourneyDetail*Loader` / ViewModel / AnalysisBuilder, `DrivingDynamics.swift`, `EnrichmentScheduler` path (via docs + plans), `SummaryRefresh`, `TripReplay`, Hard Cornering offline trial results, `vehicle-telemetry-readiness.md`, `persistence-ownership-audit.md`, `driving-dynamics-shadow.md`, Journey Detail composition plans README.

---

## 7. Non-goals of this audit

- Implementing the pipeline or any schema.  
- Shipping Hard Cornering, OBD, or continuous Core Motion.  
- Changing enrichment provider gates (ADR 0020 stays).  
- Rewriting Journey Detail UI composition (separate plans folder; coordinate only).
