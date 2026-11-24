# Audit 2026-11-24, group 7: clean-up and merges

Status: **done** (2026-11-24): G7a carodo-ios `ae222c5` (D10–D12 as recommended), G7b `1bc8a7c`;
the Rhythm chart's day letters centred under their bars in `a4ae44f` (found on G7a's screenshots).
Deviations: G7a removed 25 catalog keys, not 23 (`stats.window*` went with `DisplayFormat.window`),
and hid three more spoken separators (Passport header, Feed share row, recording panel). G7b merged
fifteen binary searches, not eight (every hand-written one used the same search over a slice), and
kept the near-route index's build on boxes (only a query walks cells). What is left: TD-99, TD-100,
TD-101. Source: the
[2026-11-24 carodo-ios delta audit](../audits/2026-11-24-ios-delta-audit.md): B5, B6, section C
(what groups 1–6 left), section D, A20, and the weather twin of A13. Every item was re-read
against carodo-ios after G6. Line numbers are from that tree; another session may move them, so
re-read first. Groups 1–3: [audit-2026-11-24-groups-1-3.md](audit-2026-11-24-groups-1-3.md);
groups 4–6: [audit-2026-11-24-groups-4-6.md](audit-2026-11-24-groups-4-6.md).

## How to start

1. Read `carodo-ios/AGENTS.md`: Conventions (Reuse before adding; Comments; Copy; UI), and
   Self-review.
2. **Two commits**, in this order:
   - **G7a** removes and fixes: dead code, stale comments, rule breaks. No behaviour changes
     except the reactions leftovers (D10).
   - **G7b** merges what is written twice, and carries two small logic fixes that use the merged
     code.
3. For each: re-read, wait for the decisions, test first where behaviour is pinned, then the
   change.
4. Shared files with other sessions: `*.xcstrings`, `JourneyDetailView.swift`, `MainTabView.swift`.
   Stage only your own hunks (HEAD plus your change, `git update-index --cacheinfo`).
   `JourneyWeatherSection.swift` has another session's uncommitted work: leave it out, together
   with the weather card's duplicated spoken line (audit C).
5. Screenshots: G7a changes three Feed rows at the largest text sizes (D12) and the separators'
   VoiceOver. Take Light, Dark, xxxLarge and Vietnamese shots of the Feed and the Passport's Rhythm
   card.

## Owner decisions

| # | Question | Recommendation |
|---|---|---|
| D10 | Reactions are hidden from the Feed (feed.md, Reactions: "data and server behaviour remain in place"), but the Feed's view model still works for them on every refresh: an `identity()` network call (`isMember`, read by no view), a journal read to hold the reader's own rows, a timer task at the next quarter, `react` and its taps. Remove the view-model side? | **Yes.** Remove it from `FeedViewModel` and `FeedView`. The repository, API and server stay as feed.md says, and git keeps the UI side for when reactions return. |
| D11 | 23 catalog keys are used by no code (grep of every generated symbol): Feed `headline.drives`, `headline.drives.car`, `reaction.*` (5), `reactions.add`, `reactions.count`; Map `placeCard.rename`, `placeCard.renameNote`; Journeys `detail.start.*` (4), `detail.end.*` (6), `detail.provenance`, `detail.provenance.unknown`. Remove them? | **Yes**, after a second grep for a key built at run time (`String(localized: String.LocalizationValue(…))`). Keep AppShortcuts: its phrases are read by App Intents, not code. |
| D12 | Three Feed rows branch on `isAccessibilitySize` (FeedRow.swift:44, :186, :256). The rule is never to write such a branch: text stops at xxxLarge (`carodoTextSizeCap`), so these branches never run. Remove the branches and keep the xxxLarge look? | **Yes.** Two lines at most, and the shape stays, as now at xxxLarge. Check the screenshots at xxxLarge. |

## Considered and rejected

- **The `" · "` separators joined in code** (audit D). 21 places do it; it is the codebase's way
  of separating parts of one line, not a copy fault.
- **The Feed pulse header says "a week" whatever `windowHours` says** (A21). The window is a
  contract constant (`PublicFeedItem.windowHours` = 168), so "A week on the road" is the copy for
  it. Only the dead `DisplayFormat.window(hours:)` goes (G7a).
- **B2, one province pass per Passport load** (groups 4–6, G6). Measured on 2026-11-24: about
  42 µs a match (`BoundaryIndexPerformanceTests`, Debug, simulator), so about 5 ms for the
  owner's journal at three passes. Recorded in technical-debt.md, to be redone past about
  1,500 drives.
- **The visits figures, ordered differently on the place card and the visits page** (audit C). A
  product call; it goes to the owner with screenshots, not into a clean-up.

---

## G7a · Remove and fix: dead code, stale comments, rule breaks

