# Day and night figures (`trip_figures`, analysis `day_night`)

Status: **done (carodo-ios `9f51eaea`, 2026-11-29)**, approved N1–N5. Pulled database: 39 drives split, four keys each, durations and distances sum to `elapsed_duration_s` and `distance_m`, new roads unchanged; 2,000 synthetic drives ~0.25 s from nothing, ~13 ms with nothing stale (Debug, simulator). Open: an iPhone timing. The data half of Slice 4 of
`trip-tags-and-driving-log.md`: each drive's time and distance in daylight and after dark, stored,
so a filter or a period total never decodes a track. Nothing on screen changes in this slice; the
Driving Log screen and the CSV export stay in Slice 4. No migration: `trip_figures` exists
(`trip-figures.md`).

Owner, 2026-11-29: keep two thresholds, each in the `Configuration` of the place that uses it
(Replay dark below civil dusk −6°; the Driving Log after dark below sunset −0.833°, D1), and reuse
Replay's crossing search instead of writing a second one.

## 1. Audit (what exists)

- **`SunPosition.elevationDegrees(latitude:longitude:at:)`**: the sun's height from a UTC instant
  and a position. No time zone: the split is the same whatever zone the phone or the drive had.
  The zone only places totals in a day or a month (`Journey.localCalendar`, already there) and
  prints local times in the CSV.
- **`DriveLight.make`** (Replay): steps the drive by 60 s of recorded time, bisects each change of
  side of the threshold to the second, drops two flips closer than 60 s (GPS jumping at twilight),
  then maps the flips onto Replay's story time. The search is the problem `day_night` has; the
  story mapping and the −6° threshold are Replay's own.
