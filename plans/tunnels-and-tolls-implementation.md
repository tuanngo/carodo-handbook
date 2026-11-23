# Tunnels and Toll Stations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every drive knows the tunnels and toll stations it passed (which, when, how), stored once
as facts; a GPS gap inside a tunnel is drawn along the tunnel; Journey Detail, Replay and the video
show them.

**Architecture:** `carodo-geodata` builds two format-1 layers from OSM tags (`vn-tunnels` lines,
`vn-tolls` points), copied into `Carodo/Resources/Geo/`. On the device, `GeoLayer` decodes them,
`NearRouteIndex` (beside `BoundaryIndex`) answers "which features lie within d metres of this
segment", `PassageAnalysis` (pure) turns a track into passages, `GapHealing` fills tunnel gaps
(`trip_gaps.status = 'tunnel'`), and the `road_match` enrichment stores passages in `trip_passages`.
Screens read the rows.

**Tech Stack:** Node ≥ 22 (`node:test`, no new package) in `carodo-geodata`; Swift 6, GRDB, XCTest,
SwiftUI + MapKit in `carodo-ios`.

**Spec:** [`tunnels-and-tolls.md`](tunnels-and-tolls.md) (approved 2026-11-23). Read it first.

## Global Constraints

- Nothing leaves the device to find a passage (P5, P7); no coordinate, name or time of a passage in
  a log line (P5, P9); tracking-log fields classified in `DiagnosticsLogFormat`.
- Units SI at rest: `at` UTC epoch `REAL`, `stopped_s`, `min_speed_mps`, `length_m` (P3).
- Stored raw values never renamed: `trip_gaps.status` `tunnel`; `trip_passages.kind` `tunnel`,
  `toll`; `way_through` `stopped`, `slowed`, `through`; `EnrichmentKind.roadMatch = "road_match"`.
