# carodo-ios UI/UX and view organisation audit, 2026-11-14: findings and the order to fix them

Status: **first pass, all eight steps done 2026-11-14**, carodo-ios `7f1cc4b`..`e99f1f4`, unpushed. TD-10, TD-13 and TD-16 closed; PV-21 (the drive flow on an iPhone) open. **Second pass (flows, VoiceOver, contrast) audited 2026-11-14**, findings A1–A9 and steps 9–15 below, waiting for the owner. Audit at carodo-ios `34c519f` (`main`). Each step
below gets its own short plan, approved by the owner, before any code (AGENT_WORKFLOW.md); steps
are taken one at a time, in order, and each is one commit.

## How it was audited

- Source read with the `swiftui-pro` review rules: pattern counts over `Carodo/` and
  `CarodoWidgets/`, then the largest views (`MainTabView`, `JourneyDetailView`, `MapAtlasView`,
  `RecordingPanels`) and how every screen renders loading, failure and empty.
- 17 simulator screenshots on a simulator created for the audit (iPhone 18 Pro, iOS 27.2,
  `-carodo.sampleData YES`): Map, Journeys Explore and Day, Feed, Journey Detail, Start panel,
  recording sheet, Passport, Garage, a vehicle's page, Settings in Light and English; Journeys,
  Journey Detail and Feed in Dark, Vietnamese, accessibility-extra-large; Journeys, a vehicle's
  page and Feed in Vietnamese at xxxLarge. They were session scratch and are not kept; the launch
  arguments in `carodo-ios/docs/operations/setup.md` reproduce each one.

Not covered: no flow was tapped through (onboarding, Replay, Trim, Share, the sheets); no
VoiceOver run; no contrast measurement; nothing on an iPhone. `-carodo.debugOpenJourney` shows
Journey Detail with the floating bar still up, unlike the app (`AppRoute.journey.hidesFloatingBar`),
so that screenshot does not stand for the product.

What is sound and needs nothing: no deprecated SwiftUI API (`foregroundColor`, `cornerRadius`,
`NavigationView`: 0); navigation is value-based (`NavigationLink(value:)` 28, one
`navigationDestination(for: AppRoute.self)` per stack); no `ObservableObject`; haptics through
`sensoryFeedback`; Reduce Motion read in 41 places; APIs newer than iOS 18 kept in
`PlatformCompatibility.swift`.

## Findings

### UI/UX

| ID | Finding | Evidence |
|---|---|---|
| U1 | **Figures are lost at xxxLarge in Vietnamese**, the largest size Carodo supports (TD-16). The latest-drive card truncates its distance and time ("1… km", "24 p…"); a journey row truncates its clock time ("29,2 km · 38 phút · 2…"); the three stat tiles shrink unevenly ("53 giờ 11 phút" far smaller than "2.610 km" beside it); a vehicle's page truncates the label "Quãng đường…". Above xxxLarge the floating bar truncates its tab labels and covers content: the cap in TD-16 removes that, not the three layout faults | Screenshots: Journeys, vehicle page at xxxLarge, Vietnamese. `JourneyHeroCard`, `JourneyCards`, `StatColumn` |
| U2 | **The Feed's decorative shape crosses text.** On the invite card the Copper stroke runs through "…how long you drove" and reads as a strike-through; rows' shapes overlap the car's name. Light and Dark, English and Vietnamese, every text size | Screenshots: Feed. `FeedShapeBackground`, `FeedView` invite, `FeedRow` |
| U3 | **Failure states differ by screen.** Retry on Day, Feed and Passport; none on Journeys Explore, Garage, a vehicle's page, Places (a bare line of text) and Replay (a bare line of text): the person has to leave and come back. `LoadingView`, `ErrorView` and `EmptyStateView` in the design system have no caller, though `docs/design-system.md` lists them as the standard states | `JourneysView.swift:193`, `GarageView.swift:43`, `VehicleDetailView.swift:41`, `PlacesView.swift:21`, `ReplayView.swift:92` |
| U4 | **Two different things share one symbol.** The Map's layers button (top left) uses the symbol of the Journeys tab | Screenshot: Map |
| U5 | **Spacing is off the documented 4 pt grid.** Padding 14 (47 uses), 10 (36), 6 (28); card radii mix 14 (25), 18 (22), 20 (11), 12 (11). `Theme.Spacing` has 33 uses against about 450 literal paddings; `Theme.Colors` and `Theme.Typography` have next to none (already a Known gap in `docs/design-system.md`) | grep counts at `34c519f` |

### Code and view organisation

