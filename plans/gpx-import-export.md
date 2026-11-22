# GPX import and export

Status: Approved (owner, 2026-11-22): decisions 1-6 as recommended; horizontal accuracy becomes
nullable at rest (below, Accuracy): done (carodo-ios `d82df11`). Slice 1 (export) done: carodo-ios `d850196`. Slice 2 (reader) done: carodo-ios `ddb4ea6`. Slice 3 (import) done: carodo-ios `ddf7101`. Left: slice 4 (Open in Carodo, after TestFlight feedback). Spec:
[`../drafts/gpx.md`](../drafts/gpx.md). Needed before the first TestFlight build.

```text
Outcome:
  One journey leaves Carodo as a GPX file through the share sheet; GPX files from other apps
  become journeys in the journal. Settings gains a Data group.

User story:
  As a tester I send yesterday's drive to a friend or to QGIS, and I bring the drives my old app
  recorded into Carodo so my journal starts complete.

Owner decisions needed: below (1-6), each with a recommendation.
Spec (Ready?) and mockups: drafts/gpx.md, Draft. Two small screens (export sheet, import result);
  no mockup proposed: both are a grouped list in the settings style.
Non-goals: FIT/KML/TCX/GeoJSON; whole-journal GPX (the account export, later, reuses the writer);
  splitting one long track into several drives; importing routes (<rte>) or waypoints; uploading
  to Strava through its API; editing a track on import.
Constraints: P1 (offline, no account), P3 (UTC, SI), P5 (privacy trim by default on a shared
  route), P6 (Info.plist type, a new persisted raw value), iOS 4 (an imported track is raw samples
  like any other), "Foreign bytes get bounds".
```

## Today (files read)

- **Export is already decided, not built**: `docs/specs/account.md` (Decided, GPX: GPX 1.1,
  `TrackPointExtension` v2 for speed and course, accuracy in a Carodo namespace, UTC);
  `docs/specs/backup.md` (Three ways data leaves the device); `docs/privacy.md` (Data lifecycle).
  No GPX code exists (`grep -ri gpx Carodo` is empty).
- **Developer mode forbids a raw GPX export** (`docs/specs/developer-mode.md`, owner): it was about
  a whole-database dump from a hidden screen. A per-journey export the person chooses, with the
  privacy trim on by default, is a different thing; the spec should say so (decision 6).
- **Restore is the path an import reuses**: `GRDBJourneyRepository+Backup.swift`
  (`insertTrip(_ BackupTrip, …)` writes `trips` + `trip_tracks` in one statement pair) and
  `GRDBBackupStore.restore` (one transaction, then `SummaryRefresh.derive` for each added trip).
  An import builds `BackupTrip`s with a track packed by `TrackCodec.encode([TripSample])`.
- **Provenance**: `DriveStart` (`Core/Domain/Journey/Journey.swift`: manual, auto, shortcut,
  connected) is `trips.start_trigger`; `trip_points.source` exists but `TrackCodec` v2 does not
  pack it (`docs/data-model.md`), so a packed track cannot say "imported" per fix. Trip level it is.
- **Privacy trim**: `PrivacyZone.cutting(_:startBy:endBy:along:)` with the private places' ends,
  as `ShareCardModel` does (`Features/Journeys/ViewModels/Share/ShareCardModel.swift`, ~l.100).
- **UI hooks**: Journey Detail's ⋯ menu (`JourneyDetailView.swift`, `moreMenu`, ~l.780);
  `TripReportSheet` already hands a prepared file to `ShareLink`; `DiagnosticsExport` is a
  `Transferable` temp file (`Core/Diagnostics/DiagnosticsExport.swift`). Settings groups:
  `SettingsView.swift`, `docs/specs/settings.md` (Backup & restore sits under Privacy today).
- **File types**: `project.yml` exports `app.carodo.backup` and declares it a document type
  (`LSSupportsOpeningDocumentsInPlace: false`). No GPX type is declared; iOS has no system GPX
  UTType, so `com.topografix.gpx` must be an imported declaration.
- **Pattern for a bounded foreign-file reader**: `GeofencyImport+Debug.swift` (size cap, count
  cap, typed errors, pure).

### The three reference apps

| | Export | Import | Take |
|---|---|---|---|
| Driveline | hand-written XML, `trkseg` split on a time gap, stats in its own namespace, speed in `TrackPointExtension` **v1** (where `speed` is not defined) | none | segment split; file naming and sanitising; typed export errors |
| PathTracker | `Transferable` `FileRepresentation` built when the target is picked; hides private zones before export | `XMLParser` delegate; `trk`/`rte`/`wpt`; duplicate = 80 % of the span already recorded | `Transferable`; the parser's shape; the duplicate rule (tightened) |
| OutRun | through GPXKit (a package) | GPXKit → workout, `type` mapped | nothing: a package is a P6 cost for ~300 lines we can own |

