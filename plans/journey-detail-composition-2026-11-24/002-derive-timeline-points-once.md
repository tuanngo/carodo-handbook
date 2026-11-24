# Plan 002: Derive timeline map points once (not via throwaway View)

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/Views/Detail/JourneyDetailView.swift Carodo/Features/Journeys/Views/Detail/JourneyDetailSummarySections.swift CarodoTests/Features/Journeys/`

## Status

- **Priority**: P1 · **Effort**: S · **Risk**: LOW · **Depends on**: none · **Category**: perf
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

`JourneyDetailView.mapLayer` builds `JourneyRouteTimeline(…).journeyPoints` through a disposable View (~499). Story builds the same timeline again. Parent body (incl. sheet drag) pays entry assembly twice.

## Current state

- `JourneyDetailView.swift:499` — `JourneyRouteTimeline(model:onMerge:unit:).journeyPoints`
- `JourneyDetailSummarySections.swift:274` — `var journeyPoints` → `entries.compactMap(\.target)`
- `entries` (~312–382) is private instance logic on the View

## Commands

| Purpose | Command | Expected |
|---------|---------|----------|
| Format/lint | `xcrun swift-format …` on touched files | exit 0 |
| Tests | `task test -- -only-testing:CarodoTests/JourneyDetailViewModelTests` | 0 failures |

## Scope

**In**: `JourneyDetailSummarySections.swift`, `JourneyDetailView.swift`, tests only if a pure builder is unit-tested.
**Out**: drag isolation (006), VM load (003–005), tunnels array caching (optional follow-up in 006).

## Steps

### Step 1: Extract shared builder

Move entry/point derivation to a `fileprivate` / `nonisolated` helper used by both the View and call sites, e.g. static:

`JourneyRouteTimeline.journeyPoints(model:unit:) -> [JourneyPoint]`

Refactor `entries` so the View’s `body` and `journeyPoints` call the same function (no second algorithm).

### Step 2: Use it from `mapLayer`

Replace throwaway View construction with the static/helper call. Keep `.task(id: points.map { … })` for `loadPointCards`.

### Step 3: Format + test

Ensure map markers and timeline still share ids/order (same function → same points).

## Done criteria

- [ ] No `JourneyRouteTimeline(model:…)` constructed only to read `journeyPoints` in `JourneyDetailView`
- [ ] One code path builds points for map + story
- [ ] lint + relevant tests pass
- [ ] README → DONE

## STOP conditions

- Entries logic has side effects beyond derivation (should not).
- Need to change MapKit coordinator equality (006).

## Maintenance notes

- Future timeline fields must update the shared builder, not only the View.
