# Plan 006: Isolate sheet drag so it does not drive map `updateUIView`

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/Views/Detail/JourneyDetailView.swift Carodo/Features/Journeys/Views/Detail/JourneyDetailMapView.swift Carodo/Features/Journeys/Views/Detail/JourneyMapState.swift Carodo/Features/Journeys/Views/Detail/JourneyStorySheet.swift`

## Status

- **DONE** (2026-11-24): `JourneySheetDrag` + `JourneySheetRide` isolate drag observation; `JourneyMapState: Equatable` + skip equal `apply` in `updateUIView`. Device Instruments count still recommended.
- **Priority**: P1 · **Effort**: M · **Risk**: MED · **Depends on**: 001, 002 · **Category**: perf
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

`page` reads `dragTranslation` for controls height and rebuilds `mapLayer` every tick → `JourneyDetailMapView.updateUIView` → `apply` (~60 Hz). MKMapView is not recreated (ADR 0015), but coordinator work is. Same class of isolation as `ReplayArrivalWatcher`.

## Current state

- `JourneyDetailView.page` (~225–250): `visible` from drag; `mapLayer` sibling in same body.
- `JourneyDetailMapView.updateUIView` always calls `apply(state)`.
- `JourneyMapState` comment claims cheap compare; type is **not** `Equatable`.
- Exemplar: `ReplayView` + `ReplayArrivalWatcher`.

## Scope

**In**: Detail view composition, optionally `JourneyMapState: Equatable` + skip `apply` when equal, tunnels key caching.
**Out**: Reveal cancel (001 done), timeline builder (002 done), VM god split (008).

## Steps

1. Extract a child `View` (e.g. map host) whose inputs exclude `dragTranslation`; only resting viewport + model map fields.
2. Keep drag-driven `visible` on `mapControls` only (parent or controls host may observe drag).
3. Prefer `Equatable` state / early return in `updateUIView` if SwiftUI still re-calls representable.
4. Device check: drag sheet — Instruments or log count of `apply` with real changes should drop; framing after settle still correct; weather badge clearance still frames.

## Done criteria

- [x] Changing only `dragTranslation` does not change map host inputs (or `apply` no-ops without work)
- [x] Settle / recenter / route display still update map
- [x] lint + build; README → DONE

## STOP conditions

- Isolating breaks logo/legal layout margins or post-settle framing — revert structural split, report.
- Requires rewriting coordinator reveal display link — out of scope.
