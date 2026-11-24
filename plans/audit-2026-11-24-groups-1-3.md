# Audit 2026-11-24, groups 1–3: privacy, places, tunnels and tolls

Status: D1–D5 **decided** as recommended (owner, 2026-11-24). **G1 done** (carodo-ios `a43880d`).
**G2 done** (carodo-ios `7cae836`), with three differences from the brief:
- *A merge holds the point, not the whole stop:* the widened circle must hold the point
  (centre within 100 m), not `distance + positionM`, because a visit is a contains test on the point.
  With the 100 m cap, this makes the old 120 m / radius + 40 m rule the same as "within 100 m", so
  `mergeDistanceM` and `mergeMarginM` are gone.
- *Consolidation keeps "the earliest that reaches it":* not the nearest. Nearest merged the owner's
  stands into the named café (spec: oldest first).
- *A private margin is kept:* a stop within 40 m outside a *private* saved place still makes nothing
  (`privateMarginM`), so a stop by the gate of Home is not made into a place next to it or asked of
  Apple. A non-private saved place takes no part. The owner should confirm this rule.

The rules-version bump re-matches every drive, but inside the existing run budget (12 asks a run,
20 drives a run), so no first-launch burst. The 40 m private margin was confirmed by the owner
(2026-11-24). A follow-up, asked by the owner the same day, put every place-detection threshold in a
configuration and the three category lists in one table, `POICategoryRules` (carodo-ios `d2c9b77`,
behaviour unchanged).
**G3 done** (carodo-ios `6ec7844`). It differs from the brief on the stale save: in place of a
`basis` of trip columns (a derive between the read and the save could restore them), the run
*claims* the trip in `trip_enrichments` before reading its track (a `retry` row with no next attempt,
or a `done` row with only `updated_at` moved). Every path that forgets `road_match` deletes that
row, so `savePassages` writes only while the claim it made still stands, and the drive is still the
journal's (not a part, not deleted or trashed). No schema change. Device checks: PV-48 in
technical-debt.md. Source: the
[2026-11-24 carodo-ios delta audit](../audits/2026-11-24-ios-delta-audit.md) (A1–A6, A13, A14, A16,
A17, A22, the two weather log lines). Every item was re-read against carodo-ios `5e42fac`; line
numbers below are from that commit.

## How to start

1. Read `carodo-ios/AGENTS.md` whole. Two of the five audit mistakes under Self-review apply directly:
   "an answer after an `await` belongs to its request" (G1-1, G3-3) and "a change from another device
   does what the same local change does" (G2-3).
2. Take the groups in order, **one commit each**: **G1** (privacy), **G2** (places), **G3** (tunnels
   and tolls). Several small fixes from one review are one outcome (AGENTS.md, Git).
3. For each group:
   - re-read the code first (another session may have moved it), then the brief below;
   - wait for the owner's answers to that group's decisions;
   - write the failing test first, then the fix, then report as `AGENT_WORKFLOW.md` says.
4. Other sessions edit the same tree. Stage only your own paths (`git add <path>`), never
   `git add -A`. At the time of writing, `JourneyWeatherSection.swift`, `InfoPlist.xcstrings` and
   `docs/specs/journey-detail.md` carry another session's uncommitted edits: none of them is in
   scope here except `journey-detail.md` (G3). For that file, stage only your own hunks (HEAD plus
   your change, `git update-index --cacheinfo`).
5. No group changes what is on screen, so no screenshots are needed. G3 needs a device drive for
   its final proof (below).

## Owner decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | G2-1: a stop 100–140 m from a detected place is "merged" today, but the capped 100 m circle does not hold it, so it gets no place and no visit. Merge only when the widened circle (capped at 100 m) holds the stop, and otherwise create a new place under the usual rules? | **Yes.** The spec's "within 120 m (or the grown circle)" then reads "…when the grown circle, at most 100 m, holds it". |
| D2 | G3-4: should a toll station count when the only road past its booth is Apple's guessed gap road (no fix there)? | **No.** Count a toll only on a step between two real fixes. This keeps the spec's "in doubt, nothing". |
| D3 | G3-2: the "no fix for 5 s" sign of being underground fires on every step of a sparse track (a GPX file at 5–10 s spacing). Measure it against the track's own spacing instead: no fix for longer than `max(5 s, 3 × the track's median interval)`? | **Yes.** A live drive (about 1 s) keeps today's 5 s. |
| D4 | G3-5: a drive whose gap re-check failed for good (`gap_route` 'failed') never gets road-matched. Match it on the gaps it has? | **Yes.** A straight gap makes no tunnel passage (in doubt, nothing), but its tolls and its other tunnels still count. |
| D5 | GPX export for the person's own records keeps the trip id (TD-83's reason). It goes through the same share sheet as the hidden file. | **Keep as is** (owner, 2026-11-22: the whole drive is the person's own data). No change in G1; listed so the choice is explicit. |

---

## G1 · Privacy: the GPX export race, coordinates in DEBUG logs, the province cell

```text
Outcome: the file the GPX sheet shares is always the one the switch shows; no log line carries a
  location cell; a cell inside a province boundary is never sent to Apple.
