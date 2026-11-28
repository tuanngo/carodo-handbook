# Trip tags (v2_trip_tags) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A person can make their own tags, put them on drives, and filter Explore by tags and by built-in drive conditions (rain, tunnel, toll, CarPlay, long drive), with tags kept in iCloud and in `.carodo` backups.

**Architecture:** Migration `v2_trip_tags` adds `tags` and `trip_tags`; each row is an iCloud record of its own (`Tag`, `TripTag`), so a tag edit never touches `trips` and never re-sends a track. Built-in conditions are SQL on the tables that already own them (`trips`, `trip_weather`, `trip_passages`, `trip_enrichments`); nothing decodes a track. `TagRepository` (GRDB + in-memory) is the only way Views and ViewModels reach tags.

**Tech Stack:** Swift 6.2, SwiftUI, GRDB, CloudKit (`CKSyncEngine` via `CloudSyncService`), CryptoKit (Apple), XCTest.

**Spec:** `carodo-handbook/plans/trip-tags-and-driving-log.md` (owner approved D1–D8 and the `v2_trip_tags` schema, 2026-11-28). This plan covers its **Slices 1 and 2** only. Slice 3 (rules, `v4_tag_rules`) and Slice 4 (Driving Log, `v3_day_night`) get their own plans after this one merges.

**Brief (`AGENT_WORKFLOW.md`):**
- Outcome: personal tags on drives, a tag filter and condition filter in Explore, synced and backed up.
- User story: "I tag my learner drives 'Practice' and see only those, with their total distance and time."
- Allowed scope: `carodo-ios` on branch `feat/trip-tags` in worktree `../carodo-ios-trip-tags`; the files listed per task; the docs named in Task 9.
- Do not: touch the recording path (`Core/Recording/DriveSessionManager`, `RouteRecorder`, `Core/Tracking`), the Feed, `docs/api/carodo-api.yaml`, `v1_initial`; write `trips.ck_pending`, `trips.revision` or `trips.updated_at` from any tag code; add a package; deploy CloudKit Production (the owner does).
- Device checks: none required for correctness (no GPS, background or battery change); iCloud between two devices is an owner check on TestFlight after Production deploy.

## Global Constraints

- iOS 26+, Swift 6, main-actor default: no `@MainActor` written; stores, domain values and repository protocols `nonisolated`; every main-actor class has `nonisolated deinit {}`.
- No `!`, `try!`, `as!`, `DispatchQueue`, `Task.detached`, `@unchecked Sendable`; `try?` only where ignorable, never on a write.
- `v1_initial` is never edited. `v2_trip_tags` is appended, additive, no `CHECK`, no foreign key (owned records sync on their own: `DataOwnershipTests.testTheForeignKeysAreTheApprovedOnes` must stay unchanged).
- Units at rest SI; times UTC epoch `REAL`; column names exactly as in the spec's tables (persisted names never change afterwards).
- Persisted raw values fixed now: CloudKit record types `Tag`, `TripTag`; `DriveCondition` raw values `rain`, `heavy_rain`, `low_visibility`, `tunnel`, `toll`, `carplay`, `long_drive`.
- Tag name: trimmed, whitespace collapsed, at most 40 characters; one live tag per normalized name.
- Tags and their names never reach the backend, the Feed, analytics or `tracking_events` (P5); no log line names a tag.
- Every user-facing string in `Resources/Localization/Journeys.xcstrings` (key `screen.element`, translator comment, English and Vietnamese written as native copy); Views use generated symbols.
- UI: Light and Dark, Dynamic Type up to xxxLarge (wraps, never cut), VoiceOver labels; content first, no large titles; copper only as an accent.
- Before code and in review: apply the `swiftui-pro` and `swift-concurrency-pro` skills.
- Format the touched files (`task format`); `task lint`, `task warnings`, `task test` pass before the final commit. Stage own paths only (`git add <path>`), never `git add -A`; no AI attribution in commits (P8).

## Review Focus

1. **Same tag name arriving from iCloud** while a different live tag here has that normalized name: the partial unique index would make the whole fetched batch fail and be fetched again forever. Expected: merged into the older tag (D7), batch applies. Test in Task 6.
2. **A `TripTag` arriving before its trip or its tag** (out-of-order batches): kept, hidden, shown once both arrive; never dropped. Test in Task 6.
3. **Remove a tag from a drive, then add it again** (same `(trip, tag)` id, tombstoned row): revives the row, sends a save, not a second record. Test in Task 4.
4. **A condition whose facts are not ready** (no `trip_weather` row, an older `rules_version`, no `road_match` `done`): the drive is left out and counted as "still being checked", never as "no rain"/"no tunnel" (D8). Test in Task 5.
5. **Tagging or deleting a tag used by many drives**: zero writes to `trips` (no `ck_pending`, `revision`, `updated_at` change), so no track is re-uploaded. Test in Tasks 4 and 6.

---

## File structure