| ID | Finding | Evidence |
|---|---|---|
| C1 | **`MainTabView` is 1,127 lines** (TD-13; target under 900): 11 sheets, 14 `onChange`, 4 `task`, and the app's lifecycle work (what runs on `scenePhase`, garage and journal revisions) written inside `body`, where no test reaches it | `Carodo/App/MainTabView.swift:144-431` |
| C2 | **`JourneyDetailView` holds 28 `@State` and 15 presentations**, nine of them Booleans; `notMineAfterEditor` exists only to keep two presentations from overlapping | `JourneyDetailView.swift:17-75, 96-342` |
| C3 | **`LoadState` is declared in ten view models** (TD-10), and each screen draws the three states by hand (the cause of U3) | `Features/*/ViewModels` |
| C4 | **Files holding many types:** `RecordingPanels.swift` 13, `FeedIdentityView.swift` 12, `JourneyDetailMap.swift` 11 (1,014 lines), `MapKitShared.swift` 10, `PassportSections.swift` and `PassportStampsSection.swift` 9 each, `VehicleDetailView.swift` 9 | type counts at `34c519f` |
| C5 | **`Features/Journeys` is 46 files and 12,652 lines in two flat folders** (list, Day, detail, editing, Replay, video export, share card, place visits) | folder listing |
| C6 | **View models are built inside `destination(for:)`**, which runs on every `MainTabView` body pass: a new `PassportViewModel`, `PlacesViewModel`, `VehicleDetailViewModel`, `RecentlyDeletedViewModel`, `DriveDiagnosticsModel` is allocated and thrown away each time (the view's `@State` keeps the first). Seven views declare `@State var model` without `private` | `MainTabView.swift:949-1043`; `PlacesView`, `ReplayExportView`, `JourneyTrimSheet`, `ShareCardView`, `RecentlyDeletedView`, `ReplayView`, `BackupView` |

## Order of work

| Step | What | Findings | Debt | Commit by | Depends on |
|---|---|---|---|---|---|
| 1 | One shared `LoadState` and one view for loading, failed (with Retry) and empty; the three unused design-system views are replaced by it or removed; every screen in U3 gets Retry | U3, C3 | TD-10 | agent, with screenshots | none |
| 2 | Cap Dynamic Type at xxxLarge at the root, then fix the three layout faults at xxxLarge in English and Vietnamese, then remove code written only for accessibility sizes | U1 | TD-16 | **owner review** | none |
| 3 | Keep the Feed's shape clear of text (invite card first, then rows) | U2 | none | **owner review** (check with the Feed session first) | none |
| 4 | `JourneyDetailView`: one enum for its sheets and covers, one for its confirmations | C2 | none | agent | none |
| 5 | `MainTabView`: the drive start/finish flow and its toasts into one `@Observable` coordinator, the lifecycle work into one tested place, the car-log sheets into one modifier | C1 | TD-13 | **owner review** | 4 (same presentation pattern) |
| 6 | One type per file for the files in C4; `Features/Journeys/Views` and `ViewModels` into subfolders (Detail, Replay, Share, Day, Editing). Moves only, no behaviour change; done when no other session has those files open | C4, C5 | none | agent | 4, 5 |
| 7 | View models made by a factory the view calls once; `@State private` | C6 | none | agent | 5 |
| 8 | Remove `Theme.Colors` and `Theme.Typography`; keep one spacing and radius scale and apply it when a file is touched, never as a mass rewrite. A symbol of its own for the Map's layers button (owner picks) | U4, U5 | none | **owner review** | none |

## Done

- **Step 1** (carodo-ios `7f1cc4b`, 2026-11-14): one `LoadState` in `Core/Domain` (TD-10 closed),
  `LoadFailedView` with Retry on Journeys, Day, Garage, a vehicle's page, Places, Replay, Trim and
  Recently Deleted; the three unused state views removed. Retry is `.bordered` and large, not a
  Copper fill: Start Drive keeps the screen's one fill. DEBUG `-carodo.debugReadFailure S` shows
  the failed states with sample data; screenshots (Light English, Dark Vietnamese xxxLarge) of
  Journeys, Day, Garage, Places. Left open: the failure titles of Places and Replay end with a full
  stop, the others do not (copy, for the owner); a vehicle's page and Replay cannot be put in their
  failed state with sample data (unit tests cover them).

- **Step 2a** (carodo-ios `055e6b3`, 2026-11-14, accepted by the owner): `carodoTextSizeCap()` at the
  root of `CarodoApp` caps text at xxxLarge in two halves: SwiftUI's `dynamicTypeSize` for the
  root's tree, and the window's `traitOverrides.preferredContentSizeCategory` (the person's setting,
  no larger than xxxLarge, following a change in Settings) for what iOS presents beside it. The
  SwiftUI cap alone left sheets uncapped (the Garage sheet at the largest Larger Text size, figures
  cut), and a view's `maximumContentSizeCategory` does not reach a presented controller. Fixed at
  xxxLarge: the latest-drive card's figures stack when they do not fit (`ViewThatFits`), a
  journey row's line takes two lines, `StatColumn` wraps rather than shrinking to 60 %, the Garage
  card's paint and fuel take a line each in English and its model line keeps its wrapped height.
  **Why agents kept writing `isAccessibilitySize` branches after the 2026-11-12 decision** (four
  commits: `066de55`, `600d85d`, `ef7e8a8`, `393045d`): the rule lived only in TD-16 and an
  agent's memory, while `AGENTS.md` asked for screenshots at "a large Dynamic Type size" and the
  recipe in `docs/operations/setup.md` used `accessibility-extra-large`. The rule is now in
  `AGENTS.md` (UI convention, evidence lines) and `docs/design-system.md#typography`, and the
  recipe uses xxxLarge.
- **Step 2b** (carodo-ios `5ee58ee`): the 46 `isAccessibilitySize` branches in 24 files removed with
  what only they used (Day's one-day stepper and its two strings, the CarPlay badge's dot-only
  form, the elevation chart's and share card's own caps) and the spec lines describing them.
  Screenshots at xxxLarge before and after differ only in the status bar's clock. TD-16 closed.
- **Step 3** (carodo-ios `e4a0dbf`, 2026-11-14, accepted by the owner): `feedShape(...)` clears a Feed
  row's and the invite's shape around every laid-out line of text (`Text.LayoutKey`, soft edge),
  so no stroke crosses a word; the shape shows beside short lines and between them. Replaces the
  2026-11-11 rule "under text only a thin core with a halo", whose core read as a strike-through.
  The invite's shape is now a short stub beside its last line (owner: fine).
- **Step 4** (carodo-ios `75a9977`): Journey Detail's fifteen presentations are four enums (sheet,
  cover, confirmation, failure); `notMineAfterEditor` became a confirmation that waits for the
  sheet to close. 28 `@State` to 17. Each presentation checked through its debug argument; Trim
  and Merge open only on a journal in a trip store (`-carodo.sampleJournal N`), not on
  `-carodo.sampleData`, as before.
