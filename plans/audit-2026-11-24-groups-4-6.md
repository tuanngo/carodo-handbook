# Audit 2026-11-24, groups 4–6: Journey Detail, GPX import, Passport

Status: D6–D9 **decided** as recommended (owner, 2026-11-24). **G4 done** (carodo-ios `a412286`).
It differs from the brief in two places:
- *Replay's marks* come from an async closure that awaits a one-shot gate
  (`JourneyDetailViewModel.knownPassages`), not a stored `Task`. The gate opens on every exit of
  `loadPassages`.
- *No screenshots:* the owner's journal has only two tunnels, both about 2 km, so no drive reaches
  the seconds state. The string is tested against the catalog, and the layout is unchanged.

The view-model test of an older card load uses a fake whose first detected-places read waits.
**G5 done** (carodo-ios `b896cf5`). It differs from the brief in two places:
- `pieces(of:)` renumbers each piece's sequences and segments densely from 0.
- *No screenshots:* the result line only gains two parts, and reaching it on the simulator needs
  the Files picker. The parts are tested against the catalog strings.

**G6 done** (carodo-ios `85e5dd7`). It differs from the brief in four places:
- *B2 not built:* measured first, as the brief said: about 42 µs a match, so about 5 ms at three
  passes for the owner's journal, under the 20 ms bound. Recorded as TD-98.
- *An unknown badge* is left out where unlocks are listed (`JournalMilestones.ordered`, also used by
  Journey Detail), and `MilestoneKind(badgeID:)` stays non-failable. Progress is built from the
  catalogue only.
- *The reached day* keeps the device's zone: one helper, `MilestonePresentation.reachedDay`. The
  drive's zone is not reachable from every caller.
- *The chart's labels* stand mid-day (`DrivingRhythm.dayMiddles`), not on the week's dates. A
  `centered` label needs a next mark, which the week's last day lacks: the first screenshot showed
  Sunday's label crowded against Saturday's.

Device checks: PV-49. Group 7 is briefed in [audit-2026-11-24-group-7.md](audit-2026-11-24-group-7.md).
Source: the
[2026-11-24 carodo-ios delta audit](../audits/2026-11-24-ios-delta-audit.md), items A7–A12, A15,
A18, A19, B1–B4 and the milestone part of C. Every item was re-read against carodo-ios `6ec7844`;
line numbers below are from that commit. Groups 1–3:
[audit-2026-11-24-groups-1-3.md](audit-2026-11-24-groups-1-3.md).

## How to start

1. Read `carodo-ios/AGENTS.md` whole. Three of the five audit mistakes apply here:
   - "an answer after an `await` belongs to its request" (G4-2);
   - "unknown is not zero" (G5-2);
   - "foreign bytes get bounds" (G5-1).
2. Take the groups in order, **one commit each**: **G4** (Journey Detail), **G5** (GPX import),
   **G6** (Passport). Several small fixes from one review are one outcome.
3. For each group:
   - re-read the code first, then the brief below;
   - wait for the owner's answers to that group's decisions;
   - write the failing test first, then the fix;
   - report as `AGENT_WORKFLOW.md` says.
4. **Every threshold goes in its type's `Configuration`** (owner, 2026-11-24) and is named in the
   matching spec.
5. Other sessions edit the same tree. Stage only your own paths; a shared file is staged as HEAD
   plus your hunks (`git update-index --cacheinfo`).
6. **Screenshots:** G4 changes text on screen and G6 changes the chart and the medal's light.
   Take them on a simulator of your own (Light, Dark, xxxLarge, Vietnamese;
   `carodo-ios/docs/operations/setup.md#screenshots-as-evidence`) and show them to the owner before
   the commit.

## Owner decisions