| File | Responsibility |
|---|---|
| `Carodo/Core/Persistence/DatabaseManager.swift` (modify) | register `v2_trip_tags` |
| `CarodoTests/Core/Persistence/Schema/v2_trip_tags.sql` (create) | saved schema |
| `Carodo/Core/Persistence/DataOwnership.swift` (modify) | `tags` independent, `trip_tags` references, erase order |
| `Carodo/Core/Domain/Tags/PersonalTag.swift` (create) | the tag value, its name rules, its style |
| `Carodo/Core/Domain/Tags/TripTagLink.swift` (create) | a tag on a trip, its deterministic record id |
| `Carodo/Core/Domain/Journey/DriveCondition.swift` (create) | built-in filter conditions |
| `Carodo/Core/Domain/Journey/JourneyFilter.swift` (modify) | `tagIDs`, `conditions` |
| `Carodo/Core/Repositories/TagRepository.swift` (create) | protocol + error |
| `Carodo/Core/Persistence/TagRecords.swift` (create) | GRDB records `TagRecord`, `TripTagRecord` |
| `Carodo/Core/Persistence/GRDBTagRepository.swift` (create) | GRDB implementation |
| `Carodo/Core/PreviewData/InMemoryTagRepository.swift` (create) | previews and view-model tests |
| `Carodo/Core/Persistence/GRDBJourneyRepository.swift` (modify) | `filtered` gains tags and conditions; `pendingCount` |
| `Carodo/Core/Repositories/JourneyRepository.swift` (modify) | `pendingCount(matching:)`, default implementations |
| `Carodo/Core/Sync/CloudRecordCoding.swift`, `Carodo/Core/Persistence/GRDBCloudSyncStore.swift` (modify) | `Tag`, `TripTag` records |
| `Carodo/Core/Backup/BackupDocument.swift`, `Carodo/Core/Persistence/GRDBBackupStore.swift` (modify) | `tags`, `tripTags` |
| `Carodo/App/DependencyContainer.swift`, `+Live.swift` (modify) | `tagRepository` |
| `Carodo/Features/Journeys/ViewModels/Detail/JourneyTagsModel.swift` (create) | a drive's tags and the picker |
| `Carodo/Features/Journeys/Views/Detail/JourneyTagsSection.swift` (create) | chips on Journey Detail |
| `Carodo/Features/Journeys/Views/Editing/JourneyTagPickerSheet.swift` (create) | choose, create tags |
| `Carodo/Features/Journeys/Views/Editing/TagEditorSheet.swift` (create) | rename, icon, colour, delete |
| `Carodo/Features/Journeys/ViewModels/Explore/JourneysViewModel.swift`, `Views/Explore/JourneyFilterSheet.swift` (modify) | tag and condition chips, tokens, pending line |
| `Carodo/Previews/Journeys/…+Previews.swift` (create, one per new view) | previews from `Core/PreviewData` |

---

### Task 1: Migration `v2_trip_tags` and ownership

**Files:**
- Modify: `Carodo/Core/Persistence/DatabaseManager.swift` (append after `v1_initial`)
- Create: `CarodoTests/Core/Persistence/Schema/v2_trip_tags.sql`
- Modify: `CarodoTests/Core/Persistence/DatabaseMigrationTests.swift:67` and `storeDrives`
- Modify: `Carodo/Core/Persistence/DataOwnership.swift`, `CarodoTests/Core/Persistence/DataOwnershipTests.swift`
- Modify: `docs/data-model.md` (tables `tags`, `trip_tags`; Indexes; Ownership; Migrations list)

**Interfaces:**
- Produces: tables `tags`, `trip_tags` exactly as below; `DataOwnership.Owner.tags`.

Schema (GRDB `db.create(table:)`, in this order):

```
tags: id TEXT PK; name TEXT NOT NULL; normalized_name TEXT NOT NULL; icon TEXT; color TEXT;
      created_at DOUBLE NOT NULL; updated_at DOUBLE NOT NULL; ck_pending BOOLEAN NOT NULL DEFAULT 0;
      ck_metadata BLOB; revision INTEGER NOT NULL DEFAULT 1; deleted_at DOUBLE
index tags_on_normalized_name UNIQUE ON tags(normalized_name) WHERE deleted_at IS NULL
trip_tags: id TEXT PK; trip_id TEXT NOT NULL; tag_id TEXT NOT NULL;
      created_at DOUBLE NOT NULL; updated_at DOUBLE NOT NULL; ck_pending BOOLEAN NOT NULL DEFAULT 0;
      ck_metadata BLOB; revision INTEGER NOT NULL DEFAULT 1; deleted_at DOUBLE
index trip_tags_on_pair UNIQUE ON trip_tags(trip_id, tag_id)
index trip_tags_on_tag ON trip_tags(tag_id, trip_id) WHERE deleted_at IS NULL
triggers tags_revision, trip_tags_revision: the v1 pattern (AFTER UPDATE … WHEN NEW.ck_pending = 1
      BEGIN UPDATE <t> SET revision = OLD.revision + 1 WHERE id = NEW.id; END)
```

`trip_tags.id` is a deterministic UUID of the pair (Task 2), because every sync path keys records by one UUID (`CloudRecordCoding.recordID(_:)`). The spec's table already says so.

