# Trip tags, user rules, and driving log

Status: **approved (owner, 2026-11-28): D1–D8 as recommended, `v2_trip_tags` schema (P6).** Slices 1–2:
`trip-tags-and-driving-log-implementation.md`. Slices 3 and 4 get their own plans after it merges.

> **Workflow note:** once D1–D8 are approved, write a bite-sized implementation plan
> (`trip-tags-and-driving-log-implementation.md`, `superpowers:writing-plans`) and build on a git
> worktree branched from `main`. A migration is frozen the moment it reaches `main` and a TestFlight
> build (carodo-ios invariant 6), so each migration below merges only when the slice that needs it
> is finished, and a CloudKit record type is deployed to Production before the build that sends it.

## 1. Today (files read)

| What | Where (`carodo-ios/`) | How it behaves today |
|---|---|---|
| Schema | `Core/Persistence/DatabaseManager.swift`, `CarodoTests/Core/Persistence/Schema/v1_initial.sql`, `docs/data-model.md` | One frozen migration, `v1_initial` (2026-11-25). `trips` has `name` and `note` for the person's edits; no tag column or table. No SQL `CHECK`s (`SchemaIndexTests`). `revision` triggers on `vehicles`, `places`, `vehicle_logs`, `fuel_logs`. |
| Derived tags | `Core/Domain/Journey/Journey.swift:21-43`, `Core/Persistence/TripRecord.swift:70-72` | `JourneyTag`: `night_drive` (starts 21:00–04:00 in `trips.time_zone`) and `long_drive` (≥ 100 km), recomputed on every read, never stored. `TagChip` on Journey Detail and the Feed. |
| Part of day | `Core/Domain/Journey/PartOfDay.swift` | 7 local-hour buckets from `startedAt`; `isNight` is 21:00–04:00. A drive across sunset is not split. |
| The sun | `Core/Domain/SunPosition.swift`, `Core/Achievements/DriveFactReader.swift` (`sun`) | On-device solar elevation (`elevationDegrees`, sunrise/sunset horizon) already used for the dawn/midnight badges, at a drive's two ends only. |
| Facts already in SQL | `trips`, `trip_weather`, `trip_passages` | `car_audio` (`carplay`/`bluetooth`), `rider`, `passenger_mode`, `distance_m`, `vehicle_id`; `trip_weather.rain`, `heavy_rain`, `low_visibility`, `start_sunlit`, `end_sunlit`, …; `trip_passages.kind` (`tunnel`, `toll`). Each typed, versioned, one table per shape of fact (`docs/data-model.md`, owner 2026-11-23). |
| After-drive work | `Core/Domain/Journey/TripEnrichment.swift`, `Core/Recording/{SummaryRefresh,RoadMatch,TripWeather,GapHealing,PlaceDetectionRun}.swift`, `Core/Atlas/NewRoadCounter.swift` | Two patterns: the `trip_enrichments` ledger (claim, `rules_version`, backoff) for lookups, and side tables with their own `rules_version` sweep (`trip_new_roads`). `SummaryRefresh` derives a drive from its track (`recorder_version`) on completion, trim, join, split and arrival from iCloud. |
| Where tracks are decoded | `track(forJourney:)` callers | `SummaryRefresh` derive, `RoadMatch`, `PlaceDetectionRun` (once per rules version), `RouteProvinceSource` (memory cache), `DriveFactReader.loop` (each badge count, for drives whose ends meet), Journey Detail (session cache). **No filter or total decodes a track today**: `JourneyFilter` reads `interval`, `vehicleID`, `distanceM` only. |
| Places | `docs/data-model.md` (`trips.start_cell`/`end_cell`, `trips_on_end`) | A trip stores no place id: a place is matched by its radius around the trip's end coordinates (`drives(endingNear:)`); no index serves a trip's start. |
| Ownership | `Core/Persistence/DataOwnership.swift` | Every delete reads it; `DataOwnershipTests` fails on an unlisted table or reference. `vehicle_links` is the precedent for an **owned record** with its own iCloud record (`ownedRecord(purgedWithOwner: true)`, no FK). |
| Sync of a trip | `Core/Sync/CloudSyncService.swift:368-375`, `docs/sync.md` | **Every push of a trip record re-sends its packed track as the `track` `CKAsset`.** An older build ignores unknown payload fields and saves over them when it edits the trip. |