| # | Question | Recommendation |
|---|---|---|
| D6 | G5-1: one GPX point with a wild time (GPS week rollover: 1999, 2019) makes a journey years long, and every later import inside that span is refused as "already there". What to do with a track whose points jump far apart in time? | Split the track into journeys at any gap longer than **6 h** (`GPXImport.Configuration.splitGapS`). A piece with fewer than two points counts as "without times". Also drop points dated before **2000-01-01** or more than **1 day** after now (`earliestTime`, `futureMarginS`). |
| D7 | G5-2: a file that failed to *save* (disk full) is reported as "couldn't be read", and a file with only waypoints or routes says nothing. Add two result lines? | **Yes:** "1 file couldn't be saved" / "1 tệp chưa lưu được", and "1 file has no track (only points or a route)" / "1 tệp không có hành trình (chỉ có điểm hoặc tuyến)". The Vietnamese is to be written as native copy (`copy-and-localization.md`). |
| D8 | G6-2: a reached tier that was retired (a stored `km_25000`) draws with the *next* tier's metal and scene (the Earth medal, labelled "25K"). | Give it the art of the active tier **just below** it, never one above: a medal never looks like more than was reached. |
| D9 | G6-3: the weekly chart and "today" stay on yesterday after midnight, or after a time-zone change, until the next drive. | **Reload the rhythm** on the calendar day changing and on a time-zone change, while the Passport is on screen. |

## Considered and rejected

- **A18, first half (a stop with a toll time inside it disappears from the timeline).** A stop is an
  interval when the car stood still, and a passage's time is when it was nearest the booth. A toll
  time inside a stop therefore means the car stood at the booth, which is the station's line by
  the spec ("a stop at a station is the station's line"). The toll's own `stoppedS` is measured over
  ±300 m, so the station's line already says how long it stood. Not a bug. Revisit only if a device
  drive shows a rest stop swallowed.
- **B3 as audited ("read names for the 10 shown only").** The All page (`RegularPlacesView`) shows
  and searches every place, so every name is needed. G6-5 keeps the reads, batched and cancellable.

---

## G4 · Journey Detail: the unit on refresh, stale cards, a tunnel's seconds, the track read on the main actor, Replay without its marks

