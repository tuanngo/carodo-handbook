# Plan 004: Guard `load` / `reloadJourney` with a generation token

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift CarodoTests/Features/Journeys/JourneyDetailViewModelTests.swift`

## Status

- **DONE** (2026-11-24): `loadGeneration` + guards after awaits; `reloadJourney` bumps before the fresh read and clears only once a journey exists; race test asserts older does not bump `mapContentRevision`.
- **Priority**: P1 · **Effort**: M · **Risk**: MED · **Depends on**: 003 · **Category**: bug
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

An older `load()` can finish after trim’s `reloadJourney()` and restore pre-trim analysis/weather/passages. List/Day VMs already use `generation` (`JourneysViewModel`).

## Current state

- `JourneyDetailViewModel.load()` — no generation checks after awaits.
- Exemplar: `JourneysViewModel` bumps `generation` and `guard generation == request` after each await.

## Scope

**In**: `JourneyDetailViewModel.swift`, tests from 003.
**Out**: god-object split (008); track dedupe (007) except generation must wrap its awaits.

## Steps

1. Add `@ObservationIgnored private var loadGeneration = UUID()` (or Int counter).
2. At start of `load` / `reloadJourney`, bump token; capture `let request = loadGeneration`.
3. After every `await` and before every state write, `guard loadGeneration == request, !Task.isCancelled else { return }`.
4. Reset `passagesRead` carefully on reload so `knownPassages` waits again (or document if deferred to 005).
5. Flip 003 race test to assert success.

## Done criteria

- [x] Overlapping load cannot overwrite newer reload (test green)
- [x] Progressive section reveal still works (manual / existing tests)
- [x] lint + JourneyDetailViewModelTests pass
- [x] README → DONE

## STOP conditions

- Cancelling progressive weather/passages breaks UX in a way that needs product call.
- `reloadJourney` early-return when journey missing leaves generation stuck — fix or report.