Carodo does better than each on: bounds on a foreign file, no external entities, v2 extension,
invalid values omitted instead of 0, privacy trim by default, round-trip test.

## Proposal

New code (names checked against the codebase; no `GPX*` type exists):

- `Core/GPX/GPXWriter.swift`, pure `nonisolated enum`: `GPXDocument` → `Data`. Streams into a
  buffer, escapes text, fixed decimals with the POSIX locale.
- `Core/GPX/GPXReader.swift`, pure: `Data` → `GPXDocument` through `XMLParser`
  (`shouldResolveExternalEntities = false`), with `Limits` and a typed `ReadError`.
- `Core/GPX/GPXExport.swift`: `Transferable` file for `ShareLink`, built `@concurrent` from
  the journey's track (the one track loader), trim and optional privacy cut.
- `Core/GPX/GPXImport.swift` (calls the `.carodo` restore path): tracks → `BackupTrip`s
  (packed track, `startTrigger = "imported"`), duplicate check, one transaction per file through a
  new `JournalStore.importTrips` that calls `insertTrip` + `SummaryRefresh.derive`.
- `DriveStart.imported`; the Feed publisher skips it; nothing asks "Is this you driving?".
- UI: `Features/Journeys/Views/Detail/GPXExportSheet.swift`; Settings Data group with
  `.fileImporter` and `Features/Settings/ViewModels/GPXImportModel.swift`.
- `project.yml`: `UTImportedTypeDeclarations` for `com.topografix.gpx` (extension `gpx`, MIME
  `application/gpx+xml`, conforms to `public.xml`). `xcodegen generate`.

### Slices (each one commit, proven)

1. **Writer + export sheet.** `GPXWriter` + tests (escaping, segments, invalid values omitted,
   UTC milliseconds, v2 namespace, a golden file); the sheet with Hide start and end; the ⋯ entry.
   Strings EN/VI. Screenshots Light/Dark/xxxLarge/VI. Manual: open the file in QGIS and Komoot
   (synthetic route only).
2. **Reader.** `GPXReader` + tests: Strava, Garmin, Komoot, GPX 1.0 and Carodo shaped synthetic
   files; damaged, truncated, entity-bomb, oversized, no-time, `rte`-only, 181° longitude.
3. **Import into the journal + Settings Data group.** `GPXImport`, `DriveStart.imported`,
   duplicate rule, vehicle pick, result line; tests on an in-memory database: round trip export →
   import equal, re-import skipped, overlap skipped, all-or-nothing per file, never published.
   Docs: `docs/specs/gpx.md` (from the draft), `settings.md`, `journey-detail.md`, `backup.md`
   table, `account.md` (export reuses the writer), `data-model.md` (`imported`), `privacy.md`.
4. *(Optional, decision 5)* **Open in Carodo** from Files, AirDrop and other apps' share sheets.

### Accuracy (owner, 2026-11-22: nullable)

Its own commit before slice 3 (a schema and codec change, iOS invariant 6, pre-release):

- `trip_points.horizontal_accuracy_m` becomes `REAL` (NULL = unknown), edited in `v1_initial`;
  the app on simulator and iPhone is reinstalled (pull with `task pull-db` first, restore from a
  `.carodo`).
- `TrackCodec` **version 3**: horizontal accuracy moves into the optional-field flags (bit 7, free
  today), like the vertical, speed and course accuracies; versions 1 and 2 still decode (always
  present). Tests: v2 golden decodes unchanged, v3 round trip with and without accuracy, damaged
  v3 input.
- In Swift `LocationSample.horizontalAccuracyMeters` keeps Core Location's convention (negative =
  invalid), as the other accuracies already do in the codec, so ~40 call sites keep their type.
  Each one that filters or weights by accuracy is audited: unknown reads as "not judged", never as
  "bad" or as a figure ("Unknown is not zero"). Live recording always has it, so the tracking path
  does not change.
- `docs/data-model.md` (`trip_points`, `trip_tracks` codec v3), ADR 0004 if it names the fields.

### Open technical checks (step 1 of slice 3, before code)

- **Speed without Doppler**: confirm the derive falls back to position-derived speed when
  `speed_mps` is NULL.
- Whether `SummaryRefresh.derive` alone yields departure/arrival and stops on a track with no
  Core Motion (`motion_*` NULL); restored drives suggest yes.

## Organisation