```text
Outcome: the passage cards always use the person's unit; an older card load never overwrites a
  newer one; a short tunnel says its seconds; opening a drive again reads no track on the main actor;
  Replay always has the tunnel and toll marks.
User story: a miles driver opens a drive with a tunnel; Apple's names arrive; the cards still say
  miles. A 25 s tunnel reads "0.5 km · 25 s". Tapping Play at once shows the tunnel chip.
Existing behaviour (files read):
  - Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift:403
    `loadPointCards(_ points:, unit: DistanceUnit = .km)`:
    - it is called with `appState.distanceUnit` from JourneyDetailView.swift:531;
    - `refreshPlaceNames` (:671) calls it again with no unit, so the cards switch to km (A8).
  - Same function, :403-452: about six awaits (detected places, cache names, places, visit
    summaries), then `pointPlaces = located; pointCards = cards` with no request check. The
    `.task(id:)` at JourneyDetailView.swift:530 restarts it, and `refreshPlaceNames` starts another
    one outside any task. Whichever finishes last wins (A9).
  - JourneyPassageLine.swift:41-47:
    - the tunnel branch formats `durationS` with `DisplayFormat.duration`, whole minutes, so a
      25 s pass reads "0 min";
    - the toll branch (:28-31) already special-cases under 60 s with `.Journeys.detailPassageSeconds`
      (A10).
  - JourneyDetailViewModel.swift:768-787 `loadPassages(track:)`: `track` is nil whenever the analysis
    came from `detailCache`. The full raw track is then read again (`detailTrack`), and a dictionary
    over every fix is built on the main actor (:783). This breaks R6, docs/architecture.md#concurrency
    (B1).
  - JourneyDetailViewModel.swift:350-353 `replayModel(unit:)` takes `passages` as they are when Play
    is tapped. `loadPassages` runs late in `load()` (:751), so an early Play gives a replay with no
    chips (A18, second half).
  - Core/Journal/JourneyDetailCache.swift:9-16 `Entry` keeps the analysis, `trimmedAway` and
    `provinces`, but not the tunnel gaps' times.
Owner decisions needed: none.
Acceptance criteria:
  - `loadPointCards` takes `unit` with no default. The view model keeps the unit with
    `pointCardPoints` (`pointCardRequest: (points, unit)`), and `refreshPlaceNames` reuses it. No
    other `unit: DistanceUnit = .km` default stays on a view-model API: search
    `DistanceUnit = .km` under Features/, and fix `JourneyRouteTimeline.unit = .km` in
    JourneyDetailSummarySections.swift:181-182 the same way.
  - `loadPointCards` keeps a request counter (the pattern of `PassportViewModel.loadMilestones`,
    `milestonesRequest`). After its last `await` it writes `pointPlaces` and `pointCards` only if it
    is still the latest request and `!Task.isCancelled`.
  - One sub-minute duration helper for both passage kinds, e.g.
    `JourneyPassageLine.duration(_ seconds:)`: under 60 s `.Journeys.detailPassageSeconds`, else
    `DisplayFormat.duration`. The tunnel branch uses it.
  - The tunnel gaps' times are computed once, off the main actor, by a `@concurrent` static function
    beside `JourneyPassageLine.make` (from `samples` + `gaps`). They are kept in
    `JourneyDetailCache.Entry` (`tunnelGaps: [(start: Date, end: Date)]`), so opening a drive again
    reads no track for them. `loadPassages` takes the times, never a track.
  - Replay gets its marks after they are loaded:
    - the view model keeps the `Task` that loads passages;
    - `replayModel` passes `ReplayViewModel` an async closure that awaits that task and returns the
      marks;
    - `ReplayViewModel` awaits it where it builds its timeline, which is already async;
    - no polling.
  - Tests:
    - CarodoTests/Features/Journeys/JourneyPassageLineTests.swift: a 25 s tunnel gap reads "… · 25 s"
      (compare against the catalog string); a 150 s one reads in minutes.
    - CarodoTests/Features/Journeys/JourneyDetailViewModelTests.swift:
      - `refreshPlaceNames` after a miles load keeps miles in a passage card;
      - two `loadPointCards` calls where the first finishes last leave the second's cards (a
        controllable fake place repository);
      - a second open from the cache calls `detailTrack` zero times (a counting fake store).
    - CarodoTests/Features/Journeys/ReplayViewModelTests.swift: a replay model made before passages
      load still gets the marks.
Non-goals:
  - the stop-under-a-toll rule (rejected above);
  - the timeline's layout;
  - the `" · "` separators joined in code (group 7);
  - splitting JourneyDetailView.swift.
Spec and docs: docs/specs/journey-detail.md#tunnels-and-toll-stations ("6.3 km · 6 min": add that
  under a minute it says seconds); docs/architecture.md#concurrency R6 list, if the new
  `@concurrent` function walks the fixes.
Relevant files: JourneyDetailViewModel.swift, JourneyPassageLine.swift, JourneyDetailView.swift,
  JourneyDetailSummarySections.swift, Core/Journal/JourneyDetailCache.swift,
  Features/Journeys/ViewModels/Replay/ReplayViewModel.swift, and the tests above.
Constraints: no schema change; no `Task.detached`; the main actor does no per-fix work; a failed
  passage read still shows no passages (secondary data), never a zero.
Validation: task format, task lint, task warnings, task test. Screenshots of a drive with a short
  tunnel in km and in miles (Light, Dark, xxxLarge, Vietnamese).
Do not: add a stored column for a tunnel's exit; change `JourneyPointCard`'s look.
```

## G5 · GPX import: a wild timestamp, and failures told apart