Ownership (one owner per table, as `testEveryTableIsIndependentOrBelongsToExactlyOneOwner` requires):

```
Reference(table: "trip_tags", column: "trip_id", owner: .trips, relation: .ownedRecord(purgedWithOwner: false))
Reference(table: "trip_tags", column: "tag_id", owner: .tags, relation: .referencing)
independent += "tags"
eraseOrder: "trip_tags" before "trips"; "tags" after "places"
```

`.referencing` for `tag_id`: `GRDBTagRepository.delete` tombstones the tag's links itself (Task 4), as a vehicle's delete lets go of `trips.vehicle_id`.

- [ ] **Step 1: Write the failing tests**
  - `DatabaseMigrationTests.frozenMigrations = ["v1_initial", "v2_trip_tags"]` (the existing saved-schema and upgrade tests then fail without the migration).
  - In `storeDrives`, nothing to add (v1 has no tag rows); add to `testUpgradingADatabaseWithDrivesKeepsEveryRow` after the migrate: `XCTAssertEqual(try Int.fetchOne(db, sql: "SELECT COUNT(*) FROM tags"), 0)` and the same for `trip_tags`.
  - `DataOwnershipTests.testTagReferencesAreClassified`: every column of `trip_tags` ending in `_id` appears in `DataOwnership.references`; `DataOwnership.independent.contains("tags")`.
  - `SchemaIndexTests.testTagFilterUsesItsIndex` (the class lives in `CarodoTests/Core/Persistence/GRDBVehicleRepositoryTests.swift:312`; add it there): `EXPLAIN QUERY PLAN SELECT trip_id FROM trip_tags WHERE tag_id = ? AND deleted_at IS NULL` contains `trip_tags_on_tag`.
- [ ] **Step 2: Run** the classes alone with the raw command (`task test` takes no filter): `xcodebuild test -project Carodo.xcodeproj -scheme Carodo -destination "platform=iOS Simulator,id=$SIM_ID" -only-testing:CarodoTests/DatabaseMigrationTests -only-testing:CarodoTests/DataOwnershipTests -only-testing:CarodoTests/SchemaIndexTests -quiet` (`SIM_ID` from `.env`; no other session testing on it). Every later "Run" step uses this form with its classes. Expected: FAIL (no `v2_trip_tags`, missing `Schema/v2_trip_tags.sql`).
- [ ] **Step 3: Register the migration**, add `Owner.tags`, the references, `independent`, `eraseOrder`. Generate the saved schema by running the saved-schema test once and copying the "schema it builds now" text from its failure into `Schema/v2_trip_tags.sql` (check it lists exactly the two tables, three indexes and two triggers above, plus v1).
- [ ] **Step 4: Run** the same tests. Expected: PASS. Also `testTheForeignKeysAreTheApprovedOnes` unchanged and passing.
- [ ] **Step 5: Update `docs/data-model.md`** (the two tables in the `vehicles` table format, the indexes, the Ownership rows, `v2_trip_tags` in Migrations).
- [ ] **Step 6: Commit** `feat(persistence): v2_trip_tags migration with tags and trip tags`.

### Task 2: Domain values

**Files:**
- Create: `Carodo/Core/Domain/Tags/PersonalTag.swift`, `Carodo/Core/Domain/Tags/TripTagLink.swift`, `Carodo/Core/Domain/Journey/DriveCondition.swift`
- Test: `CarodoTests/Core/Domain/Tags/PersonalTagTests.swift`, `TripTagLinkTests.swift`, `CarodoTests/Core/Domain/Journey/DriveConditionTests.swift`

**Interfaces (Produces):**

```swift
nonisolated struct PersonalTag: Identifiable, Equatable, Hashable, Sendable {
    let id: UUID
    var name: String
    var icon: String?        // one of PersonalTag.icons, else shown as the default
    var color: VehicleColor? // the app's one palette of chosen colours
    static let nameLimit = 40
    static let icons: [String]  // allow-list, ~12 SF Symbols, the first is the default
    /// Trimmed, inner whitespace collapsed, cut to `nameLimit`; nil when empty.
    static func cleaned(_ name: String) -> String?
    /// The uniqueness key: case, diacritics and width folded, "đ"/"Đ" → "d".
    static func normalized(_ name: String) -> String
}

nonisolated struct TripTagLink: Equatable, Sendable {
    let tripID: UUID
    let tagID: UUID
    var id: UUID { Self.id(trip: tripID, tag: tagID) }
    /// First 16 bytes of SHA-256(trip.uuid bytes ‖ tag.uuid bytes), version nibble 5, RFC 4122 variant.
    static func id(trip: UUID, tag: UUID) -> UUID
}

nonisolated enum DriveCondition: String, CaseIterable, Sendable {
    case rain, heavyRain = "heavy_rain", lowVisibility = "low_visibility", tunnel, toll, carPlay = "carplay", longDrive = "long_drive"
}
```

Also in `Journey.swift`: extract `JourneyTag.longDriveMinimumM = 100_000` and use it in `JourneyTag.tags(...)` (one threshold for the tag and the condition).

