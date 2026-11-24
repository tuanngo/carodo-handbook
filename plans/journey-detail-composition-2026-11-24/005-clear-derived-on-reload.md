# Plan 005: Clear derived fields on reload / failed secondary reads

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift CarodoTests/Features/Journeys/JourneyDetailViewModelTests.swift docs/specs/journey-detail.md`

## Status

- **DONE** (2026-11-24): `clearAnalysisOutputs` on reload / failed track; weather, commute, provinces cleared on reload and on failed secondary returns; race + failed-reload tests assert empty pace.
- **Priority**: P1 · **Effort**: S · **Risk**: LOW · **Depends on**: 003, 004 · **Category**: bug
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

Unknown-is-not-zero: after trim/reload or failed secondary read, pace/elevation/weather/commute/provinces can keep the previous journey’s facts.

## Current state

- `reloadJourney` nils `routeAnalysis` but leaves `speedShares`, elevation*, `stops`.
- `loadWeather` / `loadCommute` / `loadProvinces` early-return without clearing prior values.
- Spec: sections without data hide; failed track → speed/elevation stay hidden.

## Scope

**In**: `JourneyDetailViewModel.swift`, tests, spec only if wording needs “cleared then refilled”.
**Out**: UI redesign; god split.

## Steps

1. Add `clearAnalysisOutputs()` used when invalidating analysis (reload, failed track): empty shares, nil elevation, empty chart, terrain unavailable, refreshStops empty.
2. Clear `weather` / `commute` / `provincesCrossed` at reload start or on failure returns.
3. Reset `passagesRead` on reload so Replay wait contract holds.
4. Green tests from 003.

## Done criteria

- [x] Failed reload never shows prior speedShares/elevation as facts
- [x] Weather/provinces hide when refresh fails after prior success
- [x] Tests + lint pass · README → DONE

## STOP conditions

- Clearing causes flicker that product rejects — report with video/sim note, don’t invent skeleton placeholders that look like facts.
