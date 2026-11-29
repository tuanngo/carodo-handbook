# Trip figures: one table for a drive's derived figures

Status: **done (carodo-ios `3a187fcf`, 2026-11-29)**, approved by the owner F1–F3 (schema, P6). Pulled database (37 drives): every figure counted again equals the dropped one. Device pass open: install over build 3, Journeys shows the same new-road figures. Direction set by
the owner 2026-11-29 (`trip-tags-and-driving-log.md`, `v3_trip_figures`); built early, before
Slice 4, because TestFlight has one or two testers (owner, 2026-11-29).

## 1. Goal

One general table, `trip_figures`, holds the few numbers an analysis derives per drive, so a new
figure is an `analysis` id and its code, never a migration. Its first analysis is the one that
exists: `new_roads` moves in, and `trip_new_roads` is dropped. The day/night split (Slice 4) then
needs no migration of its own.

Nothing on screen changes: every new-road figure reads as before once it is counted again.

## 2. Schema (migration `v3_trip_figures`, P6)

```sql
CREATE TABLE trip_figures (
  trip_id       TEXT    NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
  analysis      TEXT    NOT NULL,   -- persisted id: 'new_roads'
  key           TEXT    NOT NULL,   -- persisted, carries its unit: 'new_road_m'
  value         REAL    NOT NULL,   -- SI
  rules_version INTEGER NOT NULL,
  basis         INTEGER,            -- optional input fingerprint (new_roads: its history hash)
  PRIMARY KEY (trip_id, analysis, key)
) WITHOUT ROWID;
DROP TABLE trip_new_roads;
```

The rules every analysis follows are in `trip-tags-and-driving-log.md` (`v3_trip_figures`): a few
SI numbers only; `analysis` and `key` are names that are data (iOS invariant 8); an analysis writes
all its keys in one transaction, a zero included; never synced or backed up, never touches `trips`.

**Drop, no copy.** `docs/data-model.md#migrations` asks for copy then drop in one migration; a
derived table needs no copy: the figures are never synced or backed up, and `NewRoadCounter`
counts the whole history again in under a second (`NewRoadsPerformanceTests`). Until that first run
ends a drive's figure is hidden, as for any drive not counted yet.

**Drop now, not later.** With one or two testers, an older build installed over this one is
unlikely; such a build would fail the Journeys page (`details(for:)` joins `trip_new_roads`) until
the newer build is installed again. Testers are told in What to Test not to go back to an older
build. Keeping the table for a later drop would cost a second migration for nothing.

No index beyond the primary key: a drive's figures are found by `trip_id` (details, period
aggregate), and the counter reads every `new_roads` row in one scan of a small table.

## 3. Code

- **Domain:** `TripAnalysis` (persisted raw values; one case, `newRoads = "new_roads"`) and the key
  `new_road_m` beside `NewRoads`. No generic store API yet: `newRoadHistory`, `newRoadRoutes` and
  `saveNewRoads` keep their signatures and change their SQL; a general write comes with the second
  analysis, when its shape is known.
- **Persistence:** `DatabaseManager` registers `v3_trip_figures`;
  `GRDBJourneyRepository+NewRoads` (period aggregate, history, upsert, delete) and
  `GRDBJourneyRepository+Places` (`details(for:)`) read and write `trip_figures` with
  `analysis = 'new_roads' AND key = 'new_road_m'` and the current `rules_version`.
- **Ownership:** `DataOwnership` classifies `trip_figures.trip_id` as `derived` and lists it for
  erase in place of `trip_new_roads`.
- **Comments** that name `trip_new_roads` (`NewRoads`, `NewRoadCounter`, `RouteHeat`,
  `JourneyDetails`, `TripStores`) name `trip_figures`.

## 4. Tests

- `DatabaseMigrationTests`: `v3_trip_figures` in `frozenMigrations`, its schema saved in
  `Schema/v3_trip_figures.sql`; the upgrade test (a database with drives and `trip_new_roads` rows)
  ends with no `trip_new_roads`, an empty `trip_figures`, every drive kept and
  `PRAGMA foreign_key_check` clean.
- `NewRoadCounterTests`: raw SQL moves to `trip_figures`; a drive counted 0 m keeps its row (a
  second run counts nothing); a figure under an older `rules_version` is counted again; a deleted
  drive's row goes.
- `DataOwnershipTests`, `GRDBVehicleRepositoryTests`, `LocalDataEraseTests`,
  `NewRoadsPerformanceTests`: the table name.
- A check on the owner's pulled database (`drive-data/`, not committed): the sum and each drive's
  `new_road_m` before the migration equal the figures counted after it.

## 5. Docs (carodo-ios, same change)

- `docs/data-model.md`: Migrations row `v3_trip_figures`; the "one table per shape of fact"
  paragraph replaced by the rule for `trip_figures` (owner, 2026-11-29); `### trip_new_roads`
  becomes `### trip_figures` with the `new_roads` analysis; Ownership table.
- `docs/architecture.md`: the derived-data and new-road rows.
- `docs/specs/journeys.md`, `docs/specs/passport.md`: the table name.
- Handbook `trip-tags-and-driving-log.md`: `v3_trip_figures` done; Slice 4 needs no migration.

## 6. Done means

`task lint`, `task warnings`, `task test` pass; the pulled-database check matches; no screen
changes, so no screenshots. Device: install over build 3 on the owner's iPhone, open Journeys and a
drive with new road, and see the same figures once the count has run.

## 7. Decisions for the owner

| ID | Decision | Recommendation |
|---|---|---|
| F1 | Approve the `v3_trip_figures` schema above (P6) | Approve |
| F2 | Drop `trip_new_roads` in the same migration, without copying its rows | Yes: derived, recounted in under a second, one or two testers |
| F3 | Table name `trip_figures` | Yes: "figure" is already the name of a new-road value (`NewRoads.Figure`) |