- **Step 5** (carodo-ios `f813f76`, owner approved the coordinator): `DriveFlow` (`@Observable`,
  owned by the shell) holds the garage the panels offer, starts (tap, Shortcut, car connection,
  Undo), finishes and their banners, the foreground catch-up and the diagnostics lines; 5 tests.
  `MainTabView` 1,127 → 898 lines (TD-13 closed). Not done, not needed for the target: the car-log
  sheets (fuel, odometer, expense) as a modifier of their own. A drive on an iPhone is PV-21.
- **Step 6** (carodo-ios `195fda6`, `b3d486e`): `Features/Journeys/Views` and `ViewModels` in one
  folder per part (Explore, Day, Detail, Editing, Visits, Replay, Share; `JourneyPresentation` at the
  root), moves only. The seven files of C4 split into 64: each primary type with the private
  helpers only it uses; a helper used by several files got its own file and lost `private`, the
  generic names renamed (VehicleDetailSection/Symbol/Divider, FeedSwitchGroup,
  RecordingMetricDivider). Screenshots at xxxLarge before and after differ only where the
  simulator's location setting did.
- **Step 7** (carodo-ios `62a623a`): measured first. With a journey open, `destination(for:)`
  makes its `JourneyDetailViewModel` 6 times in 40 s at rest and 9 while a drive records (a probe in
  its init, simulator, sample data), each from the simplified route only; the other models built
  there only store references. No factory or cache: it would prevent no measurable cost. The seven
  `@State var model` are `private`, set from an explicit init.
- **Step 8** (carodo-ios `e99f1f4`): the Map's layers button is `square.3.layers.3d` whatever the
  layer (owner's pick, 2026-11-14). One home per kind of token: brand colours `CarodoColor`,
  colours by role and status `CarodoSurface` (warning, success, error joined it, unchanged),
  spacing `CarodoSpacing` (the 4 pt scale, from `Theme.Spacing`), motion `CarodoMotion`, text
  styles, a card's radius `.carodoCard()`. `Theme` removed (its typography and radius scale had no
  user). The ~450 spacing numbers written in place are not rewritten; new and touched code uses
  the scale (design-system Known gaps).
- Checked 2026-11-14 at the owner's question: with iOS 18 the minimum, no availability check for
  an older system is left; every `#available` is iOS 26 (Liquid Glass, Apple Intelligence). The 11
  `UIGraphicsImageRenderer` (compositing on map snapshots) and one `UISelectionFeedbackGenerator`
  (inside an `MKMapView` delegate) are UIKit on purpose, not leftovers.

## Next session: flows, VoiceOver, contrast (brief)

Owner, 2026-11-14: a new session takes this, then the small leftovers. Read this file's Findings
and Done first; the code is carodo-ios `e99f1f4` or later.

```text
Outcome: an audit of what this one did not cover (How it was audited, "Not covered"), findings
  recorded here as a second pass, then fixed one step at a time like the first pass.
User story: someone using VoiceOver, larger text or a low-contrast setting can do everything the
  app offers; every flow ends where it should.
Existing behaviour (files read): steps 1-8 above; launch arguments in carodo-ios
  docs/operations/setup.md#qa-launch-arguments-debug open most states.
Owner decisions needed: (1) the two failure titles ending with a full stop ("Couldn't load your
  places.", "This drive can't be replayed right now.") while the others do not: drop the stop?
  (2) status colours (CarodoSurface.warning/success/error are system orange/green/red): tune to
  the palette or keep? Ask before changing either.
Spec (Ready?) and mockups: the owner is making Journeys mockups in parallel: do not restyle Journeys.
Acceptance criteria:
  - Flows walked on a simulator with taps (xcode-integration device-interaction, or the Xcode
    MCP), screenshots of each step: onboarding (3 pages, permission gate), Start Drive panel ->
    recording -> Hold to Finish -> summary sheet, Journey Detail -> Replay -> Export video,
    Trim, Share card (Aa, styles), Merge, Your trip editor, Garage add/edit vehicle, fuel/odometer/
    expense sheets, Feed join and profile sheets, Settings, Backup.
  - VoiceOver: every control has a short plain label (owner rule: memory voiceover-copy), order
    makes sense, nothing decorative is read; checked with the accessibility inspector or
    `xcrun simctl` + accessibility audit (XCUIApplication.performAccessibilityAudit in a UI test
    if a UI test target is approved; a new target is a P6 decision, ask first).
  - Contrast: copper text on ivory and on charcoal, secondary text, warning orange on dark,
    chips and the Feed shape behind text: measured (WCAG 2.1 AA 4.5:1 body, 3:1 large text/
    controls), numbers recorded.
  - Text at xxxLarge stays the rule (AGENTS.md, UI); never an accessibility-size branch.
Non-goals: new features, Journeys redesign, the ~450 spacing literals (Known gap: migrate only in
  files touched).
Relevant files/docs: this plan; carodo-ios AGENTS.md (UI, Copy, Resource safety);
  docs/design-system.md; docs/copy-and-localization.md (VoiceOver lines in both languages).
Constraints: a simulator of the session's own, addressed by UDID; sample data only in
  screenshots; strings in the String Catalogs with English and Vietnamese.
Validation commands/device checks: task lint, task warnings, task test; screenshots Light/Dark,
  xxxLarge, Vietnamese for every screen changed.
Allowed scope: carodo-ios views, catalogs, docs; this handbook plan and technical-debt.md.
Do not: commit with the harness's Co-Authored-By (P8); stage another session's files; run
  `task format` without checking it touched only your files.
```