Three layers, each answering one question (OutRun's split of format model and domain mapping;
PathTracker's lazy `Transferable`; Driveline's file naming). Not taken: Driveline's
`ExportingDrive` protocol (one format, so no protocol: Conventions, "Protocols only at real
boundaries") and its stats block in the file (figures are derived again on import).

- `Core/GPX/` (new folder): `GPXDocument` (the file as values: tracks, segments, points, the
  Carodo fields), `GPXWriter`, `GPXReader`. Knows GPX, not Carodo's database. Pure, `nonisolated`.
- Mapping: `GPXDocument` ⇄ a journey's `[TripSample]` + metadata, both ways, in one file, so
  export and import cannot drift apart. The round-trip test lives here.
- Adapters: `GPXExport` (the `Transferable` for `ShareLink`) and `GPXImport` (into the journal
  through the restore path).

No GPXKit (MIT, a P6 package): its point model has no accuracy, pressure or our namespace, so
the fields Carodo needs would still be written by hand; its graph, climbs and distance duplicate
`RouteRecorder` and the elevation analysis; and the reader is the part where we want our own
bounds. What it would save is ~300 lines and a tested parser; the fixtures in slice 2 cover that.

## Round trip and moving drives into TestFlight

- A Carodo file keeps its trip id (`carodo:tripId`). Importing it with that id still here skips
  it; on another iPhone (or after a reinstall) it is imported **with the same id**, so if iCloud
  or a `.carodo` later brings the original, it is the same drive, never a second one. A foreign
  file gets a new UUID.
- GPX carries the track, not the journal: vehicle, rider, edits (name aside), trim, places, fill-ups
  and badges are lost. To carry drives into a TestFlight build the `.carodo` backup is the tool
  (built for exactly that: a reinstall that erases the database; its field names belong to the
  file, so it keeps restoring after the schema freezes). GPX is the fallback for a few drives, or
  when they go through another app.

## Web Replay 3D (carodo-app, later)

Not GPX. The share page's data is `RouteLineString` in `docs/api/carodo-api.yaml` (GeoJSON
coordinates with parallel `t` and `speedMps`, ≤ 2 000 points), and it must stay so:

- **P9**: `t` is seconds re-based to the first point after the privacy trim; a GPX carries
  absolute UTC times to the millisecond, which a public page must never show.
- **P5/P7**: the server holds the simplified, trimmed route of a shared trip only, never raw
  samples (GPX is every fix, with accuracy and pressure).
- Size and parsing: JSON in the existing contract, no XML in a Worker or a browser.

What 3D needs and the contract lacks is elevation: a parallel `altitudeM` array (nullable entries)
on `RouteLineString`, a contract change (P6, `docs/sync.md`) proposed with the web replay plan.
Shared ground: the mapping layer above produces the trimmed `[TripSample]` both the GPX export
(with Hide start and end) and the share upload start from, so the two never cut differently. A
"Download GPX" on the share page, if ever wanted, is made from the public route, with `t` as
offsets and no absolute times.

## Owner decisions (approved 2026-11-22, all as recommended)

1. **Settings Data group**: Import GPX + Backup & restore moved there (Recently Deleted stays under
   Privacy). *Recommend: yes.*
2. **Export default**: Hide start and end **on**, a switch to include them. P5 asks for it; off by
   default would be a shared route without its trim. *Recommend: on.*
   *Changed 2026-11-22 (owner): off by default, the person's own data; the trip id is left out
   when the ends are hidden (TD-83).*
3. **Duplicate rule**: same `carodo:tripId`, or overlap ≥ 50 % of the shorter journey.
   *Recommend: as written; a partial overlap below that imports.*
4. **Imported drives on the Feed**: never (anyone can write a GPX). *Recommend: never, for V1.*
5. **Open in Carodo** (document type for `.gpx`, so AirDrop or a share from Strava lands in
   Carodo): an Info.plist contract (P6) and a second entry point. *Recommend: after TestFlight
   feedback; the Files picker is enough to start.*
6. **Developer-mode line** "No database or GPX export": reword to "no database export; a journey's
   GPX is the person's choice in Journey Detail". *Recommend: yes.*

Contract changes for approval (P6): the `com.topografix.gpx` imported type in `project.yml`; the
persisted raw value `imported` for `trips.start_trigger` (iOS invariant 8: older builds read it
as "not said"); the Carodo GPX namespace URI and its element names (data, invariant 8);
`trip_points.horizontal_accuracy_m` nullable and `TrackCodec` v3 (approved 2026-11-22). No API,
entitlement or dependency change.

## Validation

`task lint`, `task warnings`, `task test`; screenshots of the export sheet, Settings Data group and
the import result (Light, Dark, xxxLarge, Vietnamese). On an iPhone: export a real drive and open
it in another app (the file stays on the device or the owner's Mac; never committed or uploaded
to an outside service without the owner's approval, Development data). No GPS/background check
is needed: nothing on the tracking path changes.
