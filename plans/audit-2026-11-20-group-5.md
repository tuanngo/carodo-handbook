# Audit 2026-11-20 — group 5: Passport loads, four small bugs, the finish off the main actor

Status: **planned** 2026-11-20, waiting for the owner's answers to G5-2b and G5-3a before code.
Source: the [2026-11-20 full source audit](../audits/2026-11-20-carodo-full-source-audit.md),
UIB-3, UIB-4, UIB-5, UIA-3, UIB-8, UIB-10, XC-13 and TRK-3. All were re-checked against carodo-ios
`1536f19` on 2026-11-20 and still hold (line numbers below are from that commit). Groups 1–4:
[group 3](audit-2026-11-20-group-3.md), [group 4](audit-2026-11-20-group-4.md).

## How to start

1. Read `carodo-ios/AGENTS.md` whole; the five audit mistakes under Self-review apply here
   ("unknown is not zero", "an answer after an await belongs to its request").
2. Take the items in this order, **one commit each**: **G5-1** (Passport), **G5-2** (four small
   bugs, one commit: several small fixes from one review are one outcome), **G5-3** (the finish and
   recovery off the main actor). G5-1 and G5-2 need no device; G5-3 does.
3. For each: re-read the code (another session may have moved it), then the brief below; wait for
   the owner's answer to its decisions; then code, test, and report as `AGENT_WORKFLOW.md` says.
4. Other sessions edit the same tree: stage only your paths (`git add <path>`), never `git add -A`;
   `Carodo.xcodeproj/project.pbxproj` is staged as HEAD plus your own lines.
5. On screen changes (G5-2's UIB-8): before/after screenshots on a simulator of your own (Light,
   Dark, xxxLarge, Vietnamese; `carodo-ios/docs/operations/setup.md#screenshots-as-evidence`), shown
   to the owner before the commit.

## G5-1 · UIB-3 + UIB-4 + UIB-5 — Passport loads: no false failure, no whole-history redraw

```text
Outcome: the Passport never shows "couldn't load" for a load that was only replaced by a newer one,
  never ends on older facts than the newest load, changing the scope (All time / This year / This
  month) no longer re-reads every route to redraw the header artwork, and one load derives the
  highlights and milestones once, off the main actor.
User story: saving a drive while the Passport is open, or switching scope quickly, the screen stays
  as it was and then updates; switching to This month on a long journal is quick and cool.
Existing behaviour (files read):
  - Features/Passport/ViewModels/PassportViewModel.swift: `load()` (:~234-251) and
    `loadExploration()` (:~270-308) run from `.task(id:)` (Features/Passport/Views/PassportView.swift
    :84-93), which cancels the previous run on a new id. Their `catch` sets `state = .failed` (:250)
    and `exploration = .failed`, `signature = nil` (:306-307) on any error, CancellationError
    included, with no request check; `loadRhythm` has none either. `loadMilestones` already has the
    pattern to copy: `milestonesRequest` (:134, :171-188).
  - UIB-4: for any scope but All time, `loadExploration` calls `drivenRoutes(in: nil)` (:285) and
    rebuilds `geometry` and `signature` (:286) for the header artwork, which does not depend on the
    scope; it also re-reads the private places each time.
  - UIB-5: `didSet { derive() }` on `facts` and `vehicles` (:59, :64) and `didSet
    { deriveMilestones() }` on `unlocks` (:129): one `load()` runs `PassportAnalysis.highlights` and
    `vehicleTotals` twice and `AchievementEngine.progress` three times, on the main actor, over
    every drive.
Owner decisions needed: none.
Acceptance criteria:
  - load, loadExploration and loadRhythm each keep a request counter (as loadMilestones); after
    every `await` the answer is applied only if it is still the latest; a CancellationError (or
    `Task.isCancelled`) returns without touching `state`, `exploration` or `signature`.
  - The all-time signature is kept with the key it was made from (the facts' revision and a
    fingerprint of the private circles) and recomputed only when that key changes; a scope change
    with the same key reads no all-time routes.
  - One load derives highlights, vehicle totals and milestone progress once, after its reads, in one
    `@concurrent` function returning a value bundle (docs/architecture.md#concurrency, R6); the
    `didSet` observers go.
  - Tests (CarodoTests/Features/Passport/PassportViewModelTests.swift, with the sample stores or a
    counting fake repository): a cancelled load leaves the previous state; an older load finishing
    after a newer one is ignored; a scope change does not call `drivenRoutes(in: nil)` again; one
    load calls the analysis once.
Non-goals: Garage's own whole-journal analyses (UIB-5's second half: GarageViewModel.swift:89-108),
  unless they fall out of the same helper for free; any visual change.
Spec and docs: docs/specs/passport.md (no change expected); add the new `@concurrent` entry to R6's
  list in docs/architecture.md#concurrency if it walks the whole journal.
Relevant files: the two Passport files above, Core/Domain/Passport/PassportAnalysis.swift,
  Core/Domain/Passport/Achievements.swift (read only), the tests.
Constraints: no schema or API change; no `Task.detached`, no `@unchecked Sendable`; nothing that
  reads as a fact from a failed or pending read (keep the last answer, never zeros).
Validation: task format, task lint, task warnings, task test. No device check.
Do not: show `.failed` for a cancellation; cache the signature without its key; move UI state off
  the main actor.
```