Small leftovers from this pass, for the same session:

- The car-log sheets (fuel, odometer, expense, "Log for your car") from `MainTabView` into one
  modifier of their own (step 5, not needed for its target; makes the shell smaller still).
- Spacing: no mass rewrite; files the session touches move to `CarodoSpacing`.
- PV-21 (the drive flow on an iPhone) stays with the owner.

## Second pass: flows, VoiceOver, contrast (audit 2026-11-14, carodo-ios `e99f1f4`)

Status: **order approved by the owner 2026-11-14; second pass done: steps 9–13 and 15 in carodo-ios (`73adbac`, `463807c`, `8ff6cd6`, `1313cf1`, `e8ead48`), step 14 done in the same session (`23b0e43`).** Owner decisions the same day:
(1) the two failure titles drop their full stop (done with step 11's copy); (2) status colours are
tuned to the palette in Light to pass AA, every direct use through the token (step 12).

### How it was audited

- Flows tapped through on two simulators of the session's own (iPhone 18 Pro, iOS 27.2,
  `-carodo.sampleData YES`) with the Xcode device-interaction tools, about 125 screenshots (session
  scratch, not kept): onboarding, Start Drive → recording → Hold to Finish, Journeys → Journey
  Detail → Replay → Export, Share card and Aa, Your trip, Map controls, Passport, Garage (add, edit,
  archive, odometer, fuel, expense, histories), Feed (guest, Join, profile, reactions), every
  Settings row. English Light first, then Vietnamese at xxxLarge, then Dark.
- VoiceOver read from the accessibility tree of each screen (labels, traits, grouping, order),
  plus a source scan for icon-only buttons without a label (none left: all 23 candidates are
  labelled).
- Contrast measured from the tokens in `CarodoSurface`/`CarodoColor` (WCAG 2.1 relative luminance;
  system colours at their iOS values), and the places each pair is used counted in the source.

Not covered: Trim and Merge (the ⋯ menu offered neither on sample data or `-carodo.sampleJournal 30`
in this walk; not checked further), the summary after a finished drive (simulated GPS stayed on
Finding GPS, so the drive was discarded as short: a simulator limit), a real VoiceOver run with
speech, and an automated audit (`performAccessibilityAudit` needs a UI test target: a P6 decision).

### Findings

