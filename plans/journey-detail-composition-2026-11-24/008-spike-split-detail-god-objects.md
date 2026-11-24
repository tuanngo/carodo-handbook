# Plan 008: Spike — whether / how to split the detail god objects

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/Views/Detail/JourneyDetailView.swift Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift`

## Status

- **DONE** (2026-11-24): Spike note [`008-result.md`](008-result.md) — split eventually via loaders + Map/Story hosts; no production rewrite; veto list recorded.
- **Priority**: P3 · **Effort**: M (spike) · **Risk**: HIGH if implemented as rewrite · **Depends on**: 003–007 · **Category**: direction / tech-debt
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

`JourneyDetailView` ~1040 lines and `JourneyDetailViewModel` ~901 lines are the composition and load hubs. Splitting **before** race/clear/perf fixes multiplies merge pain. After 003–007, a thin façade + loaders becomes rational.

## Owner answer (recorded)

**Yes, split eventually — after 001–007.** Prefer extract loaders / observation surfaces, not a big-bang View rewrite in the same change as drag isolation.

## Spike deliverable (not a full rewrite)

Write a short design note (update this file or `plans/008-result.md`) answering:

1. Proposed types (e.g. `PassageLoading`, `WeatherLoading`, `RouteAnalysisLoading`) and who owns generation.
2. Which `@Observable` bags stay on the façade vs move.
3. Whether `JourneyDetailView` splits into MapHost / StoryHost / Chrome (align with 006).
4. Estimated PR sequence (2–4 PRs max) and what characterization tests must exist first.
5. Explicit **do not**: rewrite timeline UI, map coordinator, or Replay in the same spike.

## Done criteria

- [x] Spike note committed with recommended sequence and veto list
- [x] No production rewrite required to mark DONE
- [x] README → DONE (or BLOCKED with “owner deferred”)

## STOP conditions

- 003–007 not DONE — do not start rewrite work.
- Spike concludes “not worth splitting yet” — record REJECTED with reason; that is a valid outcome.