```text
Outcome: nothing left that no screen uses; every comment says what is true; no branch for text
  sizes that never reach a screen; no separator read out or translated as a word.
Existing behaviour (files read):
  - Reactions leftovers (D10):
    - Features/Feed/ViewModels/FeedViewModel.swift:
      - :42, :91 `isMember` (an `identity()` call per standing load), read by no view;
      - :139 and :187-215 `holdOwnRows`, `offersReactions`, `nextOwnRelease`, and the release that
        follows them;
      - :54 and :261-282 `react` and `reactionTaps`.
    - Features/Feed/Views/FeedView.swift:90-95: the `.task(id: model.nextOwnRelease)` timer.
  - Dead code:
    - FeedRow.swift: `FeedChip` (:273, no caller) and `FeedLayout.dividerOpacity` (:302);
    - Features/Map/ViewModels/MapAtlasViewModel.swift: `rename(placeID:to:)`, called by tests only;
    - Core/Formatting/DisplayFormat.swift:84: `window(hours:)`, no caller.
  - A text-size branch that never runs (D12): FeedRow.swift:44, :186, :256.
  - Stale or misplaced comments:
    - FeedRow.swift:145: the doc comment about the reader's own row sits on `chip(_:)`, but belongs
      to `avatarName`.
    - Features/Passport/Views/PassportStampsPage.swift:3-5: "Milestones are Road Miles and
      Faithful Car only … slice 3". Provinces exists.
    - Features/Passport/ViewModels/PassportViewModel.swift:399-400: the doc comment for
      `refreshNewRoad` sits above `loadRegularPlaces`.
    - Core/Recording/PlaceDetectionRun.swift:27-29: "if that ask fails and nothing else of the
      journey was saved" describes a partial save that never happens: any failure saves nothing.
      The reasons for reading the queue before the places, and for the budget, were dropped.
  - Separators that are words to VoiceOver and translators:
    - `Text("·")` in Features/Feed/Views/FeedPulseHeader.swift:23 and
      Features/Passport/Views/PassportRhythmDistanceSummary.swift:22, :36. The codebase's way is
      `Text(verbatim: "·").accessibilityHidden(true)` (VehicleIdentity.swift:77).
    - PassportRhythmDistanceSummary.swift:44 builds an accessibility label from an interpolated
      literal, which is not in the catalog.
    - PassportRhythmDistanceChart.swift:48-49: `.value("Day")` and `.value("Distance")`, which
      Audio Graphs speaks.
  - Unused catalog keys (D11): listed in the decision.
  - The visits page's Edit (A20), AppDestination.swift:192-196:
    - a failed `livePlaces()` read returns nil silently;
    - `locationAllowed: false` is hard-coded, so the editor never offers the person's position.
      The Places route passes `location.isAuthorized`.
Owner decisions needed: D10, D11, D12.
Acceptance criteria:
  - D10: the five reaction members and the timer task are removed, together with their tests,
    and FeedViewModelTests is updated. `FeedRepository.react` and the API stay. A Feed refresh
    makes no `identity()` call and no journal read (a counting fake shows it).
  - The dead members are removed; their tests go or are rewritten against the public path
    (`MapAtlasViewModel.rename`: a test of the editor's save instead, if one is not already there).
  - D12: the three branches are removed. Rows behave as they do today at xxxLarge.
  - Comments: each one fixed to say what is true, one line where one line does. PlaceDetectionRun's
    doc names the two reasons again: the queue is read first because a restore can land between
    the two reads; the budget is there because Apple throttles every screen.
  - Separators use the codebase's form. The summary's accessibility label is a catalog entry with
    named placeholders and both languages (Passport.xcstrings). The chart's `.value` titles are
    catalog strings: reuse the Rhythm's own "Day" and "Distance" if they exist, else add them.
  - D11: the keys are removed after a second grep for run-time keys. LocalizationTests pass.
  - A20:
    - the editor takes `locationAllowed` from the container's location authorisation, as the
      Places route does (AppDestination's other `PlaceEditorModel` call);
    - a failed read keeps Edit off with a message the visits page already has for a failed read,
      or none if there is none: never a dead tap. Ask the owner if a new line of copy is needed.
Non-goals: the Feed's layout, reactions' server side, and anything in JourneyWeatherSection.swift.
Spec and docs:
  - docs/specs/feed.md, Reactions: "the view model holds no reaction state; the repository and the
    API keep them";
  - docs/specs/places.md, if the visits page's Edit gains a failed state.
Validation: task format, task lint, task warnings, task test; screenshots as in How to start.
Do not: remove `Reaction` from the domain or the API client; touch AppShortcuts.xcstrings.
```

## G7b · Merge what is written twice, and two fixes that use it

