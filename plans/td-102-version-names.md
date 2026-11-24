# TD-102: one kind of version, schema first — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

Status: **Done** (2026-11-24): carodo-ios `e0341f3`, `3fed0ba`, `e2dfa97`, and `4643d31` from the whole-branch review (the pin test now fails new layer builds under an old `RoadMatch.rulesVersion`). Ruling: `RoadMatch.rulesVersion` took over `PassageAnalysis.version` (3) with its history, not 1.

**Goal:** Every rules stamp is named, valued and spelled one way in the schema, the values and Swift, so a rebuilt geodata layer can never "match nothing again" and a reader never takes one kind of version for another.

**Architecture:** Three commits in the order TD-102 sets: (1) the naming rule written down and `trip_passages.layer_version` dropped, (2) `RoadMatch` gets one small hand-bumped integer with the bundled layers' dates pinned by a test, (3) the Swift constants become `rulesVersion`. Pre-release, so `v1_initial` is edited in place (iOS invariant 6); DEBUG `eraseDatabaseOnSchemaChange` resets every development database on the first run of commit 1.

**Tech Stack:** Swift 6, GRDB, XCTest.

**Spec:** `carodo-handbook/plans/technical-debt.md` TD-102; `carodo-ios/docs/data-model.md` (Naming, the tables).

## Audit: what the code does today

Files read: `Carodo/Core/Persistence/DatabaseManager.swift` (`v1_initial`), every `GRDBJourneyRepository+*.swift` and `GRDBCloudSyncStore.swift`/`GRDBBackupStore.swift` query on a version column, `Core/Recording/{RoadMatch,GapHealing,RouteRecorder,PlaceNaming}.swift`, `Core/Geodata/{RoadLayers,GeoLayer,PassageAnalysis}.swift`, `Core/Narrative/{JourneyFacts,JourneyNarration}.swift`, `Core/Domain/Journey/DrivingDynamics.swift`, `Core/Journal/JourneyMapSnapshotService.swift`, `Core/Repositories/TripStores.swift`, the tests and docs that name these columns.

- **Schema.** `trips` holds three stamps: `places_version` (`PlaceNaming.rulesVersion`), `narrative_version` (`JourneyFacts.version`), `recorder_version` (`RouteRecorder.rulesVersion`). One stamp each: `trip_gaps`, `trip_new_roads`, `trip_enrichments`, `trip_weather`, `trip_passages` use `rules_version`. `trip_passages.layer_version` holds the layers' build dates summed (comment says "build date"); **nothing reads it** (only the insert in `+Passages.swift:45`). Formats: `trip_tracks.codec_version`, `sync_state.skipped_payload_version`. `data-model.md#naming` cites `lookup_version`, which no table has.
- **Not data names (checked).** No version column is a CloudKit field or part of the `.carodo` format: `backupTrip(_:)` maps named columns into `BackupTrip`, which has no rules stamp, and a restore writes `recorder_version = 0` (`+Backup.swift:106`). Only `codec_version` travels (`BackupTrip.Track.codecVersion`), and it stays. So the renames touch no format (iOS invariant 8).
- **Values.** Every rules version is a small integer except `RoadMatch.version(layers:)` = `PassageAnalysis.version × 100,000,000 + RoadLayers.version()` (two `GeoLayer.versionNumber` dates summed) = 340,522,246 today. `GeoLayer.versionNumber` is read only by `RoadLayers.version()`.
- **Swift names.** `version`: `GapHealing.version` (+ `leadInVersion`), `PassageAnalysis.version`, `DrivingDynamics.version`, `JourneyFacts.version`, `RoadMatch.version(layers:)`, `JourneyMapSnapshotService.version` (private). `rulesVersion`: `PlaceDetection`, `TripWeatherFacts`, `RouteRecorder`, `PlaceNaming`, `NewRoads`. Formats: `TrackCodec.version`, `BackupFile.version`, `BackupDocument.formatVersion`, `TripReport.formatVersion`, `GPXDocument.carodoFormatVersion`, `*.fileVersion`, `CloudRecordCoding.currentVersion`, `DiagnosticsLogFormat.version`.
- **Pulled databases.** `DriveDataReplayTests.swift:429` reads `recorder_version` from databases in `drive-data/`, which keep the old name.

## Owner decisions (each with a recommendation)