- [ ] **Step 1: Write the failing tests**
  - `testCleanedTrimsCollapsesAndCuts`: `cleaned("  Đi   học ")  == "Đi học"`; `cleaned("   ") == nil`; `cleaned(String(repeating: "a", count: 50))?.count == 40`.
  - `testNormalizedFoldsVietnamese`: `normalized("Đi Học") == normalized("di hoc")`; `normalized("Practice") == normalized("PRACTICE")`; `normalized("Đi học") != normalized("Đi chợ")`.
  - `testLinkIDIsStableAndOrdered`: `TripTagLink.id(trip: a, tag: b) == TripTagLink.id(trip: a, tag: b)`; `!= TripTagLink.id(trip: b, tag: a)`; a fixed pair (two literal UUIDs) gives a literal expected UUID string (computed once, pinned).
  - `testRawValuesAreFrozen`: `DriveCondition.allCases.map(\.rawValue) == ["rain","heavy_rain","low_visibility","tunnel","toll","carplay","long_drive"]`.
- [ ] **Step 2: Run** these test classes. Expected: FAIL (types missing).
- [ ] **Step 3: Implement** the three files (CryptoKit `SHA256`; `String.folding(options: [.caseInsensitive, .diacriticInsensitive, .widthInsensitive], locale: nil)` after mapping "đ"/"Đ").
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** `feat(tags): personal tag, trip tag link and drive condition values`.

### Task 3: `TagRepository` protocol, records and the in-memory store

**Files:**
- Create: `Carodo/Core/Repositories/TagRepository.swift`, `Carodo/Core/Persistence/TagRecords.swift`, `Carodo/Core/PreviewData/InMemoryTagRepository.swift`
- Test: `CarodoTests/Core/Persistence/TagRecordsTests.swift`

**Interfaces (Produces):**

```swift
nonisolated protocol TagRepository: Sendable {
    /// Live tags, by name (localized standard compare).
    func tags() async throws -> [PersonalTag]
    /// Inserts or updates by id; the name is `PersonalTag.cleaned`. Throws `.emptyName`, or
    /// `.duplicateName(existing:)` when another live tag has the normalized name.
    @discardableResult func save(_ tag: PersonalTag) async throws -> PersonalTag
    /// Tombstones the tag and every live link to it, one transaction.
    func delete(tagID: UUID) async throws
    /// The live tags on a trip (links to a missing or deleted tag are hidden), by name.
    func tags(forTrip id: UUID) async throws -> [PersonalTag]
    /// Makes the trip's live tags exactly `tagIDs`: new links inserted or revived, others tombstoned.
    func setTags(_ tagIDs: Set<UUID>, forTrip id: UUID) async throws
    /// How many journal drives carry each live tag (for the picker and the tag list).
    func driveCounts() async throws -> [UUID: Int]
}

nonisolated enum TagRepositoryError: Error, Equatable {
    case emptyName
    case duplicateName(existing: UUID)
}
```

`TagRecord` / `TripTagRecord`: GRDB `FetchableRecord, PersistableRecord` on `tags` / `trip_tags`, columns as Task 1, following `VehicleLogRecord` (`ckPending`, `ckMetadata`, `revision`, `deletedAt`, `createdAt`, `updatedAt` as `Double`), with `var tag: PersonalTag?` (nil for a bad UUID) and `init(_ tag: PersonalTag, createdAt:updatedAt:)`. `InMemoryTagRepository`: an `actor` holding `[UUID: PersonalTag]` and `Set<TripTagLink>`, same rules and errors; `Stores.sample` gets two sample tags ("Practice", "Commute") on a few sample drives.

- [ ] **Step 1: Write the failing test** `testRecordRoundTrips`: insert a `TagRecord` for `PersonalTag(id:, name: "Practice", icon: PersonalTag.icons[0], color: .copper)` into `DatabaseManager.makeInMemory()`, fetch it, `XCTAssertEqual(record.tag, original)`; a row with `color = 'unknown'` reads `color == nil`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** the protocol, records, in-memory store.
- [ ] **Step 4: Run.** Expected: PASS.
- [ ] **Step 5: Commit** with Task 4 (one outcome: the repository); do not commit yet.

### Task 4: `GRDBTagRepository`

**Files:**
- Create: `Carodo/Core/Persistence/GRDBTagRepository.swift`
- Modify: `Carodo/App/DependencyContainer.swift` (`let tagRepository: any TagRepository`, in `Stores`), `DependencyContainer+Live.swift` (`GRDBTagRepository(database: database)`), the sample/preview container (`InMemoryTagRepository`)
- Test: `CarodoTests/Core/Persistence/GRDBTagRepositoryTests.swift`

**Interfaces:**
- Consumes: Task 2 values, Task 3 protocol and records.
- Produces: `nonisolated struct GRDBTagRepository: TagRepository { let database: any DatabaseWriter; var now: @Sendable () -> Date = { .now } }`.