User story: flipping "Hide start and end" while the file is being made, then tapping Share, always
  sends the hidden file, never the full one.
Existing behaviour (files read):
  - Features/Journeys/Views/Detail/GPXExportSheet.swift:49-55: `.task(id: hidesEnds)` calls
    `make(hidesEnds)` (JourneyDetailViewModel.gpxExport, :365-380) and drops a cancelled answer.
  - Core/GPX/GPXExport.swift:36-56: `@concurrent make` never checks cancellation, so a superseded
    run still writes its file.
  - GPXExport.swift:86-92: `write` deletes and re-creates one shared folder, `tmp/gpx`.
  - GPXExport.swift:72-84: the file name comes only from the journey name and its start minute, so
    both modes write the same URL.
  - Failure, switch turned on while the full export runs: the hidden file is written, then the late
    full export wipes the folder and writes the exact file, with the trip id, at the URL the sheet
    shows as hidden. The shown point count and size belong to the other file.
  - Failure, the other order: the shown file has been deleted, so ShareLink fails.
  - Core/Recording/TripWeather.swift:95 logs `startKey=` / `endKey=` with `privacy: .public`.
    The key is "lat,lon (0.1°) | hour" (Core/Weather/WeatherHourReading.swift:47-49).
  - Core/Weather/WeatherLookup.swift:146 logs `cell=\(point.key, privacy: .public)`.
  - Both log lines are DEBUG-only, behind a launch flag, and break P5 ("no raw coordinates in
    logs").
  - Core/Recording/ProvincesCrossedSource.swift:66-75: on `.inside(feature)` with
    `Province(feature) == nil`, the cell is returned still open, so it is later asked of Apple. The
    type's own doc (:17) says a cell inside the boundaries "is answered on the device and never
    sent".
Owner decisions needed: D5 (recommend no change).
Acceptance criteria:
  - Each export writes into a folder of its own (`tmp/gpx/<UUID>/<file name>`), so two runs never
    share a URL.
  - `make` returns without writing when `Task.isCancelled` before the write. If it is cancelled
    after the write, it deletes its own folder and returns. A cancelled task's `await` of a
    `@concurrent` function runs in the same task, so the check sees the cancellation.
  - The sheet clears `tmp/gpx` when it appears and when it is dismissed, so files do not pile up.
    `write` no longer deletes the parent folder: a run must never delete another run's file.
  - `TripWeather.swift:95` and `WeatherLookup.swift:146` no longer log the key or cell. Keep the
    times and conditions; if a cell is needed to debug, use `privacy: .private`.
  - `ProvincesCrossedSource.matched`: `.inside` with no displayable name closes the cell
    (`cell.closed()`, as `.nearBorder` does): unknown, never sent.
  - Tests:
    - CarodoTests/Core/GPX/GPXExportTests.swift: two `make` calls give two different URLs, and
      both files exist afterwards.
    - Same file: a `make` from a cancelled task writes nothing (`Task { … }.cancel()` before the
      await, then check the folder).
    - CarodoTests/Core/Domain/Places/ProvincesCrossedTests.swift (or the source's own test file,
      if one exists): an inside cell whose feature has no displayable name is never passed to the
      lookup closure. Use a counting fake.
Non-goals: changing what either file contains (trip id: D5); the sheet's layout or copy; other
  logs (TrackingLog is covered by TrackingLogFieldsTests).
Spec and docs: docs/specs/gpx.md (Export): one sentence saying each file is made in its own
  temporary folder. docs/privacy.md: no change, since the rule already says it.
Relevant files: GPXExport.swift, GPXExportSheet.swift, JourneyDetailViewModel.swift (read only),
  TripWeather.swift, WeatherLookup.swift, ProvincesCrossedSource.swift and the tests above.
Constraints: no `Task.detached`; no `try?` on the write that would turn a failure into `.ready`.
  The existing `.failed` path stays.
Validation: task format, task lint, task warnings, task test. No device check.
Do not: change the file name format (people see it); log a coordinate under any privacy level
  other than `.private`.
```

## G2 · Places: merges that lose visits, a stop near a saved place, a vehicle from iCloud

```text
Outcome: every stop that the detection rules keep ends up inside a place, and the merge picks the
  nearest place; a drive whose car arrives or changes on another iPhone gets its places on this one.
User story: parking 110 m from my usual café makes it a visit there or a new place, never nothing.
  A drive recorded on my other iPhone shows its places here once its car has synced.
Existing behaviour (files read):
  - Core/Domain/Places/PlaceDetection.swift, Configuration:
    - :24: `radiusRangeM` = 25…100.
    - :26: `mergeDistanceM` = 120.
    - :28: `mergeMarginM` = 40.
    - :40: `minimumStopS`, an unused alias of `poiStopS`.
  - :223-228 `shouldMerge`: distance ≤ 120 m, or distance ≤ radius + 40 m (up to 140 m).
  - :129-135 `disposition`: grows the radius to `min(100, distance + positionM)`.
    - Failure: a stop 100–140 m out is "merged", but the circle cannot reach it. `PlaceMatch` is a
      contains test, so the stop belongs to no place, and every later run merges it again and
      creates nothing.
  - :200-217 `consolidation`: removes an unnamed detected place that `shouldMerge`s into an
    earlier one, and caps the kept radius at 100. The removed place's ends beyond 100 m from the
    kept centre lose their visits (soft delete, synced to iCloud).
  - :128-130:
    - `live.first(where: shouldMerge)` returns the oldest matching place, not the nearest.
    - `if match.isSaved { return nil }` drops the candidate entirely.
    - docs/specs/places.md:149-152 says a merge goes "into an existing detected place" and
      "never resize a saved place". So a stop near a saved place should be judged against detected
      places only, and otherwise be created.
  - :72-73 `shouldCreate`: the `guard let durationS` after `if candidate.durationS == nil` can never
    fail.
  - :143 `newPlaces`: called only by PlaceDetectionTests (:149, :157), not by the app.
  - Core/Recording/PlaceDetectionRun.swift:53-57: the vehicle class is
    `store.vehicleClass(forJourney:)`, a JOIN trips→vehicles (GRDBJourneyRepository+Derived.swift
    :50-57). It is nil when the vehicle row has not arrived. Anything not `.car` is saved as matched
    (`savePointMatch`, done).
  - Only `setChosenVehicle` (GRDBJourneyRepository+Edits.swift:78-86) forgets `.poiMatch`.
  - GRDBCloudSyncStore.applyTrip (:258-313) updates `vehicle_id` and calls `deriveAgain` (which
    forgets poiMatch, :333) only for a parent, trim or track change. A remote vehicle change, a
    vehicle row that arrives after its trips, and a body-style edit (local or remote) forget nothing.
Owner decisions needed: D1.
Acceptance criteria:
  - `disposition` searches only live detected places for a merge (`!isSaved`), and takes the
    nearest one (by centre distance; ties go to the lower id, as PlaceMatch does).
  - A merge happens only when the widened circle holds the stop:
    `distance + positionM <= radiusRangeM.upperBound`. Otherwise the candidate is judged by
    `shouldCreate` (D1).
  - `consolidation` removes a place only when the kept circle, capped at 100 m, holds the whole
    removed circle (`distance + removed.radiusM <= upperBound`). Otherwise both are kept.
  - A remote `vehicle_id` change in `applyTrip` forgets `.poiMatch` for that trip, in the same
    transaction.
  - A vehicle row inserted or with a changed `body_style`, whether from the local repository or a
    remote apply, forgets `.poiMatch` for every completed trip with that `vehicle_id`, in the same
    transaction. Find each write site: GRDBVehicleRepository (body_style at :374-434) and the
    vehicle apply in GRDBCloudSyncStore. A restore from `.carodo` inserts vehicles before trips, so
    it needs nothing.
  - Removed, with their tests rewritten against `disposition` / `PlaceDetectionRun`:
    `Configuration.minimumStopS`, the dead guard, `newPlaces`, the unused
    `savePointMatch(journey:newPlaces:version:at:)` overload (Core/Repositories/TripStores.swift
    :239), and the `vehicleClass(forJourney:)` wrapper if it only forwards to `vehicleClass(ofTrip:)`.
  - Bump `PlaceDetection`'s rules version (the one `journeysAwaitingPointMatch` compares) so that
    stops already "merged" into nothing are matched again.
  - Tests (CarodoTests/Core/Domain/Places/PlaceDetectionTests.swift):
    - a stop 110 m from a 50 m detected place creates a place (when shouldCreate holds), not a
      merge;
    - a stop 60 m from a 50 m detected place merges and the circle holds it;
    - a stop 70 m outside a saved place, beside no detected place, creates;
    - with two detected places in reach, the nearer one takes the merge;
    - consolidation keeps a place whose circle the kept one cannot hold;
    - the owner's case from the spec (five 25 m places within 93 m of home) still ends as fewer
      places. Check by hand that 25 + spacing ≤ 100 holds for that synthetic layout.
  - Tests (CarodoTests/Core/Persistence/, sync tests with two in-memory databases):
    - a trip applied first, then its vehicle (a car): point match is due again;
    - a remote trip update that only changes `vehicle_id`: point match is due again.
Non-goals: POI category lists (audit C), stay durations, the Map's markers, PlaceMatch's rules.
Spec and docs: docs/specs/places.md:149-158 (merge and consolidation wording, D1). If a
  stored-data question arises, check docs/data-model.md#ownership; no schema change.
Relevant files: PlaceDetection.swift, PlaceDetectionRun.swift, GRDBCloudSyncStore.swift,
  GRDBVehicleRepository.swift, GRDBJourneyRepository+Derived.swift / +Places.swift / +Edits.swift,
  TripStores.swift and the tests above.
Constraints:
  - Every forget runs in the transaction of the write that caused it.
  - Nothing new waits on the network.
  - A tombstoned (`deleted_at`) vehicle forgets nothing.
Validation: task format, task lint, task warnings, task test. Optional, read-only, not committed:
  run `task test` with the DriveData opt-in suite on drive-data/, and report the number of
  detected places before and after.
Do not: resize or delete a saved or named place; delete a place's row outside `consolidation`;
  register a migration (pre-release, no schema change is needed).
STOP and ask if: the rules-version bump would re-ask Apple (S2) for more than the run's budget on
  the first launch. Report the count first.
```

## G3 · Tunnels and tolls: twin tunnels, sparse tracks, stale saves, drives left out

```text
Outcome: two tunnels in a row count as two; an imported or sparse track does not make tunnels out
  of bridges; a passage is saved only for the track it was matched on; no drive is left out of road
  matching for good; a rebuilt layer always matches again.
User story: driving through the Đèo Cả and Cổ Mã tunnels, the journey shows both. An imported GPX
  of the same road shows no tunnel it cannot prove.
Existing behaviour (files read):
  - Core/Geodata/PassageAnalysis.swift:69-75: `Step` has `isTunnelGap: Bool`.
  - :91-104: every step of a gap's road, and the step to the fix after it, are marked
    `isTunnelGap` when the gap's status is `.tunnel`.
  - :222-246: a run is any unbroken series of `isTunnelGap` steps, and one tube is voted per run.
    Failure: two tunnel gaps with a single fix between them form one run, so one passage, with gap
    A's entry time.
  - :189-190 (`wayThrough`) and :286-288 (`underground`) compare `accuracyM <= / > 50`, so an
    unknown accuracy (−1, accepted since RouteRecorder.swift:221 for GPX imports) reads as precise.
  - :103 / :287: `isObserved` is `dt <= 5 s`, and `!isObserved` is the sign of being underground,
    so every step of a 5–10 s track carries it.
  - :147-154 `tollPassages` matches every step, Apple's guessed gap road included (D2).
  - Core/Recording/RoadMatch.swift:27-33: reads `track(forJourney:)`, analyses it off the main
    actor, then calls `savePassages`.
  - GRDBJourneyRepository+Passages.swift:32-52 `savePassages` checks only that the trip row exists.
    A trim, join, split or remote apply that runs `forgetEnrichments(.roadMatch)` between the read
    and the save is overwritten by stale passages recorded as done.
  - The same save also writes for a trashed or tombstoned trip.
  - +Passages.swift:7-30 `tripsAwaitingRoadMatch` requires `gap_route` 'done' and the trip not in
    `gapsDueAgain` (+Derived.swift:35-49). A `gap_route` that fails for good
    (`recordEnrichmentFailure` → 'failed', +Enrichments.swift:8-31) keeps the trip's gaps on their
    old rules version, so the trip stays out of road matching for good (D4).
  - Core/Geodata/RoadLayers.swift:20-23 `version()` is the max of the two build dates. Rebuilding
    the older layer leaves the max unchanged, so nothing is matched again.
Owner decisions needed: D2, D3, D4.
Acceptance criteria:
  - `Step` carries the gap it belongs to (`tunnelGap: Int?`, the gap's `startSequence`) in place
    of the Bool. A run continues only while the next step belongs to the same gap, so two gaps
    give two runs and two votes.
  - Unknown accuracy (`accuracyM < 0`) is never "precise" (wayThrough gives nil) and is not by
    itself a sign of being underground. Write it once as a helper on the walk point:
    `isPrecise` / `isPoor`.
  - D3: `isObserved` uses `max(unobservedStepS, 3 × median step interval of the track)`. The
    median is worked out once per walk, O(n) via a selection or a sort of the intervals; a sort is
    acceptable (one drive).
  - D2: `tollPassages` considers only observed steps between two real fixes.
  - `RoadLayers.version()` is the sum of the two build-date numbers. It increases whenever either
    layer is rebuilt on a later day. Its comment says that a same-day rebuild still needs
    `PassageAnalysis.version` bumped.
  - `PassageAnalysis.version` is bumped, so stored passages are matched again under the new rules.
  - Stale save:
    - `track(forJourney:)`, or a new store read in the same read transaction, also returns a
      `basis`: the trip's `revision`, `updated_at`, `trim_start_at`, `trim_end_at`, the number of
      its child parts (joins), and the max `rules_version` of its `trip_gaps`.
    - `savePassages` takes that basis and, in its write transaction, writes nothing unless the trip
      is still `completed`, not deleted, not trashed, with `parent_id IS NULL`, and has the same
      basis.
    - STOP and report if any path that forgets `.roadMatch` (grep `forgetEnrichments` with
      `.roadMatch`: +Joins.swift:156, :202; +Edits.swift:294, :343; GRDBCloudSyncStore.swift:333)
      changes none of those fields. The basis would then be incomplete.
  - D4: in `tripsAwaitingRoadMatch`, a trip whose `gap_route` row is 'failed' at the current
    version counts as gap-checked, and `gapsDueAgain` does not exclude it.
  - Tests:
    - CarodoTests/Core/Geodata/PassageAnalysisTests.swift:
      - two tunnel gaps with one fix between them give two passages with their own entry times;
      - a 7 s-spaced synthetic track running along a tube for 80 % of its length (accuracy −1)
        gives no tunnel passage;
      - a 1 s track through a tube with a 6 s gap still gives the GPS-held passage, as today;
      - a booth beside Apple's gap road only gives no toll.
    - CarodoTests/Core/Geodata/RoadLayersTests.swift: rebuilding the older layer changes
      `version()`.
    - Persistence tests:
      - a trim between `track` and `savePassages` leaves no passages and no 'done' row;
      - a trashed trip saves nothing;
      - a trip with `gap_route` 'failed' at the current version is returned by
        `tripsAwaitingRoadMatch`.
Non-goals: NearRouteIndex's cell walk (audit B5); GapHealing re-asking Apple (B7); weather's save
  (same shape as the stale save, but its own item, listed in the audit); the geometry merge
  (audit C).
Spec and docs:
  - docs/specs/journey-detail.md#tunnels-and-toll-stations: tolls only on real fixes (D2); the
    sparse-track rule (D3); twin tunnels.
  - docs/tracking.md: add the D3 threshold to its table if PassageAnalysis thresholds are listed
    there.
  - docs/data-model.md:705-706: add `trip_passages` to the foreign-key list (audit D).
Relevant files: PassageAnalysis.swift, RoadMatch.swift, RoadLayers.swift,
  GRDBJourneyRepository+Passages.swift / +Derived.swift / +Places.swift (track read),
  Core/Repositories/TripStores.swift (TripPassageStore), and the tests above.
Constraints:
  - The analysis stays `@concurrent` (`passagesOffMain`), with no new work on the main actor.
  - Thresholds live in `PassageAnalysis.Configuration`, with tests on both sides (AGENTS.md
    recipe).
  - No schema change: `basis` is read from existing columns.
Validation: task format, task lint, task warnings, task test. Device check still required: a drive
  through two close tunnels (Đèo Cả / Cổ Mã, or Phước Tượng / Phú Gia), and a GPX import of a road
  with a bridge beside a tube (PV-47 in technical-debt.md covers the underpass case already).
Do not: count a tunnel from a guess (in doubt, nothing); change `trip_passages` columns; touch
  GapHealing's routing.
```

## After the three groups

Close the matching rows in the audit file (A1–A6, A13, A14, A16, A17, A22, the two log lines). Add to
`technical-debt.md` the device checks still open (G3) and anything these groups leave open.