| ID | Finding | Evidence |
|---|---|---|
| A1 | **Replay is wider than the screen in Vietnamese at xxxLarge**: the header's right buttons (Make a video, Route style, Follow) and the panel's speed gauge are cut off at the right edge. English at xxxLarge fits | `ReplayView` header and control panel |
| A2 | **Other cuts at xxxLarge, Vietnamese**: Journeys' Explore/Day pill runs under the Passport and + buttons; Milestones' first-drive date "23 thg…"; the fuel sheet's station line "Station No. 12 · 35…"; Driving Pace breaks "30–60 / km/h" between figure and unit; the Passport's "Riêng tư" chip breaks in two | Journeys bar, `MilestoneDetailView`, `FuelEntrySheet`, Journey Detail pace card, Passport |
| A3 | **Decoration is read by VoiceOver under symbol names**: stat-tile icons ("Road With Lane Markings", "Open Gauge At 67 Percent…"), each car avatar twice ("Car Side View, Filled", "Car Side View"), onboarding rows ("Wi-Fi Off", "Lock"), Settings row icons beside their pickers ("Paper Banknote, Filled"), About's icon ("AboutIcon"), the Replay car and route ends ("Map pin") | Journeys, Journey Detail, Start panel, Settings, About, Replay, Export |
| A4 | **Things off screen or behind stay in the accessibility tree**: the onboarding map on pages 1 and 3, Garage cards off the carousel, the collapsed recording pill under the expanded panel, Journey Detail's hidden title (then read again in the content) | onboarding, `GarageView`, recording panels, `JourneyDetailView` |
| A5 | **Composite elements read badly**: the latest-drive card ("13,0, km, 24 min, +5 m, Daily, Long Thành": unit split, "+5 m" unexplained, place twice); Feed rows read twice (texts, then a combined line); Garage odometer "41.250" and "km" apart, "drives 45"; Journey Detail start/end rows do not say start or end; the Garage card's 12-week chart is 12 bars "0 to 1, 132.095"; day headers read "Yesterday, · 13 Nov"; missing live values read "–" | `JourneyHeroCard`, `FeedRow`, Garage card, Journey Detail, recording panel |
| A6 | **Controls with a wrong or missing name**: Finish exposed twice (icon and caption) and neither says it needs a hold; the collapsed recording pill opens the panel but has no button trait; Menus expose a second unlabelled button at the same frame (Summary period, Export's Hide and Length); text fields named only by their placeholder (vehicle name/make/model, place name, Claim, caption); the share-card style toggle always says "Stamp"; the card preview has no label; reactions are bare emoji; Auto Mode reads "Off" twice; "Update" and "Change" say no object; the Feed avatar is "Feed identity"; Join's title reads "Claim your name., Make it yours."; "Tốc độ TB" spoken as written; tiles in a grid read in order of height (Driving time before Distance; Update odometer before Log fuel) | recording panels, Journeys, Export, Garage forms, Places editor, Share, Feed, Settings |
| A7 | **Contrast, measured** (AA: 4.5:1 body, 3:1 large text and icons): Light secondary text on the page background **4.08** (on a card 4.60, passes); system orange and green on Light **1.9–2.2** and red **3.1–3.5**, used as text or status icons in **29 places** that bypass `CarodoSurface.warning/success/error` (Settings, iCloud, Diagnostics, Backup, Places, Feed sheets, Garage, recording requirements); Dark red on a card 3.63; on the live surface in Dark (`liveRaisedDark`) secondary text **3.87** and Copper **3.91**; secondary at 70 % opacity as caption text 2.5–3.6 (`JourneyCards`, `VehicleDetailView`, `VehicleEditorView`); disabled Save/Claim hard to read. Passes: primary text 10.7–15.3, Copper accent 4.6–6.0, Charcoal on the Copper fill 4.77. **Increase Contrast is not honoured**: the adaptive colours read only light/dark | `CarodoSurface`, grep counts |
| A8 | **Flow faults**: the "Share to Feed?" card looks like one button but only its 137×20 pt text responds (the start/end place rows are 20 pt tall too); Edit vehicle: the keyboard covers Save (no Save in the bar) and Cancel drops edits without asking; archiving a car is two dialogs with different words (a popover without Cancel from Edit, a sheet with Cancel from ⋯); the ⋯ menu says "Update odometer" where the card says "Add reading"; an archived car with no drives shows "0,0 km" (unknown is not zero); the place editor without a location spins on "Determining Location" forever, with no camera fallback; Export says "Whole drive · 12,3 km" for a 13,0 km drive with no word about the privacy trim; Passport scrolls under the status bar and its floating buttons with no backdrop; Backup's background is system grey, not the Settings surface; the Auto Mode sheet's car icon is system blue | Journey Detail, `VehicleEditorView`, Garage, Places, Export, Passport, Backup, `AutoModeSheet` |
| A9 | **Feed identity looks inconsistent (sample mock; for the Feed session)**: after Join and Start sharing, the Join card stays and Edit profile shows sharing Off; turning it on there leaves Settings at "Not sharing"; a guest's avatar shows a letter; after a relaunch the Feed avatar shows "T" while Settings offers "Create your profile" | Feed, Settings |

Checked and by design: "Auto Mode", "Auto finish" and "Driving Passport" stay English in Vietnamese
(glossary); the Feed shape beside short lines (step 3, accepted).

### Order of work (second pass)

| Step | What | Findings | Commit by | Depends on |
|---|---|---|---|---|
| 9 | Replay and the five other cuts fit at xxxLarge in Vietnamese (wrap or `ViewThatFits`, never an accessibility-size branch) | A1, A2 | agent, with screenshots | none |
| 10 | VoiceOver structure: decoration hidden, off-screen and covered views hidden, composite elements combined with one authored line, grid reading order by sort priority | A3, A4, A5 | agent | none |
| 11 | VoiceOver names: the controls in A6, new labels in the catalogs (English and Vietnamese, short) | A6 | **owner review** (copy) | 10 |
| 12 | Contrast: Light secondary text to ≥ 4.5:1 on the page; status colours as tokens, every direct `.orange/.green/.red` through them, tuned for 3:1 (icons) and 4.5:1 (text); live surface in Dark; no faded text below 4.5:1; colours for Increase Contrast | A7 | **owner review** (owner decision 2) | none |
| 13 | Flow faults in A8, one by one | A8 | agent; the archive dialog and the Export trim line need the owner | none |
| 14 | A9 handed to the Feed session (check whether the real store has it before fixing the mock) | A9 | Feed session | none |
| 15 | Leftover of the first pass: the car-log sheets out of `MainTabView` into one modifier | — | agent | none |

### Done (second pass)

- **Step 9** (carodo-ios `73adbac`): Replay's distance and speed take a row of their own when the
  one row does not fit (`ViewThatFits`), so the overlay and its header stay on screen; the
  Explore/Day pill is flexible down to the room between the bar's buttons; the first-drive tile
  falls back to a numeric date ("23-12") rather than "23 thg…"; the fuel sheet's station line takes
  two lines; a speed range is one unbreakable token (word joiner after the dash, no-break space
  before the unit); the Private chip keeps one line. Screenshots Vietnamese xxxLarge Light and
  Dark, English xxxLarge and default: English and default sizes unchanged. The same wrap of a
  figure from its unit elsewhere is TD-29. Lint, warnings (none), 2,149 tests pass.
- **Step 10** (carodo-ios `463807c`). **Correction to A3–A5 first:** the device-interaction
  hierarchy the audit read lists the children of a combined element, and elements marked
  `accessibilityHidden`, as if they were their own stops. Checked in the source, most of A3 and A4
  were not real: the stat tiles, onboarding rows, Settings icons, the Garage chart (one spoken line,
  `cardWeeksSpoken`) and Feed rows are already combined or hidden. What is reliable in that tree is
  an element's own label and position. Fixed where the source confirmed it: `HoldToConfirm` is one
  element (Finish read once, not icon and caption apart); a journey point's row reads "Start,
  Phú Nhuận, 7:40" in one button, its marker hidden; a stop's map marker reads its line's title,
  Replay's moving wheel is hidden (no "Map pin"); the Garage odometer reads "Odometer 41,250 km"
  and its button "Update odometer" (also on the vehicle page); a count reads number first ("45
  drives"); Log for your car's tiles share their top (titles line up, read in order); the
  onboarding map is hidden. Checked through the tree's labels after the change. Left to the
  Journeys session's redesign (Explore and Day were being rebuilt meanwhile, `7d91aeb`): the latest
  drive card's line, Day headers, the stat strip's order. A real VoiceOver pass with speech, or
  `performAccessibilityAudit` (a UI test target: P6), is still the only proof of A3/A4.
  Lint, warnings (none), 2,192 tests pass.
- **Step 11** (carodo-ios `8ff6cd6`, copy approved by the owner): "Avg speed" is spoken "Average
  speed" (Journey Detail, live panels; `StatColumn.spokenLabel`), a dash for a figure not
  measured yet "Not yet" / "Chưa có" (`DisplayFormat.spokenFigure`, tested; the live figures, the
  speed dial, the context row), Change "Change vehicle", Auto Mode's "Off" said once, the live
  panel's Finish takes the floating button's existing hint "Hold to finish the drive" (the
  approved "Double-tap and hold…" was dropped: `copy-and-localization.md` keeps "Double tap" out of
  hints, and one gesture keeps one line). The two failure titles lose their full stop (owner
  decision 1). Not real in the source, so unchanged: the text fields (labelled by their
  `TextField` title), Export's menus (labelled with values), the Stamp toggle (on/off with a
  selected trait). Left to the Feed session with A9: reactions as bare emoji, the avatar's "Feed
  identity", Join's ".,". The rule went into `docs/copy-and-localization.md` (VoiceOver lines).
  Lint, warnings (none); 2,180 tests pass with `RouteGlyphMakerTests` skipped (another session's
  uncommitted change was failing it at the time); `AtlasMapViewTests` failed once by timing, then
  passed.
- **Step 12** (carodo-ios `1313cf1`, colours chosen by the owner from before/after images and
  swatches, 2026-11-14): Light `textSecondary` 106·102·96 (4.9:1 on Ivory, was 4.1); `warning` a
  vivid red-orange 232·84·30 for icons, dots and borders only, its words in the text colour (the
  owner found a burnt orange that passed as text too dark and dull; no vivid orange reaches 4.5:1
  on Ivory); `success` teal 0·122·110 (4.5:1, also as text; the owner wanted it away from system
  green); `error` brick 186·44·36 (5.2:1), Dark 255·118·110; the live panel is the Dark card in
  both appearances (secondary and Copper 4.7:1 on it, were 3.9). 33 direct system orange, green
  and red go through the tokens (icon tiles' own colours stay). Increase Contrast now gives text,
  Copper, lines and status a stronger value (6–7.5:1, lines 3.5:1). `docs/design-system.md`
  gained a Contrast section with the measured table. Not in this step: disabled buttons (iOS's
  own dimming) and the floating bar's translucency over the satellite map. Lint, warnings (none),
  2,195 tests pass.

- **Steps 13 and 15** (carodo-ios `e8ead48`, owner decisions 2026-11-14: one archive sheet,
  "ends hidden"): "Share to Feed?" is one 44 pt button across the card; a journey point's whole
  timeline row opens it (content shape 2 pt into the gap, so a one-line row is 44 pt). Edit vehicle:
  Save in the bar (the bottom button went; the title says Add vehicle when adding), Cancel after a
  change asks "Discard Changes" / "Bỏ thay đổi", a swipe down is blocked while edited. Archive: the
  form opens `ArchiveVehicleSheet` like the card's ⋯ and the vehicle page, with the vehicle's
  totals (the editor now takes a `JourneySummary`; from the Garage's Edit it had said "no drives"
  for any car); the dialog's four strings removed. The ⋯ menu and Log for your car's tile say "Add
  reading" before the first. An archived car never driven: "No drives" / "Không có chuyến nào".
  Place editor: with location not allowed a new place starts at the latest drive's end (else the
  first place), no location button; allowed, it still follows the person, with the same fallback
  instead of 0, 0. Export: "· ends hidden" / "· đã ẩn hai đầu" after the figures while either end is
  hidden (a part says Part). Passport: the system bar and a soft scroll edge (was a hidden bar).
  Backup on the Settings surface; the empty car-audio symbol in the secondary colour (found cars keep
  their blue/green icon tiles). Step 15: `CarLogSheets` (App/) owns Log for your car and its three
  sheets; `MainTabView` keeps a flag and the action. Screenshots English Light, Vietnamese xxxLarge
  Dark (edit form, place editor without location, Passport scrolled, Backup, Auto Mode). Not seen on
  screen: the discard dialog, the archive sheet from Edit, the ⋯ menu wording, the past-vehicle
  line and the Export line (taps or an archived sample car needed; the Export line is unit-tested).
  Lint, warnings (none), 2,198 tests pass.
- **Step 14** (carodo-ios `23b0e43`, owner asked to do it here, 2026-11-14). A9 checked on the real
  local store first (claim, Start sharing, Edit profile): sharing reads On and no Join card stays,
  so those three were the sample mock's (no-op actions, sharing always Off); the mock now keeps the
  choices for the session (`FeedSharingActions.sample`). The letter avatar was real: a guest's
  avatar took the initial of "Driver"/"Tài xế" (D, T); `OwnAvatar` shows a person symbol until a
  username exists (shared with Settings). VoiceOver: the avatar says what it opens (Join the Feed /
  Edit profile), Join's title reads as two sentences, reactions by name and count (Fire, Coffee,
  Applause, Road, Party / Lửa, Cà phê, Vỗ tay, Đường xa, Ăn mừng; owner approved). Also the owner's
  report of a jump on entering the Feed: recorded at 10 fps on the simulator, the first visit per
  launch showed the skeleton, a crossfade with one narrower layout (rows rewrapped), then the shapes
  drawing in and the warm-up line filling; all three removed with the draw-in code, the page's width
  fixed from the first frame (owner checked on an iPhone: no jump). 2,199 tests, lint, no warnings.