Every write sets `ck_pending = 1` and `updated_at = now` on the rows it changes, and nothing on `trips`. `driveCounts` counts only links whose trip is in the journal (`GRDBJourneyRepository.journal` condition, joined).

- [ ] **Step 1: Write the failing tests**
  - `testSaveRejectsEmptyAndDuplicateNames`: save "Practice"; saving `PersonalTag(id: new, name: " practice ")` throws `.duplicateName(existing: first.id)`; saving `"   "` throws `.emptyName`; renaming the first to "PRACTICE" succeeds (its own name).
  - `testDeletedNameCanBeReused`: delete "Practice", save a new "Practice" succeeds.
  - `testSetTagsAddsRemovesAndRevives`: on a stored completed trip, `setTags([a, b])` → `tags(forTrip:)` names `[a, b]`; `setTags([b])` → `[b]` and the `a` row has `deleted_at` set, `ck_pending = 1`; `setTags([a, b])` again → the `a` row has `deleted_at IS NULL`, the same `id`, `revision` raised, and `SELECT COUNT(*) FROM trip_tags` is 2 (Review Focus 3).
  - `testTaggingNeverWritesTheTrip`: read `revision, ck_pending, updated_at` of the trip; `setTags`, `delete(tagID:)` on a tag used by 50 trips; read again: unchanged (Review Focus 5).
  - `testDeleteTombstonesTheTagAndItsLinks`: after `delete(tagID:)`, every link to it has `deleted_at` and `ck_pending = 1`; `tags(forTrip:)` no longer lists it.
  - `testLinksToAMissingTagAreHidden`: insert a `trip_tags` row whose `tag_id` has no `tags` row; `tags(forTrip:)` is empty, nothing throws.
  - `testDriveCountsCountJournalDrivesOnly`: a trashed trip's link is not counted.
- [ ] **Step 2: Run** `GRDBTagRepositoryTests`. Expected: FAIL.
- [ ] **Step 3: Implement** `GRDBTagRepository`; wire the container.
- [ ] **Step 4: Run** `GRDBTagRepositoryTests` and `TagRecordsTests`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(tags): tag repository on GRDB and in memory` (Tasks 3–4 files).

### Task 5: Filter by tags and conditions

**Files:**
- Modify: `Carodo/Core/Domain/Journey/JourneyFilter.swift`, `Carodo/Core/Repositories/JourneyRepository.swift:18-24,135-152`, `Carodo/Core/Persistence/GRDBJourneyRepository.swift:316-374`
- Test: `CarodoTests/Core/Persistence/GRDBJourneyRepositoryFilterTests.swift` (create), `SchemaIndexTests` in `CarodoTests/Core/Persistence/GRDBVehicleRepositoryTests.swift`

**Interfaces (Produces):**

```swift
// JourneyFilter
var tagIDs: Set<UUID> = []                 // a drive matches when it carries every one (AND)
var conditions: Set<DriveCondition> = []   // every one must be known and true
var narrowsBeyondInterval: Bool { vehicleID != nil || distanceM != nil || !tagIDs.isEmpty || !conditions.isEmpty }