- **`PartOfDay`** (seven parts, clock hours in the drive's zone, Feed / share card / narrative) and
  **`JourneyTag.nightDrive`** (21:00–04:00) are clock concepts and stay as they are; they never
  share a screen with the sun's night (plan, D1).
- **Where summaries are derived:** not one place. Completion (`TripWriter`), trim (`JourneyTrim`),
  join (`WaitJoining`), gap healing, restore (`GRDBBackupStore`), iCloud (`CloudSyncService`) and the
  rules refresh (`SummaryRefresh`) each derive. The earlier plan text ("computed in the derive that
  already decodes the track, `SummaryRefresh`") would put a call in seven write paths.
- **`NewRoadCounter` + `JournalUpkeep.countNewRoads`**: a background run on every journal change
  while no drive records; it finds stale figures by a `basis` built from `RouteStamp` (written in
  the same statement as the route by every path above), so no write path has to remember it.
- **`trips.route`**: the display route, each point with its UTC time (`RouteCoding`), already read
  by the new-road count; `trips.distance_m`, `departed_at`, `started_at`, `ended_at`,
  `elapsed_duration_s` beside it.

## 2. Design

### 2.1 One crossing search, two users

`SunCrossings` (pure, `Core/Domain`, beside `SunPosition`): over a recorded time range, with a
position for each instant and a threshold, returns whether the range starts below the threshold
and the instants it crosses it: step, bisect to the second, drop close pairs. Its `Configuration`
holds `stepS` and `minimumGapS`; the threshold is passed by the caller.

- `DriveLight.make` calls it with `DriveLight.Configuration.darkBelowDegrees` (−6°) and maps the
  crossings onto the story, as today. Its tests stay as they are and pass unchanged.
- `DayNightSplit` calls it with `DayNightSplit.Configuration.nightBelowDegrees`
  (`SunPosition.horizonDegrees`, −0.833°).

### 2.2 `DayNightSplit` (pure)

From a drive's display route and its summary fields:

- **Window:** the elapsed window the summary already defines: from `departed_at` when it is before
  `started_at`, else `started_at`, to the kept end, read through `Journey.elapsedDurationS` (one
  definition, not a second). The two durations below sum to `elapsed_duration_s`.
- **Position at an instant:** interpolated along the route by time; before the first point the
  first point, after the last the last (a lead-in, a parked end).
- **Durations:** the window cut at the crossings: `day_duration_s`, `night_duration_s`.
- **Distances:** each route segment's length goes to day or night by time, a segment that crosses
  is split by time at the crossing; the two are then scaled so they sum to `trips.distance_m` (the
  display route is simplified, so its own length is a little shorter: GPS distance stays the one
  figure, P2, and day + night always equals it).
- **No route or one point:** no rows (not computed; the filter reads it as unknown).

### 2.3 Stored (`trip_figures`, stored names: iOS invariant 8, N3)

Analysis `day_night`, keys `day_duration_s`, `night_duration_s`, `day_distance_m`,
`night_distance_m`, all four in one transaction, zeros included; `rules_version` =
`DayNightSplit.rulesVersion` (1); `basis` = `StableHash` of `started_at`, `departed_at`,
`ended_at`, `elapsed_duration_s` and the drive's `RouteStamp`.

Which drives: every completed trip in the journal with a route, driver and passenger alike (N4):
the split is a fact of the drive; who drove is the filter's business.

### 2.4 Run: beside the new-road count, not in the write paths (N1)

`DayNightCounter` (actor, `Core/Atlas`, beside `NewRoadCounter`): reads the small columns and the
stored `day_night` rows, recomputes the drives whose basis or version differs (oldest first, 200
per transaction), and deletes the rows of drives no longer counted. `JournalUpkeep` runs it in the
same task, right after the new-road count, on the same trigger (journal change, no drive
recording, not erasing). With nothing stale it reads no route.

Cost: one route decode per changed drive, in the background, never on the recording or finish
path; the first run after install computes the whole history once (measured in the slice:
`DayNightPerformanceTests`, 2,000 synthetic drives).

### 2.5 One store API for every analysis (N2)

`TripFigureStore` (protocol, `Core/Repositories`): `storedFigures(of: TripAnalysis)` (per drive:
`rules_version`, `basis`) and `saveFigures(_:of:deleting:)` (all keys of each drive in one
transaction, a drive deleted meanwhile skipped). `GRDBJourneyRepository` implements it once;
`saveNewRoads` and the stored half of `newRoadHistory` move onto it, so `new_roads` and `day_night`
share one read and one write path. The new-road reads on screens (`details(for:)`,
`newRoadM(matching:)`) stay as they are.

## 3. Skills for the agent building it

Load these before writing code and again on the diff (`AGENTS.md`, Skills before code and in review):

| Skill | For |
|---|---|
| `swift-concurrency-pro` | `DayNightCounter` (an actor like `NewRoadCounter`), `@concurrent` entries for the walks over a route, `Sendable` value types, the `JournalUpkeep` task (one run at a time, `[weak self]`, cancelled on erase) |
| `superpowers:test-driven-development` | `SunCrossings` and `DayNightSplit` first as failing tests (both sides of the threshold, the sums, the zone-independence) |
| `superpowers:verification-before-completion` | no "done" before `task lint`, `task warnings`, `task test` and the pulled-database check have run and been read |
| `code-review` (or `superpowers:requesting-code-review`) | the diff against `AGENTS.md`: no duplicated crossing search, unknown is not zero, comments that say why |

`swiftui-pro` is not needed: nothing on screen changes in this slice.

## 4. Tests

- `SunCrossingsTests`: a range across sunset gives one crossing within a second; a flicker shorter
  than `minimumGapS` is dropped; no crossing in a polar summer day (always above).
- `DriveLightTests`: unchanged, green (the refactor keeps its behaviour).
- `DayNightSplitTests`: a drive 17:30–18:40 local across sunset splits at the sun's crossing, and
  the durations sum to `elapsed_duration_s`, the distances to `distance_m`; the same drive with its
  `time_zone` set to another zone, or across a DST change, gives the same figures; a lead-in
  before `started_at` counts at the first point; a drive wholly at night gives `day_* = 0` (stored).
- `DayNightCounterTests` (in-memory database): counts every drive once, a relaunch counts none; an
  edit, a trim or a route derived again (stamp change) counts that drive only; a deleted or trashed
  drive's rows go; counting never writes `trips`; an older `rules_version` is counted again.
- `NewRoadCounterTests`: green on the shared store API.
- Pulled database check (not committed): the new-road figures unchanged; the day/night totals of
  the 44 drives add up to their elapsed time and distance.

## 5. Docs (carodo-ios, same change)

- `docs/data-model.md#trip_figures`: analysis `day_night` (keys, window, basis, which drives).
- `docs/architecture.md`, Algorithms: a row "When a drive crosses a sun threshold" → `SunCrossings`
  (DriveLight and DayNightSplit), and the derived-data table.
- `docs/specs/replay.md`: `DriveLight` uses `SunCrossings` (one line).
- Handbook `trip-tags-and-driving-log.md`: Slice 4 keeps the screen and the CSV; the
  "computed in the derive" text replaced by the counter (N1).

## 6. Done means

`task lint`, `task warnings`, `task test` pass; the pulled-database check holds; no screen
changes, so no screenshots. No device check needed beyond the first launch (a background run
like the new-road count).

## 7. Decisions for the owner

| ID | Decision | Recommendation |
|---|---|---|
| N1 | Compute in a background counter beside the new-road count (stale by `basis`), not in each of the seven paths that derive a summary | **Counter.** One place, nothing to remember in a write path; the same pattern as new roads |
| N2 | One store API for every analysis now, `new_roads` moved onto it | **Yes:** the second analysis is when the shape is known |
| N3 | Stored names: analysis `day_night`; keys `day_duration_s`, `night_duration_s`, `day_distance_m`, `night_distance_m` | Approve (never renamed after) |
| N4 | Every completed drive with a route, passengers too | **Yes:** a fact of the drive; the Driving Log filters by driver |
| N5 | Split from the display route (no track decode), distance scaled to `distance_m` | **Yes:** the route has every point's time; minutes-level precision is what a log needs |