### Next session: steps 13–15 (brief, done)

Owner, 2026-11-14: a new session takes the rest of the second pass. Read Findings A8–A9, Order of
work (second pass) and Done (second pass) first; the code is carodo-ios `1313cf1` or later.

```text
Step 13 (A8 flow faults), one at a time, each checked on a simulator of the session's own:
  - "Share to Feed?" card: the whole card takes the tap, not only its text; start/end place rows
    get a 44 pt target.
  - Edit vehicle: Save reachable above the keyboard (or in the bar); Cancel after a change asks
    to discard.
  - Archive a car: one dialog, one wording, from Edit and from the card's ⋯ (OWNER picks the
    wording and whether it is a sheet or a confirmation).
  - The ⋯ menu says "Add reading" when the car has none (as the card does).
  - An archived car with no drives: no "0,0 km" (unknown is not zero).
  - Place editor without a location: a camera on the journal's drives instead of an endless
    "Determining Location".
  - Export: a line saying the ends are hidden when the length differs from the drive (OWNER
    approves the copy, English and Vietnamese).
  - Passport: a backdrop under the status bar and its floating buttons when scrolled.
  - Backup: the Settings surface, not system grey. Auto Mode sheet: the car icon not system blue.
Step 14: hand A9 (Feed identity) and the Feed VoiceOver items (reactions as bare emoji, the
  avatar's "Feed identity", Join's ".,") to the Feed session.
Step 15: the car-log sheets (fuel, odometer, expense, "Log for your car") out of MainTabView into
  one modifier of their own.
Method notes: the device-interaction hierarchy lists children of combined elements and hidden
  ones: trust only an element's own label; confirm exposure in the source. Set text size with
  `xcrun simctl ui <sim> content_size extra-extra-extra-large` (the launch argument is capped
  away). Colour or visual taste: before/after images opened locally in Preview. Commit by path
  (`git commit -- <paths>`): other sessions share the tree.
Simulators kept for this: "Carodo A11y QA" C24D62C2…, "Carodo A11y QA 2" 2F921BB6… (iOS 27.2).
```