// JourneyRepository
/// Drives the filter would hold but for conditions still pending for them (D8).
func pendingCount(matching filter: JourneyFilter) async throws -> Int
```

SQL per condition, appended by `filtered` with every value an argument (`trips` is the outer table):

| Condition | Known and true | Pending (for `pendingCount`) |
|---|---|---|
| `rain` | `EXISTS (SELECT 1 FROM trip_weather w WHERE w.trip_id = trips.id AND w.rules_version >= ? AND w.rain <> 'none')` | no `trip_weather` row at `>= TripWeatherFacts.rulesVersion` |
| `heavyRain`, `lowVisibility` | same table, `w.heavy_rain = 1` / `w.low_visibility = 1` | same |
| `tunnel`, `toll` | `EXISTS (SELECT 1 FROM trip_enrichments e WHERE e.trip_id = trips.id AND e.kind = 'road_match' AND e.status = 'done' AND e.rules_version >= ?) AND EXISTS (SELECT 1 FROM trip_passages p WHERE p.trip_id = trips.id AND p.kind = ?)` | no `road_match` `done` row at `>= RoadMatch.rulesVersion` |
| `carPlay` | `trips.car_audio = 'carplay'` | never |
| `longDrive` | `trips.distance_m >= ?` (`JourneyTag.longDriveMinimumM`) | never |
| each tag id | `EXISTS (SELECT 1 FROM trip_tags g JOIN tags t ON t.id = g.tag_id AND t.deleted_at IS NULL WHERE g.trip_id = trips.id AND g.tag_id = ? AND g.deleted_at IS NULL)` | never |

`pendingCount`: the filter without its conditions, AND at least one chosen condition pending. Protocol default implementations: `narrowsBeyondInterval` replaces the `vehicleID != nil || distanceM != nil` guards; with conditions or tags the default (in-memory, previews) matches nothing and `pendingCount` returns the interval's count (it cannot know them; never "no rain").

- [ ] **Step 1: Write the failing tests** on `DatabaseManager.makeInMemory()` with synthetic trips (no real coordinates):
  - `testTagFilterIsAnd`: trips A (Practice), B (Practice, Commute), C (none); `tagIDs = [practice]` → A, B; `[practice, commute]` → B; a tombstoned link or tag does not match.
  - `testRainNeedsCurrentRules`: trip with `trip_weather` `rain = 'part'` at current version matches `.rain`; at `rulesVersion - 1` it does not match and `pendingCount == 1`; with no row, same (Review Focus 4).
  - `testTunnelNeedsADoneRoadMatch`: a `trip_passages` tunnel row but no `road_match` `done` row → no match, pending 1; with the done row → match; done row and no passage → no match, pending 0.
  - `testCarPlayAndLongDrive`: `car_audio = 'carplay'`, `distance_m = 100_000` match; `bluetooth`, `99_999` do not.
  - `testSummaryAndCountFollowTheFilter`: `summary(matching:)` and `count(matching:)` with `tagIDs` equal the matched trips' totals.
  - `SchemaIndexTests.testTagFilterReadsNoRoute`: `EXPLAIN QUERY PLAN` of the filtered summary SQL with one tag and `.tunnel` uses `trips_on_journal` and `trip_tags_on_pair` or `trip_tags_on_tag`, and the summary's SQL text does not select `route`.
- [ ] **Step 2: Run** these tests. Expected: FAIL.
- [ ] **Step 3: Implement** the filter fields, `filtered` clauses, `pendingCount` (GRDB and default).
- [ ] **Step 4: Run** these tests, then `JourneysFilterPerformanceTests` (`CarodoTests/Performance`, opt-in) on `main` and on the branch, with a tag and a condition added to its filters; the before/after times for 2,000 drives go in the report.
- [ ] **Step 5: Update `docs/specs/journeys.md`** (Data: tag and condition filters, AND, pending) and commit `feat(journeys): filter by personal tags and drive conditions`.

### Task 6: iCloud records `Tag` and `TripTag`

**Files:**
- Modify: `Carodo/Core/Sync/CloudRecordCoding.swift`, `Carodo/Core/Persistence/GRDBCloudSyncStore.swift`, `Carodo/Core/Backup/BackupDocument.swift` (add `BackupTag`, `BackupTripTag` shapes, used by Tasks 6 and 7)
- Test: `CarodoTests/Core/Persistence/GRDBCloudSyncStoreTests.swift` (extend), `CarodoTests/Core/Sync/CloudRecordCodingTests.swift` (extend)
- Modify: `docs/sync.md` (what syncs table, apply order, the name merge), `docs/operations/cloudkit.md` (record types `Tag`, `TripTag`, field `payload`; deploy before TestFlight)

**Interfaces (Produces):**

```swift
// CloudRecordType
case tag = "Tag"           // applyOrder 0, with vehicles
case tripTag = "TripTag"   // applyOrder 4, after trips
// CloudPayload
var tag: BackupTag?
var tripTag: BackupTripTag?
// BackupDocument.swift
nonisolated struct BackupTag: Codable, Equatable, Sendable { var id: UUID; var name: String; var icon: String?; var color: String? }
nonisolated struct BackupTripTag: Codable, Equatable, Sendable { var tripId: UUID; var tagId: UUID }  // removal travels as the record's deletion
```

`CloudPayload.version` stays 1 (new optional fields). `BackupTripTag.id` is `TripTagLink.id(trip:tag:)`. In `GRDBCloudSyncStore`: `pending` adds both tables (`trip_tags` only while its trip is in iCloud's scope: its trip `status = 'completed' AND confirm_by IS NULL`, else waits); `outgoing`, `apply` (via `incomingWins`), `applyDeletions` and `tables` add both.

Apply rules:
- A `Tag` whose normalized name equals a different live local tag's: the one with the older `created_at` (tie: smaller UUID string) wins; the loser is tombstoned (`ck_pending = 1`), its live links re-pointed by tombstoning each and inserting/reviving the winner's pair (`ck_pending = 1`); then the winner row is written. All in the batch's transaction, before the insert that would hit `tags_on_normalized_name`.
- A `TripTag` is written even if its trip or tag is not here (no FK); reads hide it until both are.

- [ ] **Step 1: Write the failing tests** (two in-memory databases, `GRDBCloudSyncStore` on each, records passed from one's `outgoing` to the other's `apply` as the existing trip tests do):
  - `testTagAndTripTagTravel`: device A saves tag and tags a trip; B applies A's trip, tag and trip tag; `GRDBTagRepository(database: b).tags(forTrip:)` names it.
  - `testTripTagBeforeItsTripAndTag`: B applies the `TripTag` batch first, then the `Tag`, then the trip; after each step nothing throws, and after the last the tag shows (Review Focus 2).
  - `testSameNameMergesIntoTheOlder` (D7): A and B each make "Practice" offline (B's newer), B tags trip T with its own; B applies A's `Tag`; the batch succeeds, B has one live "Practice" (A's id), T carries A's id, B's tag and old link are tombstoned with `ck_pending = 1` (Review Focus 1).
  - `testUntagTravelsAsTombstone`: A untags; `pendingChanges()` on A contains `.delete(linkID)`; B `applyDeletions([linkID])` removes it.
  - `testTagTrafficNeverMarksTheTrip`: after A's tag work, `pendingChanges()` on A contains no trip id (Review Focus 5).
  - `CloudRecordCodingTests.testTagPayloadRoundTrips`: encode/decode of a payload with `tag` and one with `tripTag`; `type` is `.tag` / `.tripTag`, `id` the tag id / the link id.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** these and the whole `GRDBCloudSyncStoreTests`, `CloudSyncServiceTests`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(sync): tags and trip tags as iCloud records of their own`. Report: the owner adds `Tag` and `TripTag` to CloudKit Development and deploys to Production before a TestFlight build with this code.

