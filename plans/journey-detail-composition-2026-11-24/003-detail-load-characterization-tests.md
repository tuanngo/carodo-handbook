# Plan 003: Characterization tests for detail load races and clears

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift CarodoTests/Features/Journeys/JourneyDetailViewModelTests.swift`

## Status

- **Priority**: P1 · **Effort**: M · **Risk**: LOW · **Depends on**: none · **Category**: tests
- **Planned at**: commit `6c297b8`, 2026-11-24
- **Completed**: `JourneyDetailLoadCharacterizationTests` in carodo-ios (asserts today's holes; flip to `isEmpty` in 004+005)

## Why this matters

Passages card races are tested (`HeldPlaces`). Overlapping `load`/`reloadJourney`, failed reload leaving pace/elevation, and weather/provinces not clearing have **no** VM tests — plans 004–005 need failing (or xfail-documented) characterization first.

## Current state

- `load()` (~689+) — no generation token; many awaits then writes.
- `reloadJourney()` (~521–528) — nils `routeAnalysis`, does not clear `speedShares` / elevation / weather / `passagesRead`.
- Exemplar: `testAnOlderCardLoadNeverOverwritesANewerOne` + `HeldPlaces` in `JourneyDetailViewModelTests.swift`.

## Scope

**In**: `CarodoTests/Features/Journeys/JourneyDetailViewModelTests.swift` (+ small Held doubles in same file). Prefer **not** changing production yet except tiny hooks required for the test (if needed, STOP and do 004 first with test in same change).

**Out**: implementing generation/clear (004–005) unless tests cannot observe without them — then combine 003+004 in one commit and note it.

## Steps

1. Add a Held/`Counting` journey repository that can delay `detailTrack` (mirror HeldPlaces).
2. Test: start `load()`, hold track; call `reloadJourney()` (or second load path); release older — assert newer journey/analysis wins **or** document current wrong behavior with `XCTExpectFailure` / comment that 004 flips the assertion.
3. Test: successful load with speedShares → force failed track on reload → assert shares empty / section would hide (may fail today → 005).
4. Test: weather set → `loadWeather` early return path → weather cleared after 005 (characterize today).

Prefer writing tests that fail on current code only when 004/005 land in the same PR sequence; otherwise use explicit expected-failure markers so CI stays green until 004/005.

## Done criteria

- [ ] At least one race test and one clear/stale derived test exist
- [ ] Pattern matches HeldPlaces
- [ ] `task test` includes them; CI green (with documented expected-failure only if production not yet fixed)
- [ ] README → DONE

## STOP conditions

- Cannot inject delay without new protocol methods (ask before expanding JourneyRepository).