- Schema edited in `v1_initial` (pre-release, iOS invariant 6); reinstall to pick it up.
- A country with no layer shows nothing; a layer that fails to load shows nothing (never "no
  tolls", "Unknown is not zero").
- Shown only to the person: never on a share card, the Feed, a GPX export or the backend.
- Test fixtures synthetic: coordinates near, never on, a real track; real drives only in opt-in
  `CarodoTests/DriveData` tests reading `drive-data/`.
- Copy in `Journeys.xcstrings` (English + Vietnamese, comment, `screen.element` keys); markers only
  from `DesignSystem` (docs/design-system.md#map-markers--one-source).
- Done per task: `task format`, `task lint`, `task warnings`, `task test` pass; screenshots for a
  change on screen (Light, Dark, xxxLarge, Vietnamese). Commits lowercase conventional, own paths
  only, no AI attribution (P8).

## Review Focus

1. **A station on a parallel road or ramp** (the car 25 m away on the mainline at 30 m/s): no
   passage unless within `passM`; Task 5 pins both sides with a frontage-road fixture.
2. **One station, two OSM clusters** (Quốc lộ 51): one passage per crossing; Task 2's build check
   and Task 5's re-arm test pin it.
3. **A trimmed, merged or split drive** keeps passages of the old track: `road_match` is forgotten
   wherever `weather` is, and when gaps are re-saved; Task 7 tests trim and join.
4. **A tunnel gap whose ends are near the wrong tube** (twin bores): the tube in the drive's
   direction only; Task 6 tests both directions on a two-tube fixture.
5. **A layer rebuilt with a station removed** (its `feature_id` gone): the row is dropped at the next
   `road_match`, and a row whose id is not in the loaded layer is never shown; Task 8 tests it.

---

### Task 1: `vn-tunnels` layer in carodo-geodata

**Files:**
- Modify: `carodo-geodata/build.mjs` (dispatch on `catalogue.geometry`: polygon as today, `line`, `point`)
- Create: `carodo-geodata/lib/osm.mjs` (pure: `joinWays`, `lengthM`, `roundCoord`), `carodo-geodata/lib/osm.test.mjs`
- Create: `carodo-geodata/layers/vn-tunnels/catalogue.json`
- Modify: `carodo-geodata/README.md` (layers table; `line`/`point` geometry shapes; build), `package.json` (`"test": "node --test lib/"`)
- Output: `carodo-geodata/dist/vn-tunnels.json`

**Interfaces:**
- Produces: format-1 feature `{ id: "way/<first way id>", kind: "tunnel", name: {vi, en}, shortName: {vi, en}, lengthM, oneway: bool, bbox, geometry: { type: "line", lines: [[[lon, lat], …]] } }`.
- Catalogue keys: `geometry: "line"`, `source.kind: "overpass"`, `source.query` (the Overpass QL),
  `minLengthM: 300`, `checks: [{ what, lon, lat, expectNameContains }]`, `deny: [ids]`.

- [ ] **Step 1: Write failing tests** in `lib/osm.test.mjs`: `joinWays` joins `[A→B, B→C]` sharing node B into one line `A→B→C`; does not join two ways sharing a node but with different `name` (two tunnels meeting); keeps two oneway tubes as two features; `lengthM` of a 0.01° meridian step ≈ 1,105.7 m (±1 m); `roundCoord(106.123456789) === 106.12346`.
- [ ] **Step 2: Run** `cd carodo-geodata && npm test`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement `lib/osm.mjs`**; source filter in the catalogue query: `way["tunnel"="yes"]["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential)(_link)?$"](area.vn); out tags geom;` Name order: `tunnel:name`, `name`, then the road's `ref` ("Hầm QL1"); `en` from `name:en` / `tunnel:name:en`, else the `vi` name.
- [ ] **Step 4: Run** `npm test`. Expected: PASS.
- [ ] **Step 5: Build** with a User-Agent and backoff on 429/502/504 (Overpass is shared): `node build.mjs vn-tunnels --refetch`. Checks (write nothing unless all pass): every feature named, ids unique, all inside Vietnam's box `[102.1, 8.1, 109.5, 23.4]`, every `lengthM ≥ 300`, each catalogue check point within 100 m of a feature whose name contains `expectNameContains`. One check point is synthetic, 50 m off the tunnel the owner drove at about 11.40° N 108.76° E (S1 names it). Expected: `dist/vn-tunnels.json: N features …; checks passed`.
- [ ] **Step 6: Report** in the spec's §3 (feature count, named count, bytes, the 20 longest with names). Commit in carodo-geodata: `feat(tunnels): vietnam's road tunnels from openstreetmap, line features`.

### Task 2: `vn-tolls` layer in carodo-geodata

**Files:**
- Modify: `carodo-geodata/lib/osm.mjs` (+ `clusterStations`), `lib/osm.test.mjs`
- Create: `carodo-geodata/layers/vn-tolls/catalogue.json`; Output: `dist/vn-tolls.json`
- Modify: `carodo-geodata/README.md`

**Interfaces:**
- Produces: feature `{ id: "node/<lowest booth id>" | "way/<id>", kind: "toll", name, shortName, bbox, geometry: { type: "points", points: [[lon, lat], …] } }` (every booth; Ruling in the ledger, Task 2).

- [ ] **Step 1: Failing tests:** `clusterStations` merges booths of one name (any case) ≤ 2 km apart into one station, every booth a point; keeps two same-named stations 3 km apart; merges two names whose booths stand ≤ 60 m apart, under the station's own name, then the most booths; merges unnamed booths ≤ 150 m and drops them; takes `rename` by id; `id` is the lowest OSM id; `"Trạm Thu phí Long Phước"` gives `shortName.vi` `"Long Phước"`.
- [ ] **Step 2: Run** `npm test`. Expected: FAIL.
- [ ] **Step 3: Implement**; query: `(node["barrier"="toll_booth"](area.vn); way["barrier"="toll_booth"](area.vn); node["highway"="toll_gantry"](area.vn);); out center tags;`.
- [ ] **Step 4: Run** `npm test`. Expected: PASS.
- [ ] **Step 5: Build** `node build.mjs vn-tolls --refetch`. Extra check: no two stations sharing a name within 2 km (a split station). Synthetic check points 20 m off Long Phước and Quốc lộ 51 each match one station.
- [ ] **Step 6: Measure** (scratchpad script, not committed): every station within 40 m of a fix in `drive-data/`'s latest database; expected the six named in spec §3, Quốc lộ 51 once per crossing. Report counts, bytes and the result in spec §3; commit in carodo-geodata: `feat(tolls): vietnam's toll stations from openstreetmap, one point per station`.

### Task 3: Decode line and point layers, bundle them

**Files:**
- Modify: `Carodo/Core/Geodata/GeoLayer.swift`, `Carodo/Core/Geodata/BoundaryIndex.swift` (polygon features only), `Carodo/App/DependencyContainer.swift` (one `GeoLayers`)
- Create: `Carodo/Core/Geodata/GeoLayers.swift`
- Create: `Carodo/Resources/Geo/vn-tunnels.json`, `Carodo/Resources/Geo/vn-tolls.json` (copied from `carodo-geodata/dist/`, unchanged)
- Test: `CarodoTests/Core/Geodata/GeoLayerTests.swift`
- Docs: `docs/architecture.md#geodata-layers` (two rows)

**Interfaces:**
- Produces: `nonisolated struct GeoLayers: Sendable { init(bundle: Bundle = .main); func load(_ name: String) async throws -> GeoLayer }` in `Carodo/Core/Geodata/GeoLayers.swift`: **the one place that decides where a layer is read from** (the bundle today; a downloaded file with a newer valid version once the server packs exist, geodata-osm.md §3, with nothing else changing). `DependencyContainer` creates one and passes its `load` to `ProvinceBoundaries` and `RoadLayers`; nothing else calls `GeoLayer.bundled`. One file per layer, named `<region>-<layer>` (`vn-provinces`, `vn-tunnels`, `vn-tolls`), never one file per region: each layer is rebuilt, versioned and re-matched on its own (owner question, 2026-11-23).
- Produces: `nonisolated enum GeoGeometry: Sendable { case polygons([GeoPolygon]); case lines([[SIMD2<Double>]]); case points([SIMD2<Double>]) }`; `GeoFeature.geometry: GeoGeometry` (replacing `polygons`; `GeoFeature.polygons` stays as a computed `[GeoPolygon]`, empty for others); `GeoFeature.lengthM: Double?`, `oneway: Bool`; `GeoLayer.version` parsed by `GeoLayer.versionNumber: Int` (`"2026-11-23"` → `20261123`).

- [ ] **Step 1: Failing tests:** `testDecodesLineFeature` (box from its points, `lengthM` read); `testDecodesPointsFeature` (every booth); `testRefusesLineWithOnePoint` → `.damaged`; `testRefusesPointsEmptyOrOffEarth` → `.damaged`; `testUnknownGeometryType` → `.unsupportedGeometry`; `testVersionNumber` (`20261123`; a malformed version → `.damaged`); `testBundledTunnelsAndTollsDecode` (the two bundled files decode through `GeoLayers.load`, every id unique); `testGeoLayersMissingLayerThrows` (`.missing`); `BoundaryIndexTests` still pass with a mixed layer (non-polygon features ignored).
- [ ] **Step 2: Run** `task test` (only `GeoLayerTests`, `BoundaryIndexTests`). Expected: FAIL.
- [ ] **Step 3: Implement**; bounds as today (each coordinate on the Earth, a line ≥ 2 points, `points` ≥ 1, `lengthM` finite ≥ 0).
- [ ] **Step 4: Run** the same. Expected: PASS. Then `task test` (all).
- [ ] **Step 5: Commit** `feat(geodata): bundle vietnam's tunnels and toll stations, line and point features`.

### Task 4: `NearRouteIndex` and the shared loader

**Files:**
- Create: `Carodo/Core/Geodata/NearRouteIndex.swift`, `Carodo/Core/Geodata/RoadLayers.swift`
- Test: `CarodoTests/Core/Geodata/NearRouteIndexTests.swift`, `CarodoTests/Core/Geodata/RoadLayersTests.swift`
- Modify: `Carodo/App/DependencyContainer.swift` (one `RoadLayers`, like `provinceBoundaries`); `docs/architecture.md#algorithms--one-per-problem` (row "Features near a route: a grid of 0.01° cells, segments filed in every cell they reach, linear in the fixes")

**Interfaces:**
- Produces: `nonisolated struct NearRouteIndex: Sendable { init(layer: GeoLayer); func features(near a: SIMD2<Double>, _ b: SIMD2<Double>, withinM: Double) -> [NearFeature] }` where `nonisolated struct NearFeature: Sendable { let feature: GeoFeature; let distanceM: Double; let fraction: Double /* along a→b of the closest approach, 0…1 */; let featureFraction: Double /* along a line feature, 0…1; 0 for a point */ }`. Coordinates `x` longitude, `y` latitude (as `GeoPolygon`); distances through `LocalProjection`.
- Produces: `actor RoadLayers { init(load: @escaping @Sendable (String) async throws -> GeoLayer = { try await GeoLayer.bundled($0) }); func tunnels() async -> NearRouteIndex?; func tolls() async -> NearRouteIndex?; func version() async -> Int? /* max versionNumber of the two, nil if either failed */ }`, one load each, a failure kept (as `ProvinceBoundaries`).

- [ ] **Step 1: Failing tests:** a point feature 29 m off a segment is returned `withinM: 30`, at 31 m not; `fraction` 0.5 for a point beside the segment's middle; a line crossing the segment returns distance 0; a segment spanning three cells finds a feature in the middle cell; a far feature is never returned; a 300 km synthetic route of 15,000 segments against 400 points runs in under 50 ms in a Debug Simulator build (`measure`, opt-in `Performance`); `RoadLayers` loads once for concurrent callers and keeps a failure (`load` counted).
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement**; cells keyed `(Int(floor(lon/0.01)), Int(floor(lat/0.01)))`; a query visits the cells of the segment's box grown by `withinM`.
- [ ] **Step 4: Run** `task test`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(geodata): features near a route, indexed on a grid`.

### Task 5: `PassageAnalysis` — what a track passed (pure)

**Files:**
- Create: `Carodo/Core/Domain/Journey/Passage.swift` (the values), `Carodo/Core/Geodata/PassageAnalysis.swift`
- Test: `CarodoTests/Core/Geodata/PassageAnalysisTests.swift`; opt-in `CarodoTests/DriveData/PassageDriveDataTests.swift`

**Interfaces:**
- Consumes: `NearRouteIndex`, `TripSample`, `TripGap`.
- Produces:
  - `nonisolated struct Passage: Equatable, Sendable { enum Kind: String, Sendable { case tunnel, toll }; enum WayThrough: String, Sendable { case stopped, slowed, through }; let kind: Kind; let featureID: String; let at: Date; let wayThrough: WayThrough?; let stoppedS: TimeInterval?; let minSpeedMps: Double?; let lengthM: Double? }`
  - `nonisolated enum PassageAnalysis { struct Configuration: Equatable, Sendable { var tollMarginM = 30.0; var wayWindowM = 300.0; var stoppedSpeedMps = 1.0; var stoppedMinS: TimeInterval = 3; var slowedShare = 0.5; var rearmM = 1_000.0; var maximumAccuracyM = 50.0; var tunnelCoverM = 30.0; var tunnelCoverShare = 0.8 }; static let version = 1; static func passages(samples: [TripSample], gaps: [TripGap], tunnels: NearRouteIndex?, tolls: NearRouteIndex?, configuration: Configuration = .init()) -> [Passage] }` — in time order; `@concurrent` entry `static func passagesOffMain(...) async -> [Passage]` for callers on the main actor (R6).
  - Rules (spec 5.2): a toll passage when a segment between two fixes (or a gap road) comes within `tollMarginM` of one of the station's booths; `at` interpolated at `fraction`; way through from the speeds within `wayWindowM` along the route either side: `stopped` (≤ `stoppedSpeedMps` for ≥ `stoppedMinS`, or a silent stop; `stoppedS` its length), else `slowed` (min < `slowedShare` × the speed at `wayWindowM` before; `minSpeedMps`), else `through`; `wayThrough = nil` when the closest fixes are worse than `maximumAccuracyM` or the closest approach is inside a gap. One passage per station until the track has been `rearmM` away. A tunnel passage for each `trip_gaps` row with status `tunnel` (`at` = the gap's start, `lengthM` = its distance), or where fixes stay within `tunnelCoverM` of the tunnel over ≥ `tunnelCoverShare` of its length (`at` = the first such fix).

- [ ] **Step 1: Failing tests** (synthetic tracks at 1 Hz, built by a helper in `CarodoTests/Support`): `testTollThroughAtSpeed` (28 m/s steady → `.through`, `at` within 0.1 s of the crossing); `testTollStoppedThirtyFiveSeconds` (→ `.stopped`, `stoppedS` 35 ± 1); `testTollSlowed` (20 → 7 m/s → `.slowed`, `minSpeedMps` 7); `testTollStanding2_9sIsNotStopped` and `testTollStanding3sIsStopped` (both sides of `stoppedMinS`); `testFrontageRoad` (a booth 29 m off → passed; 31 m → none); `testInterchangeMainline` (booths on two ramps 1 km apart, the mainline between them 300 m from each → none); `testRearm` (the track leaves a station 600 m and comes back → one passage; 1,200 m and back → two); `testBadAccuracyUnknownWay` (`wayThrough == nil`, passage kept); `testTunnelFromTunnelGap`; `testTunnelWithGPSInside` (80 % covered → passage; 79 % → none); `testNoLayersNoPassages`; `testOrderedByTime`.
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `task test`. Expected: PASS.
- [ ] **Step 5: Opt-in drive-data test**: prints every passage of the latest pulled database (ids, local times, way through; never committed output) and asserts the six stations of spec §3 are found on the drives of 30 Oct, 1 Nov and 20 Nov, Quốc lộ 51 once per crossing. Run it (`task test` with the DriveData plan, as `DriveDataReplayTests` are run) and record the result in spec §3.
- [ ] **Step 6: Commit** `feat(journeys): the tunnels and toll stations a drive passed, worked out on the device`.

### Task 6: Tunnel gaps in `GapHealing`

**Files:**
- Modify: `Carodo/Core/Recording/GapHealing.swift`, `Carodo/Core/Repositories/TripStores.swift:259` (`Status` + `tunnel`), `Carodo/Core/Persistence/GRDBJourneyRepository+Recording.swift` / `+Derived.swift` (`tripsNeedingGapCheck` also returns trips whose gaps are `straight` or `healed` under a version < 4), `Carodo/Core/Recording/EnrichmentScheduler.swift` (`routeGaps` passes `await roadLayers.tunnels()`), `Carodo/Core/Persistence/DatabaseManager.swift` (only if `trip_gaps.status` has a CHECK)
- Modify: `Carodo/Core/Replay/ReplayTimeline.swift` and every `switch` on `TripGap.Status` (a `tunnel` gap plays and derives like `healed` in the app)
- Test: `CarodoTests/Core/Recording/GapHealingTests.swift`; opt-in DriveData check
- Docs: `docs/tracking.md` (Gap healing: the tunnel rule, version 4), `docs/data-model.md` (`trip_gaps.status`)

**Interfaces:**
- Consumes: `NearRouteIndex` (tunnels).
- Produces: `static func tunnelGap(for candidate: Candidate, tunnels: NearRouteIndex, maxSpeedMps: Double) -> TripGap?` — the gap's start within 150 m + accuracy of one end of a tube, its end within 150 m + accuracy of the other, the tube's direction (a `oneway` tube's first point is its entry) matching the drive's; the road = start fix → entry portal → the tube's points → exit portal → end fix, timed evenly over the gap; accepted by `gap(for:)`'s tests (≥ 0.9 × straight, ≤ 2.5 × + 500 m, drivable under `maxSpeedMps`). `run(..., tunnels: NearRouteIndex?)`: a candidate with a tunnel gap asks Apple nothing. `GapHealing.version = 4`.
- Limit stated in docs: the gap pass runs as today (on screen, the router present), so a tunnel gap is filled in that pass, not offline.

- [ ] **Step 1: Failing tests:** `testTunnelGapFollowsTube` (status `.tunnel`, distance = road length, no router call: the fake router counts zero); `testTwinBoresTakeTheDrivesDirection` (north-bound gap takes the north-bound tube; reversed takes the other); `testEndTooFarFromPortalAsksApple` (151 m + accuracy → router called); `testStraightGapOfVersion3CheckedAgain` and `testTunnelGapNotCheckedAgainAtVersion4`; `testSummaryRederivedForTunnelGap` (distance includes the tube); a ReplayTimeline test: a `tunnel` gap plays as `.estimated` along its road under `.healed` roads.
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `task test`. Expected: PASS. Opt-in DriveData: the gaps of trips `9E65BC25…` and `10A8F867…` become `tunnel`, each ~2 km along the tunnel (a copy of the database, never the original).
- [ ] **Step 5: Commit** `feat(tracking): a gps gap inside a tunnel follows the tunnel, offline map data`.

### Task 7: `trip_passages` and the `road_match` enrichment

**Files:**
- Modify: `Carodo/Core/Persistence/DatabaseManager.swift` (`v1_initial`: table after `trip_weather`), `Carodo/Core/Persistence/DataOwnership.swift` (`.derived` reference; the local-only list), `Carodo/Core/Domain/Journey/TripEnrichment.swift` (`case roadMatch = "road_match"`), `Carodo/Core/Persistence/GRDBJourneyRepository+Enrichments.swift` (`forgetEnrichments` deletes `trip_passages` when `.roadMatch` is in `kinds`), every `forgetEnrichments` call that lists `.weather` also lists `.roadMatch` (`+Joins.swift:156,200`, `+Edits.swift:294,343`, `GRDBCloudSyncStore.swift:333`), `saveGaps` forgets `.roadMatch` for its trip
- Create: `Carodo/Core/Persistence/GRDBJourneyRepository+Passages.swift`, `Carodo/Core/Recording/RoadMatch.swift`
- Modify: `Carodo/Core/Repositories/TripStores.swift` (`TripPassageStore`), `Carodo/Core/Recording/EnrichmentScheduler.swift` (a local step after `routeGaps`, run on and off screen; `Pass.passages: Step?`), the tracking-log format (`DiagnosticsLogFormat`: `passages=N` shared, a count only)
- Test: `CarodoTests/Core/Persistence/TripPassagesStoreTests.swift`, `CarodoTests/Core/Recording/RoadMatchTests.swift`, `DatabaseManagerTests` (migrator on an in-memory `DatabaseQueue`), `DataOwnershipTests`
- Docs: `docs/data-model.md` (`trip_passages`; the rule "one table per shape of fact: one row per trip, geometry, moments along the route; what they share is the ledger and `DataOwnership`"), `docs/tracking.md` (the enrichment step)

**Interfaces:**
- Schema: `trip_passages (trip_id TEXT NOT NULL REFERENCES trips(id) ON DELETE CASCADE, sequence INTEGER NOT NULL, kind TEXT NOT NULL, feature_id TEXT NOT NULL, layer_version INTEGER NOT NULL, at DOUBLE NOT NULL, way_through TEXT, stopped_s DOUBLE, min_speed_mps DOUBLE, length_m DOUBLE, PRIMARY KEY (trip_id, sequence)) WITHOUT ROWID`; `CREATE INDEX trip_passages_on_kind_at ON trip_passages(kind, at)`.
- `nonisolated protocol TripPassageStore: Sendable { func tripsAwaitingRoadMatch(below version: Int, gapsAtLeast: Int, limit: Int, now: Date) async throws -> [UUID]; func savePassages(_ passages: [Passage], layerVersion: Int, journey id: UUID, version: Int, at: Date) async throws; func passages(forJourney id: UUID) async throws -> [Passage]?  /* nil: not matched yet */; func passageCounts(kind: Passage.Kind, from: Date, to: Date) async throws -> (passages: Int, features: Int) }`.
- `RoadMatch.version(layers: Int) -> Int` = `PassageAnalysis.version * 100_000_000 + layers` (a new rule or a rebuilt layer re-runs every drive through the ledger's `rules_version`). `RoadMatch.run(store:, layers: RoadLayers, limit: 20, now:) async throws -> (stored: [UUID], passages: Int)`: due = completed, not trashed or deleted, `gap_route` done at `GapHealing.version` or more, `road_match` not done at the current version; reads the track and gaps (`track(forJourney:)`), `PassageAnalysis.passagesOffMain`, saves in one transaction with `recordEnrichmentDone(.roadMatch…)`. Layers unreadable: nothing runs, nothing recorded.

- [ ] **Step 1: Failing tests:** migrator creates `trip_passages` with its index; `savePassages` replaces a trip's rows and records the ledger in one transaction; a trip deleted meanwhile keeps nothing; `passages(forJourney:)` is nil before the match, `[]` after a match with none; trim (`+Edits`) and join (`+Joins`) forget them; re-saved gaps forget them; `passageCounts(.toll, from: 1 Jan, to: 31 Dec)` counts passages and distinct stations; `RoadMatch.run` waits for `gap_route`, skips when layers fail, re-runs on a new layer version; `DataOwnership` classifies the table (its test fails until it does).
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `task test`. Expected: PASS. Reinstall on the Simulator (schema), `task pull-db` first on the device.
- [ ] **Step 5: Commit** `feat(journeys): keep each drive's tunnel and toll passages, matched once offline`.

### Task 8: Journey Detail — map, timeline, callouts

**Files:**
- Create: `Carodo/DesignSystem/Components/PassageMapMarkers.swift` (`TunnelMapMarker`, `TollMapMarker`: discs as `StopMapMarker`, glyphs from SF Symbols chosen in review), previews in `Carodo/Previews/DesignSystem/PassageMapMarkers+Previews.swift`
- Create: `Carodo/Features/Journeys/ViewModels/Detail/JourneyPassageLine.swift` (a passage + its layer feature → the line's words)
- Modify: `JourneyDetailViewModel.swift` (load passages with the page; drop a row whose `feature_id` is not in the loaded layer), `JourneyMapPoint`/`JourneyMapPin*` (passage points; a tunnel's route stretch styled by `JourneyRouteLine`), the timeline section (passages in time order with the stops; a stop inside a station's `wayWindowM` is the station's line), `Journeys.xcstrings`
- Test: `CarodoTests/Features/Journeys/JourneyPassageLineTests.swift`, `JourneyDetailViewModelTests`
- Docs: `docs/specs/journey-detail.md` (Route timeline, Points on the map), `docs/design-system.md` (Map markers), `docs/copy-and-localization.md` (glossary: tunnel / hầm, toll station / trạm thu phí)

**Interfaces:**
- Consumes: `TripPassageStore.passages(forJourney:)`, `RoadLayers` (names by id).
- Copy (English / Vietnamese, final wording in review): `journeyDetail.passage.toll` "%name% toll station · %time%" / "Trạm thu phí %name% · %time%"; `.stopped` "stopped %duration%" / "dừng %duration%"; `.slowed` "slowed to %speed%" / "giảm tốc còn %speed%"; `.through` "drove through" / "chạy thẳng qua"; `.tunnel` "Through %name% · %distance%" / "Qua %name% · %distance%"; `.tunnelNoGPS` "no GPS inside" / "không có GPS trong hầm".

- [ ] **Step 1: Failing tests:** the line for each way through (incl. `nil`: name and time only); a stop of 35 s at Long Phước folds into the station's line; a row whose feature is gone is not shown; passages nil (not matched) shows nothing and never "no tolls"; time in the drive's own time zone.
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `task test`. Expected: PASS.
- [ ] **Step 5: Screenshots** on the owner's restored `.carodo` (Simulator, `-carodo.debugRestoreBackup`; kept in the scratchpad, a real route never committed): the 1 Nov drive, Light, Dark, xxxLarge, Vietnamese, map and timeline. Owner reviews before commit (UI taste).
- [ ] **Step 6: Commit** after the owner's review: `feat(journeys): tunnels and toll stations on the journey map and timeline`.

### Task 9: Replay and the video

**Files:**
- Modify: `Carodo/Core/Replay/ReplayTimeline.swift` (`.recorded` roads: a `tunnel` gap plays along its road; a `healed` gap stays a straight glide), `Carodo/Features/Journeys/ViewModels/Replay/ReplayViewModel.swift` and the export model (the name of the tunnel or station while the wheel passes it, from `passages`)
- Test: `CarodoTests/Core/Replay/ReplayTimelineTests.swift`, `CarodoTests/Features/Journeys/ReplayViewModelTests.swift`
- Docs: `docs/specs/replay.md`, `docs/specs/share.md` (the video across a tunnel)

**Interfaces:**
- Consumes: `TripGap.Status.tunnel`, `TripPassageStore.passages(forJourney:)`.
- Produces: `ReplayViewModel.passing: Passage?` — the passage whose stretch holds the playhead (a toll: ± 150 m along the route; a tunnel: its road).

- [ ] **Step 1: Failing tests:** `.recorded` plays a `tunnel` gap along its road (keyframes inside the tube), a `healed` gap straight; `passing` is the station at its moment and nil 200 m after; the tunnel's name for the whole road.
- [ ] **Step 2: Run** `task test`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `task test`. Expected: PASS. Screenshots of Replay in the tunnel and at a station; a short exported video checked by eye.
- [ ] **Step 5: Commit** after the owner's review: `feat(replay): a tunnel plays along it and names it, in the app and the video`.

---

## After the plan

- `plans/technical-debt.md`: when layers come from the server, a new tunnel layer version must
  re-check gaps too (`GapHealing` keys on its own version only today); unnamed stations left out (V1); the gap pass not offline; the
  thresholds as hypotheses (`docs/tracking.md`); the Passport's year figures (own plan, reading
  `passageCounts`).
- Device checks still required: a drive through a tunnel and a toll station recorded on the
  iPhone after the change, read on Journey Detail and Replay.