```text
Outcome: a GPX file with a wrong time on one point imports its real drive, and never blocks later
  imports; the result line says what really went wrong.
User story: I import an old logger's file whose first point says 1999: my drive comes in, and next
  week's file imports too. A file that could not be saved says so, not "couldn't be read".
Existing behaviour (files read):
  - Core/GPX/GPXReader.swift:189-191 reads `<time>` with no plausibility bound.
  - Core/GPX/GPXDocument+Samples.swift:44-56 `Track.samples` sorts the points by time and drops
    only duplicates or out-of-order ones. A point from 1999 becomes the first sample.
  - Core/GPX/GPXImport.swift:37-67 `trips(in:)` makes one journey per `<trk>`, from its first to its
    last sample. A wild point gives a span of years.
  - Core/Persistence/GRDBBackupStore.swift:147-179 `importTrips` refuses a trip as already there
    when it overlaps an existing journey by half the shorter of the two
    (`GPXImport.isAlreadyThere`, :69-76). Any later drive inside a years-long span overlaps it by
    100 % of itself.
  - GPXImport.swift:80-107: `read` returns nil both for a file whose size cannot be read (an iCloud
    file not downloaded) and for a file that is not GPX. `run` counts a failed `importTrips` write
    (`catch`) as `unreadableFiles` too.
  - A document with zero tracks gives an all-zero summary. GPXImportModel.line (:63-70) then says
    "No drives in these files." with no reason.
Owner decisions needed: D6, D7.
Acceptance criteria:
  - `GPXImport.Configuration` (new, `Equatable, Sendable`) holds `splitGapS = 6 h`,
    `earliestTime = 2000-01-01T00:00:00Z` and `futureMarginS = 1 day`. Also move `duplicateShare`
    and `maxNameLength` there, so the import's numbers are in one place.
  - The import drops points before `earliestTime` or after `now + futureMarginS`, then splits the
    track into journeys at every gap longer than `splitGapS`. Each piece with ≥ 2 points and a
    positive span is a journey; a smaller piece adds to `unusable`. Carodo's own `tripId` stays on
    the journey only when the track is not split (one piece).
  - `Summary` gains `notSaved` (a store write that threw) and `noTracks` (a readable file with zero
    `<trk>`). `unreadableFiles` keeps only the files that are not GPX or are too large. A file whose
    size cannot be read is `unreadableFiles` too; do not add a case for iCloud placeholders.
  - GPXImportModel.line shows the two new counts with new String Catalog entries in
    Backup.xcstrings: `gpx.notSaved` and `gpx.noTracks`, plural-aware, English and Vietnamese, with
    translator comments (D7).
  - Tests:
    - CarodoTests/Core/GPX/GPXImportTests.swift:
      - a track whose first point is 1999 imports one journey of the real span;
      - a track with an 8 h gap gives two journeys;
      - a split Carodo file gets new ids;
      - a file with only `<wpt>` counts `noTracks`;
      - a store that throws counts `notSaved`.
    - The damaged-input rule: at least one test with a time far in the future and one with a time
      at the Unix epoch.
    - LocalizationTests pass (new keys with comments and both languages).
Non-goals: reading `<rte>` as a journey; a new import UI; changing the duplicate rule itself.
Spec and docs: docs/specs/gpx.md (Import: the split and the time window with their parameter
  names; The result: the two new lines in both languages).
Relevant files: GPXImport.swift, GPXDocument+Samples.swift (only if the split lives there; the
  recommendation is `GPXImport.trips`), GPXImportModel.swift, Backup.xcstrings and the tests above.
Constraints:
  - Foreign bytes get bounds: no allocation sized from a file's value; the time window is checked
    before a point is used.
  - Units: seconds and `Date`.
  - No schema change.
Validation: task format, task lint, task warnings, task test. Screenshot of the result line with
  each new count (Light, Dark, Vietnamese, xxxLarge).
Do not: guess a corrected time for a wild point (week rollover can be fixed only with more than
  the file says); drop a whole track for one bad point.
```

## G6 · Passport: milestone order, a retired tier's art, the weekly chart's calendar, one province pass, names and the medal's light