### Task 7: `.carodo` backup

**Files:**
- Modify: `Carodo/Core/Backup/BackupDocument.swift` (`var tags: [BackupTag]? = nil`, `var tripTags: [BackupTripTag]? = nil`), `Carodo/Core/Persistence/GRDBBackupStore.swift` (`document`, `restore`), `BackupService.Restored` if it counts entities
- Test: `CarodoTests/Core/Persistence/GRDBBackupStoreTests.swift`, `CarodoTests/Core/Backup/BackupTests.swift` (extend)
- Modify: `docs/specs/backup.md` (contents; an older build restoring a newer file drops tags)

Restore follows the existing rule (never replaces a row already here): a tag whose normalized name exists live here maps to the local tag (its links follow); live links only (tombstones are not backed up); restored rows get `ck_pending = 1`.

- [ ] **Step 1: Write the failing tests**
  - `testBackupCarriesTags`: a database with two tags and three links → `document(...)` holds them; restoring into an empty database gives the same `tags(forTrip:)` for each trip.
  - `testRestoreMapsSameNameToLocalTag`: target has "practice" (own id); restoring a file with "Practice" leaves one live tag (the local id) and the file's links on it.
  - `testOlderFileWithoutTagsRestores`: a JSON fixture without `tags`/`tripTags` decodes with both nil and restores.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** these and the rest of `BackupTests`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(backup): tags in the .carodo file`.

### Task 8: Tags on Journey Detail

**Files:**
- Create: `Carodo/Features/Journeys/ViewModels/Detail/JourneyTagsModel.swift`, `Views/Detail/JourneyTagsSection.swift`, `Views/Editing/JourneyTagPickerSheet.swift`, `Views/Editing/TagEditorSheet.swift`, `Carodo/Previews/Journeys/{JourneyTagsSection,JourneyTagPickerSheet,TagEditorSheet}+Previews.swift`
- Modify: `Carodo/Features/Journeys/Views/Detail/JourneyDetailSummarySections.swift` (after the `TagChip` row, `:114-118`), `JourneyDetailView.swift` (sheet presentation), `JourneyDetailViewModel.swift` (`func tagsModel() -> JourneyTagsModel?`, nil when `!canEdit`), `Resources/Localization/Journeys.xcstrings`
- Test: `CarodoTests/Features/Journeys/JourneyTagsModelTests.swift`
- Modify: `docs/specs/journey-detail.md`, `docs/specs/journey-editing.md`, `docs/copy-and-localization.md` (glossary: "tag" / "thẻ", the built-in tags vs. a person's tags)

**Interfaces:**
- Consumes: `TagRepository` (Task 3).
- Produces:

```swift
@Observable final class JourneyTagsModel {
    init(tripID: UUID, repository: any TagRepository)
    private(set) var state: LoadState = .loading        // the drive's tags (`LoadState` carries no value)
    private(set) var tags: [PersonalTag] = []
    private(set) var all: [PersonalTag] = []            // for the picker, read with `tags`
    private(set) var driveCounts: [UUID: Int]
    func load() async
    func toggle(_ tag: PersonalTag) async -> Bool      // false: not saved, state unchanged
    func create(named name: String) async -> TagCreateResult  // .created(tag) | .exists(tag) | .empty | .failed
    func save(_ tag: PersonalTag) async -> TagSaveResult      // .saved | .duplicate | .empty | .failed
    func delete(_ tag: PersonalTag) async -> Bool
    nonisolated deinit {}
}
```

Behaviour: the section shows the drive's tags as chips (icon + name, the tag's colour as a small mark, never a large copper fill) and an "Add tag" chip (`tag`); with none, only "Add tag". The picker lists all tags with a check for the drive's, their drive counts, a field "New tag" that creates and applies; a duplicate name selects the existing tag instead of an error. Long-press or a row's ⋯ opens `TagEditorSheet` (name, icon grid from `PersonalTag.icons`, colours from `VehicleColor`, Delete with a confirmation naming how many drives lose it). A failed read shows the section's retry, never "No tags". Tags are not shown on driving surfaces or the Feed.

Strings (English / Vietnamese drafts for the owner's review; keys in `Journeys.xcstrings`): `tags.add` "Add tag" / "Thêm thẻ"; `tags.pickerTitle` "Tags" / "Thẻ"; `tags.newField` "New tag" / "Thẻ mới"; `tags.driveCount` "%(count) drives" / "%(count) chuyến"; `tags.edit` "Edit tag" / "Sửa thẻ"; `tags.delete` "Delete tag" / "Xoá thẻ"; `tags.deleteConfirm` "Removes it from %(count) drives." / "Thẻ sẽ bị gỡ khỏi %(count) chuyến."; `tags.loadFailed` "Couldn't load tags" / "Không tải được thẻ".

- [ ] **Step 1: Write the failing tests** on `InMemoryTagRepository`:
  - `testToggleAddsAndRemoves`: load; toggle Practice → `tags` holds it; toggle again → empty.
  - `testCreateExistingNameSelectsIt`: `create(named: " practice")` with "Practice" present returns `.exists(practice)` and the drive carries it.
  - `testFailedReadIsFailedNotEmpty`: a repository that throws → `state == .failed`, and the section shows retry, not "Add tag" alone.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** the model, views, previews, strings.
- [ ] **Step 4: Run** `JourneyTagsModelTests` and `LocalizationTests`. Expected: PASS.
- [ ] **Step 5: Screenshots** on a simulator of your own named `Carodo trip-tags` (`docs/operations/setup.md#screenshots-as-evidence`), sample data (`-carodo.sampleData YES`), reached by taps with AXe: Detail with tags and with none, the picker, the editor; Light, Dark, xxxLarge, Vietnamese. Kept in the scratchpad.
- [ ] **Step 6: Leave uncommitted** (UI, the owner reviews first); report "waiting for the owner's review" with the screenshot paths.

