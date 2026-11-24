# 2026-11-24 carodo-ios delta audit (since the 2026-11-20 audit)

Read-only audit of what carodo-ios changed after the [2026-11-20 full source audit](2026-11-20-carodo-full-source-audit.md):
59 commits, `64426ef..5e42fac` (about 180 Swift files, +8.3k / −2.3k lines, previews and catalogs excluded).
The owner asked for logic, duplication, memory and clean code. Four read-only auditors each took one slice
(geodata/recording, persistence/sync/GPX, Passport/medals, Journeys/Map/Feed UI). Every finding below was
reopened against the code at `5e42fac`. A finding marked **checked** was confirmed line by line; the rest come
from the auditors, their evidence spot-checked. `JourneyWeatherSection.swift` was read at HEAD only (another
session's uncommitted edits).

Not audited: carodo-app, the widget (unchanged), String Catalog contents beyond unused keys, tests'
own quality. Nothing was built or run.

## A · Logic bugs (ranked)

| # | Finding | Evidence | Impact | Effort | Conf. |
|---|---|---|---|---|---|
| A1 | **GPX export race can share the full file as the "hidden ends" one.** Cancelling `.task(id: hidesEnds)` does not stop `@concurrent make`; both modes write the same file name into one folder that each write wipes. The older export finishing last overwrites the hidden file with exact ends and the trip id. **checked** | `GPXExportSheet.swift:49-55`, `GPXExport.swift:36-56, 86-92` | P5 leak / broken share | S | MED-HIGH |
| A2 | **Place merge absorbs stops the grown circle does not hold.** `shouldMerge` accepts up to 120 m, or radius + 40 m. The new radius is capped at 100 m. A stop 100-140 m out is "merged" but is outside the circle: no place, no visit, every run again. Consolidation also deletes a place whose ends then fall outside the kept one. **checked** | `PlaceDetection.swift:24-28, 129-135, 212, 223-228` | visits lost, deletion syncs | M | HIGH |
| A3 | **A stop near a saved place is dropped.** When the match is saved, it returns nil: no new place and no visit. Also `first(where:)` picks the oldest nearby place, not the nearest. **checked** | `PlaceDetection.swift:129-130` | places never made | S | HIGH |
| A4 | **Point match never redone after a remote vehicle change.** `deriveAgain` in the sync apply forgets `poiMatch` only for a track/parent/trim change. A `vehicle_id` change from another iPhone, a vehicle that syncs after its trip, or a body-style edit leaves "not a car → done". Breaks the "a change from another device does what the local change does" rule. **checked** | `GRDBCloudSyncStore.swift:280-333`, `PlaceDetectionRun.swift:53-57`, `+Edits.swift:85` | no places for synced drives | S | HIGH |
| A5 | **Two tunnels with one fix between them count as one.** Gap A's last step and gap B's first step are both `isTunnelGap`, so they form one run, and only one tube is voted. **checked** | `PassageAnalysis.swift:94-104, 223-246` | tunnel counts too low on twin-tunnel passes | S | HIGH |
| A6 | **Unknown accuracy (−1, GPX import) counts as precise, and a sparse step counts as underground.** A 5-10 s GPX track beside a tube for 80 % becomes a "GPS held" tunnel. **checked** | `PassageAnalysis.swift:189-190, 286-288`, `RouteRecorder.swift:221` | false tunnels on imports | S | MED |
| A7 | **One wild GPX timestamp (GPS week rollover) makes a years-long journey**, and later imports inside that span are refused as "already there". There is no plausibility bound on times or span. | `GPXReader.swift:189-191`, `GPXDocument+Samples.swift:44-56`, `GRDBBackupStore.swift:154-179` | silent import refusal | S-M | HIGH |
| A8 | **Passage cards switch to km for miles users** when place names arrive: `refreshPlaceNames` calls `loadPointCards` without a unit, and the default is `.km`. **checked** | `JourneyDetailViewModel.swift:403, 671` | wrong unit on screen | S | HIGH |
| A9 | **`loadPointCards`: an older run overwrites a newer one.** It has about six awaits and no cancellation or request check before it writes `pointCards`. | `JourneyDetailViewModel.swift:403-452` | stale callouts | S | MED-HIGH |
| A10 | **A short tunnel reads "0 min".** The tunnel branch uses `DisplayFormat.duration` (whole minutes); the toll branch special-cases under 60 s. **checked** | `JourneyPassageLine.swift:31-33, 44-46` | wrong fact | S | HIGH |
| A11 | **Journal milestone line sorts by a threshold in mixed units** (metres against a province count), so Provinces always beats Road Miles. **checked** | `MilestoneWording.swift:31, 38` | wrong milestone shown | S | HIGH |
| A12 | **A retired tier takes the next active tier's metal and scene** (for example a stored `km_25000` draws as the Earth medal). **checked** | `MilestonePresentation.swift:89-95` | wrong medal art | S | HIGH |
| A13 | **Road-match result saved after the track changed.** `savePassages` checks only that the trip exists. A trim, join or remote apply between the read and the save leaves stale passages recorded done. Weather's save has the same shape. | `RoadMatch.swift:27-33`, `+Passages.swift:32-52`, `+Weather.swift:45` | stale passages | M | MED |
| A14 | **A gap re-check that fails for good drops the drive from road matching forever** (`tripsAwaitingRoadMatch` requires `gapRoute` done). | `+Passages.swift:19-21`, `+Derived.swift:35-41` | no passages | M | MED |
| A15 | **Weekly chart uses `Calendar.current`; the rhythm uses the VM's captured calendar.** The rhythm is also not refreshed at midnight or a week roll. The axis uses `.automatic(desiredCount: 7)`, not the week's dates (DST, Sunday-start locales). | `PassportRhythmDistanceChart.swift:14, 20, 60, 117, 120` | wrong bar or today | S | MED |
| A16 | **Toll passage counted on Apple's guessed gap road**, not on a fix. | `PassageAnalysis.swift:92-95, 147-154` | occasional false toll; product call | S | MED |
| A17 | **`RoadLayers.version()` = max of build dates** misses a same-day rebuild of one layer. | `RoadLayers.swift:20-23` | stale passages after a data fix | S | MED |
| A18 | **Route timeline hides a whole stop when a toll time falls inside it.** Replay started before `loadPassages` ends has no chips. | `JourneyDetailSummarySections.swift:335-337`, `JourneyDetailViewModel.swift:350-353` | lost stop line | S | MED |
| A19 | **GPX import reports a database failure as an unreadable file.** | `GPXImport.swift:85-88, 102-107` | misleading message | S | HIGH |
| A20 | **Visits page Edit: a failed `livePlaces()` read does nothing silently, and `locationAllowed: false` is hard-coded.** | `AppDestination.swift:193-195` | dead button / no location | S | HIGH |
| A21 | **Feed pulse header says "a week" whatever `windowHours` the server sends.** | `FeedPulseHeader.swift:12`, `Community.swift:172` | wrong claim if the window changes | S | MED |
| A22 | **Province polygon without a displayable name still sends its cell to Apple**, against the type's "never sent". | `ProvincesCrossedSource.swift:69-71` | small privacy gap | S | MED |

Privacy in logs (P5), both DEBUG-only: **checked** `TripWeather.swift:95` and `WeatherLookup.swift:146` log the
weather cell key (0.1° lat/lon + hour) as `privacy: .public`. Use `.private` or drop the key. Effort S.

Personal GPX export (not hidden) still carries the trip id (`GPXExport.swift:47-49`), and an imported file's
`tripId` becomes the local journey id. Both are deliberate (TD-83) but worth a decision: the "own records"
file goes through the same share sheet.

## B · Memory, main actor, wasted work

| # | Finding | Evidence | Effort |
|---|---|---|---|
| B1 | `loadPassages` re-reads the whole raw track on every reopen from cache and builds a dictionary over every fix **on the main actor** (R6). **checked** | `JourneyDetailViewModel.swift:780-786` | S-M |
| B2 | Province matching runs ~3× per Passport load (`reconcile` → `countedDrives`, `deriving` → `countedDrives`, `highlights` → `namingEndProvinces`), and again in `JournalUpkeep`. | `BadgeLedger.swift:23-37`, `PassportViewModel.swift:172, 255`, `PassportAnalysis.swift:186` | S |
| B3 | `RegularPlacesPage.load` reads a name for every ranked place, not only the 10 shown, ignores cancellation, and restarts on every `placeNamesRevision` bump. | `RegularPlacesPage.swift:63-88`, `PassportView.swift:105` | S |
| B4 | `MedalShine` masks with a second full `CarodoMedal` (3 Canvases plus filters) and stays mounted after the sweep, redrawn on every tilt frame. A `Circle` mask does the same. | `MilestoneMedalSheet.swift:78, 205`, `PassportStampsView.swift:72` | S |
| B5 | `NearRouteIndex` `Cell.covering` allocates every 0.01° cell of a step's bounding box: quadratic in the step's length (~2,000 cells for a 50 km straight gap). | `NearRouteIndex.swift:70, 165-169` | S-M |
| B6 | Feed still calls `identity()` (`isMember`, read by no view), reads the journal for `holdOwnRows`, and runs a sleeping `.task(id: nextOwnRelease)`, all for reactions the UI no longer shows. **checked** (no view reads them) | `FeedViewModel.swift:42, 91, 186-215, 261-282`, `FeedView.swift:91-95` | M |
| B7 | A GapHealing version bump re-asks Apple for gaps already healed. | `GapHealing.swift:415-430`, `+Derived.swift:38-41` | M |

Checked and sound: geodata layers load once off the main actor and stay resident (~1 MB, acceptable); no new
`Task` without cancellation in long-lived services; no SceneKit or `repeatForever` in the medals.

## C · Duplication

- **Geometry:** point-to-segment projection is in `NearRouteIndex.swift:99-107` and `GapHealing.swift:360-372`, beside `LocalProjection.squaredDistance(from:toSegment:)` (`Geo.swift:114`, which lacks only the fraction). The metres-to-degrees margin is in `NearRouteIndex.swift:63-64` and `BoundaryIndex.swift:32-33`. `Geo.distance` on SIMD2 is wrapped twice. The speed-or-nil expression appears twice in `PassageAnalysis.swift:99, 108`.
- **Binary searches:** two more were added to `ReplayTimeline.swift:620-650` (five or more already exist, plus `RoutePoint+Time.swift:6`), each with its own midpoint rounding.
- **Milestones after `a07833a`:** per-kind logic is still in `PassportStampsView.swift:216-223` (`Int(...)` against `.rounded(.down)`). There are two "whose" formats (`MilestoneWording.swift:7-11` and `MilestonePresentation.swift:50-52`). An unknown badge id silently becomes Road Miles (`MilestonePresentation.swift:12-17`). Progress against target is computed twice (`PassportMilestones.swift:122-133`, `MilestoneMedalSheet.swift:142-176`), and the reached-date formatting three times.
- **Rows:** `PassportMedalStrip` (`PassportMilestones.swift:68-81`) repeats `CarodoTileRow`. The chart's km/mi conversion (`PassportRhythmDistanceChart.swift:24-28`) repeats `DisplayFormat`.
- **Visits:** visit figures are in `PlaceCard.swift:230-244` and `PlaceVisitsView.swift:269-280`, in a different order and with different empty states.
- **Weather:** the spoken line is built twice in `JourneyWeatherSection.swift:108-121, 186-199` (HEAD). `rainPath` repeats `sky`'s switch, and `cloudySky`/`unknownSky` are near-copies (`WeatherLookup.swift:85-131`).
- **App wiring:** the "restored/imported → refresh → enrichment" closure is in `AppDestination.swift:221, 240`. **checked**
- **POI categories:** kept in three lists that drift apart (`memorableCategories`, `categoryHandicapM`, `excludedCategories`).

## D · Dead code, stale comments, rules

- **`FeedRow.swift:44, 186, 256`** branch on `isAccessibilitySize`. This is against the UI rule, and the branches never run under `carodoTextSizeCap`. **checked** `FeedChip` (`:268-280`) and `FeedLayout.dividerOpacity` (`:297`) are unused, and the doc comment at `:145` sits on the wrong function.
- **Unused:**
  - `PlaceDetection.newPlaces` (`:143`): tests only.
  - The dead `guard` in `shouldCreate` (`:72-73`). **checked**
  - `Configuration.minimumStopS` (`:40`), an alias. **checked**
  - The `savePointMatch(journey:newPlaces:version:at:)` overload (`TripStores.swift:239`).
  - The `vehicleClass(forJourney:)` wrapper.
  - `DrivingRhythm.Day.isFuture`: tests only. **checked**
  - `MapAtlasViewModel.rename(placeID:to:)`: tests only.
  - `DisplayFormat.window(hours:)`: no UI caller.
  - The second sort in `StopPlaceResolver.swift:90`.
- **Unused catalog keys:** `Feed.xcstrings` `headline.drives*`, `reaction.*`, `reactions.*`; `Map.xcstrings` `placeCard.rename*`.
- **Stale comments:**
  - `PassportStampsPage.swift:3-5` ("Road Miles and Faithful Car only", "slice 3"). **checked**
  - The orphaned doc comment above `loadRegularPlaces` (`PassportViewModel.swift:391-392`). **checked**
  - `PlaceDetectionRun.swift:27-29`: it describes a partial save that never happens, and the reasons for the queue-first read and the budget were dropped.
- **Hard-coded text:**
  - `Text("·")` in `PassportRhythmDistanceSummary.swift:22, 36` and `FeedPulseHeader.swift:23`.
  - The chart's `.value("Day")` and `.value("Distance")`, which Audio Graphs speak.
  - An accessibility label not in the catalog (`PassportRhythmDistanceSummary.swift:44`).
  - `" · "` and `", "` joined in code in six places.
- **Small code issues:**
  - `GapHealing.swift:328-329` compares whole arrays to learn the direction.
  - `try? await Task.sleep` in `MilestoneMedalSheet.open()` and `MilestonesHero.enter()` swallows cancellation.
- **Docs:** `docs/data-model.md:705-706`'s foreign-key list misses `trip_passages`.
- **Size:** `JourneyDetailView.swift` (1,041 lines) and `MapAtlasView.swift` (943) keep growing.

## Suggested groups (one commit each)

Groups 1–3 are briefed in [plans/audit-2026-11-24-groups-1-3.md](../plans/audit-2026-11-24-groups-1-3.md).
Groups 4–6 are briefed in [plans/audit-2026-11-24-groups-4-6.md](../plans/audit-2026-11-24-groups-4-6.md).
Group 7 is briefed in [plans/audit-2026-11-24-group-7.md](../plans/audit-2026-11-24-group-7.md).

1. **Privacy first:** A1 (GPX export race), the two `.public` log keys, A22.
2. **Places:** A2, A3, A4, and the dead code in `PlaceDetection`.
3. **Tunnels & tolls:** A5, A6, A13, A14, A17 (A16 after the owner's call), plus a twin-tunnel test and a sparse-GPX test.
4. **Journey Detail:** A8, A9, A10, A18, B1.
5. **GPX import:** A7, A19.
6. **Passport:** A11, A12, A15, B2, B3, B4, and the milestone duplication.
7. **Clean-up pass:** B6 (reactions leftovers), section D, the geometry and binary-search merge (C).