1. **The naming rule** (owner, 2026-11-24: the short rule). A rules stamp is `rules_version` in a table that holds one and `<subject>_version` where a table holds several (`trips`: `places_version`, `narrative_version`, `recorder_version`); a format is named by its format (`codec_version`, `skipped_payload_version`). No column is renamed; `data-model.md#naming` states the rule and loses `lookup_version`.
2. **`trip_passages.layer_version`** (owner, 2026-11-24: drop). Nothing reads it, and it would not serve downloaded layers either: the road match ledger is `trip_enrichments` (a drive with no passage has no `trip_passages` row), and a sum of two dates cannot say which layer changed. When layers come from the backend, the ledger records the layers' builds beside `rules_version` (an additive column then); recorded as a known limitation.
3. **The stored 340,522,246.** Recommended: `RoadMatch.rulesVersion = 1`, with **no "forget once" code**: commit 1 changes `v1_initial`, so the first DEBUG run of any build that has commit 2 erases the database (`eraseDatabaseOnSchemaChange`) and the old `road_match` rows go with it. The owner's iPhone: `task pull-db` before installing, journeys back from a `.carodo` or iCloud. This holds only while commits 1 and 2 ship together to a device; neither goes to TestFlight before the first-release migration review.

## Global Constraints

- Pre-release: edit `v1_initial` in place, never a new migration (carodo-ios AGENTS.md iOS invariant 6).
- No change to a CloudKit field, a `.carodo` key, a persisted enum raw value or a UserDefaults key (iOS invariant 8). `EnrichmentKind.roadMatch = "road_match"` stays.
- Formats keep their names: `codec_version`, `skipped_payload_version`, `TrackCodec.version`, `BackupFile.version`, every `formatVersion`/`fileVersion`, `CloudRecordCoding.currentVersion`, `DiagnosticsLogFormat.version`.
- Each commit: `task format`, `task lint`, `task warnings`, `task test` pass; its docs in the same commit; stage own paths only (another session is editing `HistoryAtlas*`, `MapAtlasViewModel`, `InfoPlist.xcstrings`, Journey Detail loaders).
- Commits: lowercase conventional, no AI attribution (P8).

## Review Focus

- A query string still naming `layer_version` fails only at run time: Task 1 ends with a grep returning nothing.
- A layer copied in from carodo-geodata without a bump: the pinned-dates test fails (Task 2).
- A bundled layer that cannot be read still matches nothing and records nothing (`RoadMatch.run` keeps its guard; existing `RoadMatchTests` cover it).
- A `gap_route` enrichment row and `trip_gaps` keep the same `GapHealing` value after the Swift rename (Task 3: rename only, values unchanged; existing `GapHealingTests` cover it).

---

### Task 1: Schema — the naming rule written, `layer_version` dropped (commit 1)

**Files:**
- Modify: `Carodo/Core/Persistence/DatabaseManager.swift` (`trip_passages`: drop `layer_version` and its comment)
- Modify: `Carodo/Core/Repositories/TripStores.swift:269`, `Carodo/Core/Persistence/GRDBJourneyRepository+Passages.swift:35-50`: `savePassages` loses `layerVersion:`; `Carodo/Core/Recording/RoadMatch.swift` stops passing it; every fake implementing `TripPassageStore`
- Modify tests: `CarodoTests/Core/Recording/RoadMatchTests.swift` (column list at 243, `save` helper and its callers)
- Docs: `docs/data-model.md` (Naming: the rule from decision 1, no `lookup_version`; the `trip_passages` table without `layer_version`, its intro: "a rebuilt layer or new rules match every drive again (`rules_version`)" stays)

**Interfaces:**
- Produces: `trip_passages` without `layer_version`; `TripPassageStore.savePassages(_ passages: [Passage], journey id: UUID, version: Int, claimedAt: Date, at: Date) async throws -> Bool`.

- [ ] **Step 1: Write the failing test** in `CarodoTests/Core/Persistence/DatabaseManagerTests.swift`: `testPassagesKeepNoLayerColumn` opens an in-memory `DatabaseQueue`, runs the migrator, asserts `trip_passages` columns contain `rules_version` and not `layer_version`.
- [ ] **Step 2: Run it, expect FAIL** (`task test` with `-only-testing:CarodoTests/DatabaseManagerTests`).
- [ ] **Step 3: Drop the column, the parameter and the test uses listed above.**
- [ ] **Step 4: Prove nothing is left:** `grep -rn -E "layer_version|layerVersion|lookup_version" Carodo CarodoTests docs` prints nothing.
- [ ] **Step 5: Checks:** `task format && task lint && task warnings && task test`, all pass.
- [ ] **Step 6: Commit** (own paths only): `refactor(persistence): drop trip_passages.layer_version; one naming rule for version columns`

### Task 2: Values — one small `RoadMatch` integer, layer dates pinned (commit 2)