## 2. Proposal

### What the feature needs, and no more

| Need | Stored as | Why not less |
|---|---|---|
| Tag a drive by hand, filter by it | `tags` + `trip_tags` (migration `v2_trip_tags`) | `trip_tags` alone (a tag name inline on each row) makes a rename, an icon or a colour a write on every tagged drive and one iCloud record each, and has no place to keep a tag with no drive yet. |
| Filter by built-in facts (rain, tunnel, toll, CarPlay, long drive, driver) | **nothing new**: SQL on `trips`, `trip_weather`, `trip_passages` | A copy of these facts in a generic `trip_auto_tags` table would break "one table per shape of fact" and keep a second `rules_version` in step with the first. |
| Day vs. night time and distance in the Driving Log | analysis `day_night` in `trip_figures` (migration `v3_trip_figures`, with Slice 4; `trip_new_roads` moves in) | The split needs every fix's time and position: computed once per track, never per read. One general table, so the next derived figure needs no migration. |
| Rules that tag drives automatically | `tag_rules` + three columns on `trip_tags` (migration `v4_tag_rules`, with Slice 3) | Its conditions are the least settled part; frozen only when its screen is built. |

So the first migration is **two tables**, `tags` and `trip_tags`. The others are added, each
additive, when their slice is built (D3).

### Built-in facts: read where they are

A filter's built-in conditions compile to SQL on the tables that own them (no track decoded, no
`trips.route` read):

| Fact | SQL |
|---|---|
| Rain / heavy rain / low visibility | `trip_weather.rain <> 'none'`, `heavy_rain`, `low_visibility` (current `rules_version` only; an older or missing row is unknown, not "no rain") |
| Tunnel / toll | `EXISTS (SELECT 1 FROM trip_passages WHERE trip_id = trips.id AND kind = ?)`, with a `road_match` `done` row at the current version (otherwise unknown) |
| CarPlay / Bluetooth | `trips.car_audio` |
| Long drive | `trips.distance_m >= 100000` (the `JourneyTag.longDrive` threshold, one constant) |
| Driver / passenger | `trips.rider`, `trips.passenger_mode` |
| After dark (Slice 4) | `EXISTS (SELECT 1 FROM trip_figures WHERE trip_id = trips.id AND analysis = 'day_night' AND key = 'night_duration_s' AND rules_version = ? AND value > 0)`; no current row is unknown |