## G5-2 · UIA-3, UIB-8, UIB-10, XC-13 — four small bugs

```text
Outcome: "Log for your car" offers only vehicles that can be logged; a new place never opens at
  0°, 0°; two backup restores never run at once; two answers that arrive after the person moved on
  never open a page or a sheet.
User stories:
  - With a car and a bicycle, Log for your car never offers (or opens on) the bicycle.
  - Someone who denied location and has not driven yet taps Add Home: the map opens on their
    country, and Save waits until the pin was placed.
  - A restore is running and a `.carodo` arrives by AirDrop: the second waits or is refused, never
    runs alongside.
  - Tapping two points of a drive quickly opens the page of the last one tapped; leaving Journey
    Detail while the share card is being made never opens the share sheet elsewhere.
Existing behaviour (files read):
  - UIA-3: App/CarLogSheets.swift:59 reads logs for `drive.loggableVehicles` but :72 builds
    `LogForCar(vehicles: drive.vehicles, …)` (every active vehicle, bicycles included); with no
    remembered vehicle VehicleActionsSheet preselects `vehicles.first`.
  - UIB-8: Features/Places/ViewModels/PlacesViewModel.swift:103-109: `startCentre` is nil with no
    drive and no place, and the editor is built at `latitude: … ?? 0, longitude: … ?? 0`; with
    location not allowed nothing moves the map.
  - UIB-10: Features/Backup/ViewModels/BackupViewModel.swift:175 `open(_:)` has no `isBusy` guard
    (the other actions have one, :89, :115); an incoming file (App/MainTabView.swift:~263) opens a
    second BackupView with a new model.
  - XC-13: Features/Journeys/Views/Detail/JourneyDetailView.swift:482
    `Task { if let page = await model.visitsPage(forPoint: id) { visitsPage = page } }` and :~730-735
    (share: `sheet = .shareCard(…)` after two awaits), neither kept nor checked.
Owner decisions needed:
  - G5-2b (UIB-8): where a new place opens with no drive, no place and no location. Proposed: the
    centre of the device's region (`Locale.current.region`), at a zoom showing the whole country,
    else Vietnam's centre; Save is disabled until the map has been moved once. Recommended: as
    proposed.
Acceptance criteria:
  - UIA-3: LogForCar gets the loggable vehicles; a test (or the existing CarLogSheets test) with a
    car and a bicycle.
  - UIB-8: no code path builds the editor at 0, 0; Save disabled until moved in that case; a
    PlacesViewModel test for the fallback. Screenshots of Add Home with no drives and location
    denied (before/after).
  - UIB-10: `open` refuses while busy (the person sees why, an existing busy message if there is
    one), and restores go through the container's data-work gate that erase already uses, so two
    BackupView models cannot restore at once; a test with two models on one gate.
  - XC-13: both tasks kept in `@State`, cancelled on a new request and on disappear, the answer
    applied only if still current (docs/architecture.md#concurrency; the "answer after an await"
    rule).
Non-goals: the other 121 `Task {` in Views (button actions that only set an error flag are fine);
  a redesign of the Places editor.
Spec and docs: docs/specs/places.md (the editor's start position), docs/specs/backup.md if it says
  what a second file does; update them with the behaviour.
Relevant files: the files named above and their tests.
Constraints: no schema change; copy, if any, in the String Catalogs (English and Vietnamese).
Validation: task format, task lint, task warnings, task test; screenshots for UIB-8.
Do not: drop an incoming file silently (say why it waits or was refused).
```

## G5-3 · TRK-3 — the finish and launch recovery off the main actor

```text
Outcome: finishing a long drive (hold to finish, the Live Activity's Finish) and recovering an
  unfinished drive at launch no longer walk the whole drive on the main actor; recovery replays the
  stored fixes once instead of three times.
User story: after a 3 h drive I hold to finish and the screen answers at once; when iOS ended
  Carodo mid-drive, reopening it shows the first screen and restarts GPS without a stall.
Existing behaviour (files read):
  - Core/Recording/DriveSessionManager.swift `end()` (:~686-692): `JourneyAnalysis.stopBands(of:
    recorder.metrics.route)` and `Journey.make` → `RouteSimplifier.simplify(metrics.route)`
    (Core/Recording/TripReplay.swift:~159-180) run synchronously on the main actor.
  - Core/Recording/TripRecovery.swift:45 `static func run` is `nonisolated async` without
    `@concurrent`, so it runs on the caller's actor (the main actor in TripReconciliation):
    `TripReplay.recover` replays every fix through RouteRecorder twice (`metrics`, then
    `keepingShort`), then `stoppedSince` a third time through StopDetector, then simplifies.
  - `DriveSessionManager.resume(_:)` (:~464-477) replays the stored trip on the main actor; needed,
    but it adds to the same launch.
  - docs/architecture.md (Algorithms) names "simplifying on the main actor" as a mistake; R6 covers
    whole-drive walks but its list (kept by hand, KL-5) lacks `RouteSimplifier.simplify` and
    `TripReplay.recover`.
Owner decisions needed:
  - G5-3a: how `end()` builds the saved journey. Proposed: the session state moves to "finishing"
    at once (the UI answers), the simplified route and stop bands are computed in a `@concurrent`
    function, then the journey is written as today (TripWriter already completes asynchronously);
    a relaunch in between is recovered as an unfinished drive, as today. Recommended: as proposed.
Acceptance criteria:
  - `TripRecovery.run` (or `TripReplay.recover`) has a `@concurrent` entry; recovery replays the
    fixes once and decides short or long from that one run's metrics (the A1 rules in
    `DriveFigures`, carodo-ios ffd973a, unchanged); R6's list in docs/architecture.md names both.
  - `end()` does no whole-route walk on the main actor; the finish's recorded figures, the saved
    route, the short-drive rule and the auto-finish trimming are unchanged: the existing
    DriveSessionManager, TripRecovery and short-drive tests pass unchanged, plus a test that a
    finish then a relaunch before the write recovers the drive.
  - An opt-in performance test (CarodoTests/Performance) with a synthetic 3 h drive at 1 Hz gives
    before and after times for `end()` and recovery (docs/architecture.md#complexity-budget).
Non-goals: incremental simplification during the drive; changing thresholds; resume's own replay.
Spec and docs: docs/tracking.md (Lifecycle: finishing), docs/architecture.md (R6, Algorithms).
Relevant files: Core/Recording/{DriveSessionManager,TripRecovery,TripReplay,TripWriter}.swift,
  App/TripReconciliation (or where recovery is called), their tests.
Constraints: P1 (nothing waits on a network), invariant 5 (accepted samples persisted before
  anything depends on them; small transactions; recovery at launch); no `Task.detached`; a stored
  `Task` captures `[weak self]` and is cancelled when the session ends.
Validation: task format, task lint, task warnings, task test, the opt-in performance test.
  **Device check required** (report it as pending until done): on an iPhone, finish a drive of
  1 h or more and confirm the screen answers at once; force-quit mid-drive and reopen, the drive is
  recovered with its route and the GPS restarts.
Do not: change what is saved or when a drive ends; drop or reorder fixes; commit before the owner
  has the device check (carodo-ios AGENTS.md, Git: behaviour only a device proves waits for review).
```

## Left open after group 5 (Low, waiting for the owner's pick)

Performance: DAT-7, DOM-4, DOM-5, DOM-6, DOM-11, UIA-4, UIB-9, UIB-11, Garage's half of UIB-5.
Bugs: UIA-8, DOM-3, DOM-7, DOM-8. Tracking and battery: TRK-5, TRK-6, TRK-7. On screen: XC-6,
XC-7, UIA-7, UIB-7, UIB-12 to UIB-16. Duplication and size: TRK-9, DOM-10, XC-2, XC-12, UIA-5, UIB-6,
XC-14. Tests: XC-4. Kept on purpose: TRK-8, XC-8's fades, XC-10's reservations.
Device checks still pending from earlier groups: TRK-1, A1 (ffd973a), PV-43, PV-44.