## Third pass: the mark on the Start Drive button and the vehicle marker (owner, 2026-11-15)

Two items the owner raised after using the app. Assessed at carodo-ios `361e3a2` with a
simulator run (iPhone 18 Pro, iOS 27.2, `-carodo.sampleData YES`, `-carodo.debugStartDrive YES
-carodo.debugFollow close`) and an HTML mockup drawn from the brand SVG (`carodo-mark-mono.svg`,
the same geometry as `CarodoMarkGeometry`). Mockup and screenshots are session scratch, not kept.

### Findings

| ID | Finding | Evidence |
|---|---|---|
| B1 | **The Start Drive button's mark is Charcoal on Copper, while every other place the wheel sits on a dark or tinted fill draws it light** (the live marker: Ivory wheel, Copper road on Charcoal; About Carodo's tile: white wheel). The owner reads the Charcoal mark as heavy ("black on ivory"). On the simulator the iOS 26 Copper glass samples at about (179, 120, 76), close to brand Copper; on an iPhone over a light map it may wash lighter, which is the owner's impression to confirm | `FloatingNavigation.swift` `SpinningMark` (`CarodoMarkView(wheelColor: .charcoal, journeyColor: .charcoal)`); `docs/design-system.md` colour table: "the mark or icon on the Copper Start Drive button" is Charcoal |
| B2 | **Contrast limits the light options.** Against brand Copper: Charcoal 4.8:1, white 3.3:1, Ivory 2.9:1 (a graphic needs 3:1, and the button is a driving surface read at a glance). Against the glass sample: white 3.6:1. Against one step deeper Copper (#A86F47): white 3.9:1. Ivory alone falls short; white passes narrowly; white on a deeper Copper passes with margin | Computed, WCAG relative luminance |
| B3 | **The vehicle marker is large for a street-level map.** `DriveLocationMarker` is a 40 pt disc (wheel 30 pt inside) with a Copper tip outside it, 64 pt in all; at the follow camera's close zoom it covers about a block and the junction the car is at, about 10 % of the screen's width. The system's own location dot is roughly half that. The same marker moves along Replay (`ReplayMapView` hosts it at a fixed 64 × 64) | `VehiclePositionMarker.swift` (`size = 40`, frame `size + 24`), `ReplayMapView.swift:538`; screenshot at follow close |

### Options for B1 (owner's choice, mockup A–D)

- **A. As today:** Charcoal mark on Copper (4.8:1).
- **B. Ivory mark on Copper** (2.9:1): matches the live marker's wheel, below 3:1. Not recommended.
- **C. White mark, the button one step deeper Copper** (#A86F47, 3.9:1): reads like iOS 26's own
  prominent tinted buttons (white glyph on a tinted glass), and like the live marker's light wheel.
  Changes the "Drive action" row of the design system: the same rule binds Start in the panel and
  Hold to Finish, so they move together, or the bar button is named the one exception.
- **D. Two-tone:** Ivory wheel, Charcoal road (2.9 / 4.8): busy at 38 pt, the wheel still under 3:1.

Recommendation: **C**, if the owner prefers the light wheel after seeing it; otherwise A stays.
Either way the stop and pause symbols that replace the mark during a drive take the same colour as
the mark, so the button does not change ink when a drive starts.

### Recommendation for B3

A **32 pt** disc (wheel about 25 pt; spokes and road still read), the tip scaled with it, one size
constant shared with Replay's host frame instead of its literal 64. 28 pt starts to lose the
spokes; 34 pt is a smaller change if 32 feels too light on the iPhone. The ring, hairline, shadow
and tip colours stay. Proof is on the iPhone during a drive (glance legibility at speed, in
CarPlay-less daylight), not on the simulator.

### Order of work (third pass)

| Step | What | Findings | Commit by | Depends on |
|---|---|---|---|---|
| 16 | Vehicle marker to 32 pt, one size for the live map and Replay; `docs/design-system.md` Map markers row | B3 | agent with screenshots (Light, Dark, Replay); **owner device check** (PV) | none |
| 17 | The Start Drive mark in the option the owner picks; if C, the Drive action row of `docs/design-system.md`, Start in the panel and Hold to Finish with it, contrast checked in Light and Dark on glass and on the iOS 18 fallback | B1, B2 | **owner review** (taste) | owner's pick from the mockup |

Why 16 first: it needs no decision (one size, measurable), it is small, and its proof rides on the
next real drive; step 17 waits on the owner's pick and changes a design-system rule.

Owner, 2026-11-15: **C** for B1 and **32 pt** for B3, both as recommended.

### State (third pass)

- **Step 16 done** (carodo-ios `15f6c08`): `DriveLocationMarker` 32 pt disc
  (mark padding 4, ring 2 pt, tip 12 × 8 pt), 52 pt in all as `DriveLocationMarker.side`, which
  Replay's annotation now uses; the Map tab's annotation keeps its 80 pt box (shared with the user
  dot's cone). Docs: `design-system.md` Map markers row, `specs/navigation.md`.
- **Step 17 done** (carodo-ios `1b53306`): `CarodoColor.copperDeep`
  (168, 111, 71); Start Drive in the bar (glass tint, the mark, stop and pause) and Hold to Finish
  in white on it. **Narrower than first written:** the Start panel's labelled button keeps
  Charcoal text on brand Copper, because white text on `copperDeep` is 3.9:1, under the 4.5:1
  text needs (a Copper deep enough for white text, ≈ #9D653C, reads brown and drops to 3.3:1
  against a Charcoal page). Replay's play and the Auto Mode sheet's round button were not Drive
  action and stay Charcoal on Copper. Docs: `design-system.md` (colour table, Which copper,
  Driving surfaces, Buttons), `specs/drive-recording.md`, `specs/navigation.md`.
- Checks: swift-format lint on the touched files, `task warnings` (no warnings), `task test`
  (2,240, 0 failures). Simulator screenshots Light and Dark: Map idle, live drive, Hold to
  Finish, Replay. Device check open: the marker's glance legibility at speed, the white mark on
  glass over a light map in daylight.

## Considered and not planned

So nobody audits them again:

- **17 `AnyView` view factories between features** (`MainTabView`, `JourneyDetailView`,
  `AutoModeSheet`, `RecordingPanels`): they sit at sheet roots, never in a list, and exist because
  a feature may not reference another feature's views. Replace with a generic only when the file
  is being reworked (step 5).
- **`MapAtlasView` keeps heading and coordinate in `@State` at the root of an 821-line view.** The
  performance audit measured this screen on an iPhone; touch it only if a new measurement shows a
  cost.
- **17 `Binding(get:set:)`** (Settings pickers, confirmation dialogs driven by an optional): correct
  as written; step 4 removes the Journey Detail ones.
- **Five `ForEach(..., id: \.offset)`** over content that does not reorder (chart points, trim bars,
  FAQ steps).
- **24 fixed font sizes:** all symbols inside fixed-size controls, as `docs/design-system.md`
  allows.

**PV-21 closed (2026-11-25, owner).** Step 5's drive flow on the iPhone, 2026-11-20 (a build after
carodo-ios `f813f76`): the log shows tap starts, a hold to finish, drives started by the linked car
(Bluetooth, CarPlay) and ended by themselves; the owner saw the summary, the banner with Undo and
the toast after a relaunch.