A fact that is still pending for a drive leaves that drive out of a filter that requires it, and
the filter says how many drives are still being checked (never counted as "no").
`JourneyTag.nightDrive` (21:00–04:00, the Feed's tag) is not a filter fact: the filter's night is
the sun's (D1), so the two never meet on one screen.

### Schema

No `CHECK` constraints (Swift types validate, as `SchemaIndexTests` expects). Each migration has its
saved schema in `CarodoTests/Core/Persistence/Schema/<identifier>.sql`, a row in
`DatabaseMigrationTests.frozenMigrations`, and an upgrade test on a database holding cars, places,
completed drives and one recording drive.

#### `v2_trip_tags` — `tags` (independent, its own iCloud record `Tag`, `.carodo`)

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID made on device |
| `name` | TEXT NOT NULL | display name, trimmed, at most 40 characters (Swift) |
| `normalized_name` | TEXT NOT NULL | case- and diacritic-folded: one live tag per name |
| `icon` | TEXT | SF Symbol from the app's allow-list; unknown or NULL shows the default |
| `color` | TEXT | palette id; unknown or NULL shows the default |
| `created_at`, `updated_at` | REAL NOT NULL | UTC epoch seconds |
| `revision` | INTEGER NOT NULL DEFAULT 1 | `tags_revision` trigger, as `vehicles` |
| `ck_pending`, `ck_metadata`, `deleted_at` | | iCloud, as `vehicles` |

Partial unique index `tags_on_normalized_name` on `(normalized_name) WHERE deleted_at IS NULL`. Two
devices that make the same name offline merge on pull: the older `created_at` wins, the other's
`trip_tags` move to it, and the loser is tombstoned (tested with two in-memory databases).

#### `v2_trip_tags` — `trip_tags` (owned record of a trip, its own iCloud record `TripTag`, `.carodo`)

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | deterministic UUID of `(trip_id, tag_id)` (`TripTagLink.id`): every sync path keys a record by one UUID, and the same tag added on two devices is one record |
| `trip_id` | TEXT NOT NULL | the trip; **no foreign key** (an owned record with its own iCloud record: it may arrive before its trip) |
| `tag_id` | TEXT NOT NULL | the tag; no foreign key; a missing or deleted tag hides the row |
| `created_at`, `updated_at` | REAL NOT NULL | UTC epoch seconds |
| `revision` | INTEGER NOT NULL DEFAULT 1 | `trip_tags_revision` trigger |
| `ck_pending`, `ck_metadata`, `deleted_at` | | iCloud; removing a tag from a drive tombstones the row, adding it again revives it |

Unique index `trip_tags_on_pair` on `(trip_id, tag_id)`; index `trip_tags_on_tag` on
`(tag_id, trip_id) WHERE deleted_at IS NULL` (filter and totals by tag).

**A tag edit never touches `trips`:** no `ck_pending`, `revision` or `updated_at` on the trip, so
tagging never re-sends a track (each trip push sends its `CKAsset`) and never rewrites the trip row
in WAL. An older build that edits the trip cannot drop its tags, because they are not in its
payload.

#### `v3_trip_figures` — `trip_figures` (derived from a trip, local only; **built early**, `trip-figures.md`)

**Built 2026-11-29 (carodo-ios `3a187fcf`) with `new_roads` only, `trip_new_roads` dropped without a copy (one or two testers). Slice 4 adds the `day_night` analysis and needs no migration.** The text below is the design it followed.

**One general table of a drive's derived figures (owner, 2026-11-29)**, created with its first
analysis, the day/night split; not on `trips` (a sweep would rewrite the wide row with its `route`
blob in WAL). It replaces "one table per shape of fact" (owner, 2026-11-23) for figures that are a
few numbers per drive: a new such figure is a new `analysis` id and its code, with no migration.
`docs/data-model.md` (the "one table per shape of fact" paragraph and `trip_new_roads`) changes in
the same change as the migration.

| Column | Type | Notes |
|---|---|---|
| `trip_id` | TEXT NOT NULL | → `trips(id)` ON DELETE CASCADE |
| `analysis` | TEXT NOT NULL | persisted id of the analysis (`day_night`, `new_roads`): its rows are computed, versioned and replaced together |
| `key` | TEXT NOT NULL | persisted figure name carrying its unit (`day_duration_s`, `night_distance_m`) |
| `value` | REAL NOT NULL | SI |
| `rules_version` | INTEGER NOT NULL | the analysis's version; older rows are computed again, other analyses untouched |
| `basis` | INTEGER | optional: the 64-bit fingerprint of the inputs the figures were computed from (exact as INTEGER, not REAL); a changed input is computed again |

Primary key `(trip_id, analysis, key)`, `WITHOUT ROWID`. Rules for every analysis:

- **Only a few SI numbers per drive.** An analysis with lists, blobs or text values (`trip_passages`,
  `trip_gaps`, `trip_weather`'s sky and rain) keeps a table of its own.
- **`analysis` and `key` are names that are data** (iOS invariant 8): never renamed without a
  migration; a key carries its unit, as a column name does.
- **An analysis writes all its keys in one transaction, a zero included.** No row for an analysis
  reads as not computed (unknown, hidden), never as 0; a zero left out would read as unknown and be
  computed again on every run.
- Never synced or backed up; a write never sets `ck_pending`, `revision` or `updated_at` on `trips`.

**`day_night`** (D1), keys:

| Key | Notes |
|---|---|
| `day_duration_s`, `night_duration_s` | elapsed seconds of the trimmed drive in daylight and after dark; they sum to the trimmed elapsed duration |
| `day_distance_m`, `night_distance_m` | GPS distance, the same total as `trips.distance_m` (a healed gap counts at the time it spans) |

`rules_version` is `DayNightSplit.rulesVersion`; no `basis` (the derive below runs on every input
change). Computed **in the derive that already decodes the track** (`SummaryRefresh`, on completion,
trim, join, split and arrival from iCloud), in the transaction that writes the derived summary, so no
second decode and no extra trigger to remember; a sweep selects the drives with no `day_night` rows
at the current version, for drives derived before the table or under older rules (200 per
transaction, off the main actor). The elevation comes from `SunPosition` (no second solar model),
sampled per fix; a fix pair across the threshold is split by interpolating the crossing time.

**`new_roads` moves in (owner, 2026-11-29):** key `new_road_m`, `NewRoads.rulesVersion`, its hash in
`basis`; `NewRoadCounter` and its reads (`details(for:)`, `newRoadM(matching:)`, `newRoadHistory()`)
read and write `trip_figures`, so one mechanism stores and invalidates every derived figure.

- **No copy.** The figures are derived, never synced or backed up, and the whole history counts in
  under a second (`NewRoadsPerformanceTests`): the first run on the new build counts every drive into
  the new table; until it finishes the figure is hidden, as for any drive not counted yet.
- **`trip_new_roads` is not dropped in `v3`.** An older TestFlight build installed over the new one
  still reads it: `details(for:)` (`GRDBJourneyRepository+Places.swift`) joins it in the read behind
  the whole Journeys page, so a missing table fails the page, not only the figure. The new build
  stops writing it; the table stays, small and harmless (an older build finds its figures out of
  date and counts them again). A later migration drops it (P6) once no tester runs a build that reads
  it, before the App Store 1.0 build at the latest.

#### `v4_tag_rules` — `tag_rules` (independent, its own iCloud record `TagRule`, `.carodo`; with Slice 3)

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID made on device |
| `tag_id` | TEXT NOT NULL | the tag it applies; no foreign key; a missing or deleted tag disables the rule |
| `is_enabled` | BOOLEAN NOT NULL DEFAULT 1 | paused without deleting |
| `vehicle_id` | TEXT | optional car; no foreign key |
| `car_audio` | TEXT | optional `any`, `carplay`, `bluetooth` |
| `rider` | TEXT | optional `driver`, `passenger` |
| `min_distance_m`, `max_distance_m` | REAL | optional GPS distance bounds, meters |
| `fact` | TEXT | optional built-in fact id (`rain`, `tunnel`, `toll`, `long_drive`, `after_dark`), a Swift enum mapped to the SQL above |
| `created_at`, `updated_at` | REAL NOT NULL | UTC epoch seconds |
| `revision` | INTEGER NOT NULL DEFAULT 1 | `tag_rules_revision` trigger |
| `ck_pending`, `ck_metadata`, `deleted_at` | | iCloud |

Start and end place conditions wait for D4 (a trip stores no place id). Added to `trip_tags`, with a
default so existing rows read as before:

| Column | Type | Notes |
|---|---|---|
| `source` | TEXT NOT NULL DEFAULT `'user'` | `user` or `rule` |
| `rule_id` | TEXT | the rule that applied it; no foreign key |
| `dismissed_at` | REAL | the person removed a rule's tag from this drive: hidden, and no rule applies it again |

**Rule-applied tags are derived, never synced** (D2): each device applies the synced rules to its own
drives, so "Apply to existing drives" on 500 drives writes 500 local rows and sends nothing. What
syncs is the person's own act: a tag added by hand (`source = 'user'`) and a dismissal (a `TripTag`
record carrying `dismissed_at`). A rule's row never sets `ck_pending`; a dismissal does.

### `DataOwnership`

| Reference | Owner | Relation |
|---|---|---|
| `tags`, `tag_rules` | — | independent |
| `trip_tags.trip_id` | `trips` | `ownedRecord(purgedWithOwner: false)`: tombstoned with the trip's tombstone (each deletion reaches iCloud), removed by its own record's deletion, as `vehicle_logs` (no FK) |
| `trip_tags.tag_id` | `tags` | `referencing` (a table has one owner): the tag's delete tombstones its links in its transaction, one `TripTag` deletion each, no trip record re-sent |
| `tag_rules.tag_id` | `tags` | `referencing`: the tag's delete tombstones its rules |
| `tag_rules.vehicle_id` | `vehicles` | `referencing`: kept; a missing car makes the rule match nothing, and the rule list says so |
| `trip_tags.rule_id` | `tag_rules` | `referencing`: a deleted rule leaves its rows; a sweep drops a rule's undismissed rows when the rule goes |
| `trip_figures.trip_id` | `trips` | `derived` (FK CASCADE); `trip_new_roads` stays classified until its drop |

`DataOwnershipTests` reads `*trip_id` / `*vehicle_id` columns only; `tag_id` and `rule_id` are new
kinds of reference, so a test classifies them in the same change (owner `tags` in
`DataOwnership.Owner`; `tagRules` with Slice 3). `eraseOrder` adds `trip_figures` and `trip_tags` before `trips`, then
`tag_rules`, `tags`.

### Privacy, backup and sync

- **Private (P5, P7):** tags and rules can name routines, people or places. They stay on the
  device, in the person's iCloud (payload in `encryptedValues`, as every record) and in `.carodo`;
  never the Carodo backend, the Feed, analytics or `tracking_events` (no tag name in a log line).
- **Feed unchanged:** the Feed keeps `JourneyTag.nightDrive`, `longDrive` and weather (ADR 0007);
  `docs/api/carodo-api.yaml` does not change.
- **`.carodo`:** optional `tags`, `tripTags`, `tagRules` arrays on `BackupDocument`;
  `formatVersion` stays 1, an older file restores as before. An older build that restores a newer
  file drops its tags (pre-release: accepted, written in `docs/specs/backup.md`).
- **iCloud:** record types `Tag`, `TripTag` (Slice 2) and `TagRule` (Slice 3), each deployed to
  CloudKit Production (`docs/operations/cloudkit.md`) before the TestFlight build that sends it. A
  `TripTag` whose trip or tag is not here yet is kept and hidden until it arrives (`docs/sync.md`,
  Pull).
- **CSV export (Slice 4):** started by the person from the share sheet, like GPX; exact local times
  and the trip's own name only (no coordinates, no place names unless D5 says so); "GPS distance",
  never an odometer column (P2). A line in `docs/privacy.md`.

### Vocabulary

"Night" already means 21:00–04:00 (`PartOfDay.isNight`, the Night Drive tag) and the weather's
`sunlit` means the sun at a drive's end. The sun-based split is named **after dark** /
**daylight** (Vietnamese: *sau khi trời tối* / *ban ngày*, final copy in the catalog), a glossary
row in `docs/copy-and-localization.md`, and `DayNightSplit` in code (no `night` name shared with
`PartOfDay`).

### Slices

1. **Slice 1 — `v2_trip_tags` and the repository (no UI):** migration, saved schema, upgrade test,
   `DataOwnership` with the new references, `TagRepository` (GRDB + in-memory), `tags` rename/merge
   rules, `JourneyFilter` gaining `tagIDs` and the built-in facts as SQL (`EXPLAIN QUERY PLAN` in
   `SchemaIndexTests`).
2. **Slice 2 — Tagging and the filter, with sync:** tag picker on Journey Detail and its edit sheet,
   a small tag list (rename, icon, colour, delete), Explore filter chips for tags and facts;
   `Tag` / `TripTag` in `CloudRecordCoding` and `.carodo`. Simulator screenshots (Light, Dark,
   xxxLarge, Vietnamese).
3. **Slice 3 — Rules (`v4_tag_rules`):** Add Rule screen (tag, car / CarPlay, driver, distance,
   fact), evaluation after a drive's derive and after its enrichments settle, "Apply to existing
   drives", dismissals; `TagRule` record.
4. **Slice 4 — Driving Log (no migration; `trip_figures` exists):** the `day_night` analysis,
   `DayNightSplit` in `SummaryRefresh`, the sweep, the
   filtered summary (drives, GPS distance, total / daylight / after-dark time) and CSV export.
   Slices 3 and 4 are independent; the migration numbers follow the order they merge.
   User story (learner drivers, first markets US and Australia): "I tag my practice drives, filter
   by the tag, and see my total and after-dark hours; I export them as CSV to copy into my official
   log." Carodo keeps a record of the practice and certifies nothing: no goals, no regional rules,
   no supervisor, no signature, no PDF (owner, 2026-11-29; the learner logbook slice is dropped).
   Copy says it does not replace an official logbook. Goals or a PDF come back only if real users
   ask, each as a later additive migration.

## 3. Acceptance criteria

- Upgrading a `v1_initial` database with cars, places, completed drives and a recording drive to each
  new migration keeps every row, passes `PRAGMA foreign_key_check` and matches a fresh install
  (`DatabaseMigrationTests`).
- Filtering 2,000 drives by any mix of tags and built-in facts runs on indexes (`EXPLAIN QUERY PLAN`
  in `SchemaIndexTests`), decodes no track and reads no `trips.route`.
- Adding or removing a tag, deleting a tag used on 500 drives, or applying a rule to 500 drives sets
  no `ck_pending` and no `revision` on `trips` (no track re-sent).
- A rule's tag is never sent to iCloud; a dismissal is, and a second device then never applies that
  rule's tag to that drive.
- A drive from 17:30 to 18:40 local across sunset gives `day_duration_s + night_duration_s` equal to
  its trimmed elapsed duration and a split at the sun's crossing, tested in two time zones and
  across a DST change; computing it decodes the track once, in the derive.
- `trip_figures` writes never touch `trips`.
- After `v3_trip_figures`, every drive's new road is counted again into `trip_figures` with the same
  figures as before; an older build opened on the upgraded database still loads the Journeys page.
- No tag or rule name in a Feed payload, analytics or `tracking_events` (P5).
- The recording path (`LocationSource → RouteRecorder → DriveSessionManager`) is unchanged; tagging,
  rules and the split run after a drive completes.

## 4. Decisions for the owner

| ID | Decision | Recommendation |
|---|---|---|
| **D1** | **What "after dark" means for the Driving Log.** (a) the sun below the sunrise/sunset horizon (`SunPosition`, already used by the badges); (b) civil twilight (−6°), as some learner logbooks count it; (c) a fixed local clock window (18:00–05:00 or 21:00–04:00). | **(a)**, one rule worldwide on the device; no preset per region (no regional rules, owner, 2026-11-29). The Feed's Night Drive stays 21:00–04:00. |
| **D2** | **Rule-applied tags: synced or derived?** (a) derived, each device applies the synced rules, only hand-added tags and dismissals sync; (b) every applied tag synced. | **(a)**: a rule applied to hundreds of drives sends nothing, and the result cannot drift from the rules. |
| **D3** | **Migrations by slice:** `v2_trip_tags` (`tags`, `trip_tags`) now; `trip_figures` and `tag_rules` each with its slice; or all five tables in one `v2` now. | **By slice.** Migrations freeze when they reach `main`; the rule conditions are the least settled and should freeze last. Each later migration is additive. |
| **D4** | **Start/end place in a rule.** A trip stores no place id; matching needs each trip's end (and start) inside a place's radius, re-evaluated when a place moves or its radius changes, and an index on the start. In Rule v1, or later? | **Later.** Rule v1: car / CarPlay, driver, distance, built-in fact. |
| **D5** | **Driving Log export:** CSV only; place names in it or not; PDF later. | **CSV first, without place names** (the trip's own name and times only); no PDF (owner, 2026-11-29). |
| **D6** | **Branching:** a worktree from `main`; each migration merges with its finished slice; never install a build with a new migration on a primary iPhone without a `.carodo` backup first. | **Approve.** |
| **D7** | **Same tag name made on two devices offline:** merge into the older tag (its drives moved), or keep both and let the person merge. | **Merge into the older** (automatic, tested with out-of-order batches). |
| **D8** | **A built-in fact still pending** (weather not looked up, road not matched yet) when filtering: leave the drive out and show "N drives still being checked", or treat it as "no". | **Leave out and say so** ("Unknown is not zero"). |

## 5. Non-goals and assumptions

- **Non-goals:** a change to the Feed API; tags shared publicly; replacing `JourneyAnalytics`;
  inferring an odometer from GPS distance (P2); official logbook submission or a certified record;
  practice goals, regional rules and a PDF report (owner, 2026-11-29).
- **Places keep their role, not tags** (2026-11-28): a place already has a fixed `role` (Home, Work,
  School, Family, Other) and its point of interest's category, and a trip keeps no link to a place
  (derived when read). Where places meet tags is a rule condition "starts or ends at a place" (D4,
  later). Tags on places, if ever wanted, reuse `tags` through a `place_tags` table of their own:
  `tags` names nothing trip-specific, so this plan does not block it.
- **Not addressed here, open for later:** the track decodes that repeat today
  (`DriveFactReader.loop` on each badge count, `RouteProvinceSource` after a relaunch) could become
  derived rows computed in the same derive; a separate plan if measured worth it.
- **Assumptions:** tens of tags and rules per person; `trip_tags` and `trip_figures` grow
  linearly with drives (a few rows per drive per analysis: thousands to tens of thousands).
