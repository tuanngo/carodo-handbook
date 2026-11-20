# Design system: one card and one chevron, screen by screen (audit D)

Status: **done** (2026-11-20): every screen below is converted, each accepted by the owner. Handoff for a fresh session. Source: the
[2026-11-20 full source audit](../audits/2026-11-20-carodo-full-source-audit.md) XC-3, XC-5, XC-9,
and [audit-2026-11-20-group-3.md](audit-2026-11-20-group-3.md) section D.

## Settled (owner, 2026-11-20)

- **One card:** `.carodoCard()` (the `elevated` fill, 0.5 pt hairline at 60 %, radius 18 by
  default, `cornerRadius:` when a screen needs another). The `card` colour is only a fill
  *inside* a card (a field, a key, a chip, a round button), never a card of its own.
- **One chevron:** `DisclosureChevron()` (footnote semibold, `textSecondary`, hidden from
  VoiceOver). **Exception:** a row in a system `List` (Settings) keeps matching the chevron the
  system draws for its `NavigationLink`s (`.tertiary`).
- **Screen by screen:** one commit per screen, with before and after screenshots.
- **Spacing:** no bulk replacement of the ~1,040 numbers; move a number to `CarodoSpacing` only
  where a line is changed anyway.

Foundation already in carodo-ios `a710127`: `DesignSystem/Components/DisclosureChevron.swift`,
`PlaceVisitRow` using it, `docs/design-system.md` (Shape and spacing, Known gaps).

## How to take a screen

1. Find its sites: `grep -rn 'systemName: "chevron.right"'` and
   `grep -rn 'CarodoSurface\.card\b\|CarodoSurface\.stroke'` in its files. Not every `card` fill
   is a card: a round button, a key, a field inside a card stays.
2. Screenshots **before** (Light, Dark, xxxLarge, Vietnamese) on a simulator of your own, by
   taps with AXe (`carodo-ios/docs/operations/setup.md`, Screenshots as evidence; launch with
   `-carodo.hasCompletedOnboarding YES -carodo.sampleData YES`). Keep them in the scratchpad.
3. Change: a hand chevron → `DisclosureChevron()`; a hand card (a `card` fill, a stroke at 100 %
   or 70 %, a `RoundedRectangle` background) → `.carodoCard(cornerRadius:)` keeping its radius
   unless the owner says otherwise.
4. Screenshots **after**, the same four. A visible difference is expected (a fill, a hairline, a
   chevron's weight); a layout shift is not.
5. `task format`, `task lint`, `task warnings`, `task test`. This is UI polish: show the owner the
   before/after pairs and **commit once the owner accepts** (carodo-ios AGENTS.md, Git). Stage
   only the screen's files (other sessions edit in parallel; `project.pbxproj` may carry their
   files, see below).

## Screens, in order

1. **Passport** — done, carodo-ios `55c60a0` (owner accepted 2026-11-20): six chevrons to
   `DisclosureChevron()`; no hand card was left (MilestoneDetailView's `card` fills are tier
   markers inside a card). Original notes:
   - `PassportExplorationSection.swift` — 2 chevrons in `.caption2.weight(.bold)` (lines ~219,
     ~299: a visible change to footnote semibold); hand cards.
   - `MilestoneDetailView.swift` — 1 chevron (~271); hand cards (`card` fill, audit XC-3).
   - `PassportStampsView.swift`, `PassportStampRow.swift`, `PassportGaragePreview.swift` — chevrons
     already in the right style: swap to `DisclosureChevron()` (no visible change).
2. **Journeys** — done, carodo-ios `39eaa01` (Journey Detail: three chevrons, the vehicle's
   copper chevron to grey by the owner's call, the Feed switch to `.carodoCard(cornerRadius: 16)`)
   and `5ddcc4f` (Merge sheet cards, the month calendar's selection gap to `elevated`,
   NeedsLookSheet). `JourneyDetailContextSections`' strokes are buttons and a dashed suggestion,
   not cards. Original notes: **Journeys → Journey Detail**: `JourneyDetailSummarySections`, `JourneyDetailContextSections`
   (3 hand strokes), `JourneyContextSection`, `JourneyDetailElevationSection`,
   `JourneyProvincesSection`, `JourneyDetailView`; then `JourneyMergeSheet`, `ShareFieldsPanel`,
   `NeedsLookSheet`, the Day calendars.
3. **Garage sheets** — done, carodo-ios `dac3877`: five chevrons; no hand card (the `card`
   fills are fields, keys and chips). Original notes: `FuelEntrySheet`, `ExpenseEntrySheet`, `OdometerSheet`, `LogEntryParts`,
   `NumberKeypad` (keys are fills, not cards), `VehicleEditorView`, `VehicleActionsSheet`,
   `ArchiveVehicleSheet`, `FuelSection`, `OdometerSection`, `CarAudioRows`.
4. **Places and Map** — done, carodo-ios `e6b89fc` (PlaceEditorPanel to the card, PlacesView's
   List chevron to `.tertiary` as Settings, PlaceGroupSheet). PlaceCard's "All 4 visits ›" keeps
   its chevron: part of a copper link, not a row's disclosure. Original notes: `PlacesView`, `PlaceEditorPanel`, `PlaceCard`, `PlaceGroupSheet`.
5. **Feed** — done, carodo-ios `10adb8f` (FeedSwitchGroup to the card; the username field and
   the reaction chips are a field and buttons). Original notes: `FeedRow`, `FeedSwitchGroup`, `UsernameEntry`.
6. **Drive** — nothing to change: StartDrivePanel's "Change ›" is a copper link. Original notes: `StartDrivePanel`.
7. **DesignSystem components** — done, carodo-ios `cd5adef` (RadioCard on the card); the others' `card` fills are inside a card
   (a tooltip, a field, the trim track, emblem and artwork discs, chips). Original notes: that fill `card`: `AchievementEmblem`, `ElevationProfileChart`,
   `JourneyFeature`, `PendingDriveSheet`, `RadioCard`, `TrimBar`, `VehicleArtworkView`,
   `VehicleNameInput` — check each: many are fills inside a card, not cards.

## Traps found so far

- **`VehicleDetailView` seems unreachable**: a Garage card opens nothing, and no code pushes
  `AppRoute.vehicle(id)` (`App/AppDestination.swift` builds it). Check before converting
  `VehicleDetailView`; if it is dead, removing it is the owner's call.
- **AXe labels carry a non-breaking space** before units ("1.609 km"): a label copied as plain
  text does not match; use `axe describe-ui` and the frame, or `printf` the label with `\xc2\xa0`.
- **`task generate` picks up other sessions' new files** into `project.pbxproj`; stage it as HEAD
  plus your own lines (write the filtered file to the scratchpad and `git update-index
  --cacheinfo`).
- Settings is the exception above; leave its chevron.