**Files:**
- Modify: `Carodo/Core/Recording/RoadMatch.swift`: `static func version(layers:)` → `static let rulesVersion = 1` (bumped when `PassageAnalysis` changes or a layer is copied in), plus `static let layerBuilds = ["vn-tunnels": "2026-11-23", "vn-tolls": "2026-11-23"]`; `run` no longer asks `layers.version()`
- Modify: `Carodo/Core/Geodata/PassageAnalysis.swift`: drop `static let version` (folded into `RoadMatch.rulesVersion`; its history line moves there)
- Modify: `Carodo/Core/Geodata/RoadLayers.swift`: drop `version()`; `Carodo/Core/Geodata/GeoLayer.swift`: drop `versionNumber`, keep the date check in `decode` (a damaged header is still refused)
- Modify tests: `RoadMatchTests:91` (formula test replaced), `RoadLayersTests:51-62` (version tests removed), `GeoLayerTests:69` (asserts `version == "2026-11-23"` and a bad date still throws `.damaged`)
- Docs: `docs/data-model.md` (`trip_passages.rules_version` = `RoadMatch.rulesVersion`; "a rebuilt layer bumps it"), `docs/architecture.md#geodata-layers` (copying a layer in bumps `RoadMatch.rulesVersion` and its pinned date, the test enforces it; the pin holds for bundled layers only, a downloaded layer will record its build in the ledger)

**Interfaces:**
- Consumes: Task 1's `savePassages(_:journey:version:claimedAt:at:)`.
- Produces: `RoadMatch.rulesVersion: Int`, `RoadMatch.layerBuilds: [String: String]` (Task 3 keeps these names).

- [ ] **Step 1: Write the failing test** `RoadMatchTests.testBundledLayersAreThePinnedBuilds`: for each `(name, date)` in `RoadMatch.layerBuilds`, `try await GeoLayers().load(name).version == date`; and `RoadMatch.layerBuilds.keys == ["vn-tunnels", "vn-tolls"]` (a new layer read by `RoadLayers` must be pinned). Plus `testRulesVersionIsSmall`: `RoadMatch.rulesVersion < 1_000`.
- [ ] **Step 2: Run, expect FAIL** (no `layerBuilds`).
- [ ] **Step 3: Implement** as listed.
- [ ] **Step 4: Run `RoadMatchTests`, `RoadLayersTests`, `GeoLayerTests`, expect PASS.**
- [ ] **Step 5: Docs** as listed.
- [ ] **Step 6: Checks:** `task format && task lint && task warnings && task test`.
- [ ] **Step 7: Commit:** `refactor(geodata): one hand-bumped road match version, layer builds pinned by a test`

### Task 3: Swift names — every rules stamp is `rulesVersion` (commit 3)

**Files:**
- Modify: `GapHealing.version` → `rulesVersion`, `leadInVersion` → `leadInRulesVersion`; `DrivingDynamics.version` → `rulesVersion`; `JourneyFacts.version` → `rulesVersion`; `JourneyMapSnapshotService.version` → `rulesVersion`; every caller (Xcode-free: `grep -rn -E "(GapHealing|DrivingDynamics|JourneyFacts)\.version|leadInVersion"`, 26 hits in tests today)
- Keep: store parameter labels (`tripsNeedingNarrative(version:)`, `setNarrative(_:basis:version:forTrip:)`, `savePassages(…version:…)`, `tripsAwaitingRoadMatch(below:…)`): the argument names the constant; only their doc comments in `TripStores.swift` change to `rulesVersion`
- Docs: `docs/` mentions of `GapHealing.version`, `JourneyFacts.version`, `DrivingDynamics.version`, `PassageAnalysis.version` (grep), `tracking.md` dynamics row

**Interfaces:**
- Consumes: Task 2's `RoadMatch.rulesVersion`.
- Produces: no new behaviour; values unchanged (`GapHealing.rulesVersion = 5`, `leadInRulesVersion = 3`, `DrivingDynamics.rulesVersion = 2`, `JourneyFacts.rulesVersion = 1`, snapshot `rulesVersion = 9`).

Not renamed (data names or formats): `NarrativeBasis.version` (a JSON key stored in `narrative_basis`), the tracking log's `version=` field (read by `task replay`), every format constant listed in Global Constraints.

- [ ] **Step 1: Rename; build** (`task build`): the compiler is the test for a rename.
- [ ] **Step 2: Prove nothing is left:** `grep -rn -E "(GapHealing|PassageAnalysis|DrivingDynamics|JourneyFacts|RoadMatch)\.version\b|leadInVersion" Carodo CarodoTests docs` prints nothing.
- [ ] **Step 3: Checks:** `task format && task lint && task warnings && task test`, test count unchanged from Task 2.
- [ ] **Step 4: Commit:** `refactor: every rules stamp is rulesVersion`

## After the three commits

- TD-102 row closed in `plans/technical-debt.md` with the three hashes; a known limitation added: downloaded layers need the road match ledger to record the layers' builds beside `rules_version`.
- Device: before `task device`, `task pull-db` (dropping the column changes `v1_initial`, which erases the iPhone's development database); restore from a `.carodo`, then check Journey Detail shows tunnels and tolls again after the road match pass (device check, owner).
- Non-goals: TD-98–101; any other version value; `NarrativeBasis` JSON; the backend.