### Task 9: Explore filter chips and the finish

**Files:**
- Modify: `Carodo/Features/Journeys/ViewModels/Explore/JourneysViewModel.swift:133-200,567-580` (`tagFilter: Set<UUID>`, `conditionFilter: Set<DriveCondition>`, `apply`, `remove`, `isFiltered`, `tokens`, `matchCount`, `pendingCount`), `Views/Explore/JourneyFilterSheet.swift`, `Resources/Localization/Journeys.xcstrings`
- Test: `CarodoTests/Features/Journeys/JourneysViewModelTests.swift` (extend)
- Modify: `docs/specs/journeys.md` (Filter), `carodo-handbook/plans/trip-tags-and-driving-log.md` (status line: Slices 1–2 built, waiting for review), `docs/privacy.md` (tags stay on the device and in the person's iCloud and backup)

**Interfaces:**
- Consumes: `JourneyFilter.tagIDs`, `.conditions`, `JourneyRepository.pendingCount(matching:)` (Task 5), `TagRepository.tags()` (Task 3).
- Produces: `JourneyFilterToken.tag(PersonalTag)`, `.condition(DriveCondition)`; `JourneysViewModel.apply(vehicleID:distance:period:tags:conditions:)` (the old signature's callers updated, no overload kept).

Behaviour: the sheet gains a "Tags" chip row (only when the person has tags) and a "Conditions" chip row (Rain, Heavy rain, Low visibility, Tunnel, Toll, CarPlay, Long drive), multi-select, AND; tokens under the bar as the others. When `pendingCount > 0`, the totals line adds "N drives still being checked" (no figure invented for them).

Strings: `filter.tags` "Tags" / "Thẻ"; `filter.conditions` "Conditions" / "Điều kiện"; `filter.condition.rain` "Rain" / "Mưa"; `.heavyRain` "Heavy rain" / "Mưa lớn"; `.lowVisibility` "Low visibility" / "Tầm nhìn kém"; `.tunnel` "Tunnel" / "Qua hầm"; `.toll` "Toll" / "Qua trạm thu phí"; `.carPlay` "CarPlay" / "CarPlay"; `.longDrive` "Long drive" / "Chuyến dài"; `filter.pending` "%(count) drives still being checked" / "%(count) chuyến đang được kiểm tra".

- [ ] **Step 1: Write the failing tests**
  - `testTagAndConditionTokensRemove`: apply tags `[practice]` and `[.rain]` → `tokens` holds `.tag`, `.condition`; `remove(.condition(.rain))` clears only it; `isFiltered` true until both removed.
  - `testFilterPassesTagsAndConditions`: `model.filter.tagIDs == [practice.id]`, `.conditions == [.rain]`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement** the view model, sheet rows, tokens, pending line, strings.
- [ ] **Step 4: Run the whole suite:** `task format`, `task lint` (no changes, exit 0), `task warnings` (no warning), `task test` (all pass; give the count).
- [ ] **Step 5: Screenshots** of the filter sheet with tags and conditions, the tokens and the pending line; Light, Dark, xxxLarge, Vietnamese; then shut down and delete the `Carodo trip-tags` simulator.
- [ ] **Step 6: Leave Tasks 8–9 uncommitted** for the owner's review; write the completion report (`AGENT_WORKFLOW.md`, Agent completion report), entering anything left open in `carodo-handbook/plans/technical-debt.md` with its ID (at least: CloudKit Production deploy of `Tag`/`TripTag`; two-device iCloud check on TestFlight).