```text
Outcome:
  - the journal's milestone line names the milestone the drive mattered most for, by kind, not by a
    number in mixed units;
  - a retired tier never looks like a higher one;
  - the weekly chart always agrees with its own days and moves on at midnight;
  - a Passport load matches each drive's end against the boundaries once;
  - the regular places' names are read in one batch;
  - the medal's light costs one medal, not two.
User story: a drive that crossed 1,000 km and ended in a fifth province shows Road Miles first.
  At 00:01 the chart's "today" is the new day.
Existing behaviour (files read):
  - Features/Journeys/ViewModels/MilestoneWording.swift:31 sorts a trip's unlocks by `threshold`
    (metres against a province count), and `line(for:)` (:38) takes `.first`. A Provinces unlock
    (5) always beats Road Miles (1,000,000) (A11).
  - Features/Passport/Views/MilestonePresentation.swift:89-95: an id not in the catalogue takes
    `tiers.filter { $0.threshold < threshold }.count`, the index of the next higher active tier. A
    stored `km_25000` draws as the Earth medal (A12).
  - Features/Passport/Views/PassportRhythmDistanceChart.swift:
    - :14 and :20 use `Calendar.current` for selection and :117 for the domain end, while the
      rhythm is built with `PassportViewModel.calendar` (captured once, `.current`, not
      autoupdating; PassportViewModel.swift:101-110);
    - :60 `AxisMarks(values: .automatic(desiredCount: 7))` and :120 `isToday` compare exact dates,
      so a DST week or another week start misses a label.
    - The rhythm is reloaded only with the journal (`PassportViewModel.load`, :195-210) (A15).
  - The boundary matching runs three times per load:
    - Core/Achievements/BadgeLedger.swift:23-31 `countedDrives` matches each drive's end, and runs
      in `reconcile` (called from PassportViewModel.swift:244 `readLedger`);
    - it runs again in `deriving` (PassportViewModel.swift:255-257);
    - `PassportAnalysis.highlights` → `namingEndProvinces` (PassportAnalysis.swift:186, :193-195)
      runs `endRegion` a third time (B2).
  - Features/Passport/ViewModels/RegularPlacesPage.swift:56-88 awaits `placeName(key:)` once per
    ranked place, never checks cancellation, and runs again on every `placeNamesRevision`
    (PassportView.swift:105) (B3, as amended above).
  - Features/Passport/Views/MilestoneMedalSheet.swift:205: `MedalShine` masks with a second full
    `CarodoMedal` (two Canvases plus filters), stays mounted after the sweep, and is redrawn on every
    tilt frame. It is also used at PassportStampsView.swift:72 (B4).
  - Milestone duplication left after a07833a:
    - PassportStampsView.swift:216-223 `MilestoneSection.subtitle` switches on kind with
      `Int(progress.value)`, while `MilestoneKind.amount` rounds down;
    - two "whose" formats: MilestoneWording.swift:7-11 and MilestonePresentation.swift:50-52;
    - MilestonePresentation.swift:12-17 turns an unknown badge id into Road Miles;
    - progress against target is in both PassportMilestones.swift:122-133 and
      MilestoneMedalSheet.swift:142-176;
    - the reached date is formatted three times (MilestoneMedalSheet.swift:114,
      PassportMilestones.swift:58, PassportStampsView.swift:264).
Owner decisions needed: D8, D9.
Acceptance criteria:
  - A11: a trip's unlocks are ordered by `MilestoneKind`'s case order (`CaseIterable`: Road Miles,
    Provinces, Faithful Car), then by threshold within a kind.
  - A12 (D8): a retired tier takes the art of the highest active tier below its threshold
    (`max(0, lowerCount - 1)`); its label stays its own threshold.
  - A15:
    - the chart uses the rhythm's own days: selection snaps to the bar whose `[date, next date)`
      holds the touch, and axis values are `rhythm.week.map(\.date)`;
    - `DrivingRhythm` carries its week's end, so the chart needs no `Calendar`;
    - `PassportViewModel` defaults to `Calendar.autoupdatingCurrent`;
    - the Passport reloads the rhythm on `.NSCalendarDayChanged` and `.NSSystemTimeZoneDidChange`
      (`NotificationCenter.notifications(named:)` in a `.task`, never Combine) (D9);
    - `DrivingRhythm.Day.isFuture` is used by nothing but a test: remove it and its test line.
  - B2, measure first:
    - add an opt-in timing (CarodoTests/Performance, the pattern already there) for a Passport
      load on the DriveData journal, before and after;
    - each drive's end region is matched once per load, in one `@concurrent` pass, and
      `countedDrives`, `deriving` and `highlights` take that result;
    - `BadgeLedger.reconcile` takes the precomputed counted drives;
    - JournalUpkeep keeps its own call.
    - STOP and report if the "before" time is under 20 ms on the iPhone 18 Pro simulator: then it is
      not worth the change.
  - B3: one batched name read for all the ranked places' cells: `JournalStore.placeNames(keys:)`
    already exists (Core/Repositories/TripStores.swift:507). Add `Task.checkCancellation()` between
    the stays' reads.
  - B4: the shine's mask is the medal's disc
    (`Circle().frame(width: size * MedalScene.radius * 2 / 120 * 1.14, …)`, from
    `CarodoMedal`'s own scale). It is removed when `sweep == 1` (`if progress < 1`). Screenshots
    show the light crossing the ring as before.
  - Milestones (C), extracted into `MilestoneKind`: `subtitle(progress:)` (rounding as `amount`),
    one "whose" title, `progressFigures(remaining:threshold:unit:)`, and one reached-date formatter
    that takes the drive's time zone when the drive is known. An unknown badge id is not shown (it
    returns nil and the caller skips it); never another kind's look.
  - Tests:
    - CarodoTests/Features/Journeys/ (MilestoneWording): Road Miles 1,000 km and Provinces 5 on one
      trip gives the Road Miles line.
    - CarodoTests/Features/Passport/: a stored `km_25000` draws as the tier below; the rhythm chart's
      selection helper (pure, extracted) on a DST week (Europe/Paris, the last week of March) picks
      the touched day; a load matches each end region once (a counting `BoundaryIndex` wrapper or
      the counted drives passed in).
    - The existing PassportRhythmTests line on `isFuture` goes with the field.
Non-goals: the medals' drawing (CarodoMedal, MedalScene), the catalogue's tiers, the Faithful Car
  order, ADR 0013.
Spec and docs: docs/specs/passport.md (the retired tier's look, D8; the rhythm moving on at
  midnight, D9); docs/architecture.md#concurrency R6, if the end-region pass is a new `@concurrent`
  entry.
Relevant files: MilestoneWording.swift, MilestonePresentation.swift, PassportMilestones.swift,
  MilestoneMedalSheet.swift, PassportStampsView.swift, PassportRhythmDistanceChart.swift,
  PassportView.swift, PassportViewModel.swift, RegularPlacesPage.swift, PassportAnalysis.swift,
  BadgeLedger.swift, and the tests above.
Constraints: R6 (whole-journal work only through `@concurrent` entries); nothing animates forever;
  no `Task.detached`; secondary data falls back without reading as a fact.
Validation:
  - task format, task lint, task warnings, task test, and the opt-in timing (before and after, same
    simulator).
  - Screenshots: the Passport and the Milestones page, the sheet's light mid-sweep (Light, Dark,
    xxxLarge, Vietnamese).
  - Device check: the Passport at 00:00 rolls to the new day without a drive.
Do not: change a medal's look beyond the light's mask; lower or remove a stored unlock; let the
  chart read `Calendar.current`.
```

## After the three groups

Close the matching rows in the audit file. Add the device checks still open to `technical-debt.md`:
G4's Replay marks on a long drive, G6's midnight roll. Group 7 (clean-up: the reactions leftovers,
section D, the geometry and binary-search merges) is briefed next.