```text
Outcome: one point-on-segment projection, one binary search over sorted values, one "stale save"
  guard for derived lookups; the near-route index never walks a quadratic box.
Existing behaviour (files read):
  - Point on a segment, three copies:
    - Core/Domain/Geo.swift:114 `LocalProjection.squaredDistance(from:toSegment:)` works out the
      fraction `t` and drops it;
    - Core/Geodata/NearRouteIndex.swift:102-107 `projected` computes the same `t`;
    - Core/Recording/GapHealing.swift:360-372 `nearest` computes `t` and the distance inline.
  - Metres to degrees for a margin, twice: NearRouteIndex.swift:63-64 and
    Core/Geodata/BoundaryIndex.swift:32-33.
  - `Geo.distance` on `SIMD2`, wrapped twice: PassageAnalysis.swift (`distance`) and
    GapHealing.swift:317 (a local func).
  - Binary searches written by hand, with two midpoint roundings:
    - Core/Replay/ReplayTimeline.swift:622, :637, :684, :694, :1054, :1099, :1110;
    - Core/Domain/Journey/RoutePoint+Time.swift:6.
  - GapHealing.swift:328-329: the direction is found by comparing whole arrays (`way == line`)
    twice per candidate. That is O(n), and wrong for a line that reads the same reversed.
  - App/AppDestination.swift:221 and :240: the same "refresh the journal, then run the enrichment"
    closure, written twice.
  - B5: NearRouteIndex.swift:70 and :165-169 `Cell.covering` allocates every 0.01° cell of a step's
    box, so a 50 km straight gap is about 2,000 cells per call, three calls per step in
    PassageAnalysis.
  - The weather twin of A13: GRDBJourneyRepository+Weather.swift:42-60 `saveWeather` checks only
    that the trip exists. A trim or a remote apply between the lookup and the save keeps facts for
    the old ends. `RoadMatch` now claims first (`claimRoadMatch`, G3).
Owner decisions needed: none.
Acceptance criteria:
  - `LocalProjection.segmentFraction(of:on:_:) -> Double` (0…1). `squaredDistance`,
    NearRouteIndex's `projected` (removed) and GapHealing's `nearest` call it.
  - One `LocalProjection.degrees(forMeters:atLatitude:) -> SIMD2<Double>`, used by both indexes.
  - One `Geo.distance(_ a: SIMD2<Double>, _ b: SIMD2<Double>)` (x the longitude), used by
    PassageAnalysis and GapHealing.
  - One `partitionIndex` on `RandomAccessCollection` (the first index where a predicate turns true),
    in Core/Domain, with its own tests on both sides and on an empty array. Each of the 8 searches
    calls it.
    - The searches that look for "the last at or before" become `partitionIndex - 1`, clamped.
    - ReplayTimelineTests and RoutePoint+Time's tests must pass unchanged.
    - STOP and report if one of them does not map onto it without a behaviour change.
  - GapHealing: the loop carries a `reversed: Bool` beside each way, and picks entry and exit from
    it.
  - AppDestination: one private func, e.g. `journalChangedOutside()`, used by the backup's and the
    GPX import's `onRestored` / `onImported`.
  - B5: `Cell.covering` walks the cells along the segment (a supercover line walk over the grid,
    with the margin as a band), never the whole box. A test on a 50 km diagonal step: the cells
    visited are O(length), and the answer is the same as the box's on the existing
    NearRouteIndexTests.
  - Weather: the claim pattern of `RoadMatch`, reused, not copied:
    - lift `claimRoadMatch` into `claimEnrichment(_ kind:, journey:, at:)` and the save guard into
      one helper;
    - `TripWeather.run` claims before it reads the ends;
    - `saveWeather` writes only under its claim, and only for a journal drive.
    - A test as RoadMatchTests' `testAnEditWhileMatchingKeepsNothing`, for weather.
    - Journey Detail's on-open lookup (`facts(forJourney:)`) claims the same way.
Non-goals:
  - GapHealing re-asking Apple for gaps already healed after a version bump (B7). It changes what
    is asked of Apple, so it gets its own brief (technical-debt.md).
  - Any change to what the binary searches return.
Spec and docs:
  - docs/architecture.md#algorithms--one-per-problem: name `partitionIndex` and the cell walk;
  - docs/data-model.md: the claim is for `weather` too (the `trip_enrichments` status row);
  - docs/architecture.md#complexity-budget if B5 changes a stated bound.
Validation: task format, task lint, task warnings, task test; the opt-in
  `BoundaryIndexPerformanceTests` before and after (no regression); no screenshots (nothing on
  screen changes).
Do not: change a threshold; change the Replay's timing; claim an enrichment without the same
  forget paths deleting the claim (they already delete the row).
```

## After group 7

Close the audit's remaining rows. Add to technical-debt.md: B7 (GapHealing re-ask), B2 (the
province pass, its measurement and the 1,500-drive threshold), and the visits figures' order (the
owner's call).
