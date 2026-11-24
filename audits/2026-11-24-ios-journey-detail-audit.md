# 2026-11-24 carodo-ios Journey Detail composition audit

Read-only then planned audit of Journey Detail (“many pieces assembled”: map + sheet +
sections + ViewModel load). Skills: improve (advisor) + swiftui-pro (performance /
composition). Planned against carodo-ios around `6c297b8` / `5713df9`.

**Implementation handoffs** (executor plans, not product specs) live under
[`plans/journey-detail-composition-2026-11-24/`](../plans/journey-detail-composition-2026-11-24/).
They must not live in `carodo-ios/` (workspace rule: handbook holds audits and plans; each
repo’s `docs/` is the shipped source of truth).

Not audited here: full accessibility pass, String Catalog content, Map tab, Feed, widget.

## Findings (vetted)

| # | Finding | Category | Impact | Effort | Status |
|---|---------|----------|--------|--------|--------|
| 1 | Sheet drag invalidates map + story every tick (`dragTranslation` on same body as `mapLayer`) | Perf | ~60 Hz `updateUIView`/`apply` | M | **Done** — plan 006 (`JourneySheetDrag` / ride + Equatable `apply` skip) |
| 2 | Reveal does not stop when sheet drag **starts** (only on settle) — against spec | Correctness | Copper line keeps animating under drag | S | **Done** — carodo-ios `5713df9` (plan 001) |
| 3 | `load` / `reloadJourney` have no generation token | Correctness | Older load can overwrite trim reload | M | Plan 004 (after 003) |
| 4 | Reload / failed secondary reads leave derived facts (pace, elevation, weather…) | Correctness | Unknown shown as known | S | Plan 005 |
| 5 | Timeline map points built via throwaway `JourneyRouteTimeline` View | Perf | Duplicate entry assembly on hot path | S | **Done** — carodo-ios `5713df9` (plan 002) |
| 6 | `detailTrack` can be read more than once per open | Perf | Spec: one shared track | M | **Done** — plan 007 (`openTrack` / `detailTrackForOpen`) |
| 7 | Missing characterization tests for load races / clears | Tests | 3–5 regress quietly | M | **Done** — `JourneyDetailLoadCharacterizationTests` (flip asserts in 004+005) |
| — | God VM/view split | Direction | Maintainability after 003–007 | L | **Done** — spike [`008-result.md`](../plans/journey-detail-composition-2026-11-24/008-result.md): loaders + hosts later; no rewrite now |

Rejected for now: one-type-per-file churn; callout `makeRoom` host cost (MED); standalone
`@concurrent` for `JourneyPassageLine.make` (fold into 007/008 if needed).

## Execution order

See [`plans/journey-detail-composition-2026-11-24/README.md`](../plans/journey-detail-composition-2026-11-24/README.md).

```
001, 002, 003 (done) → 004 → 005 → 006 → 007 → 008 (spike)
```

## God object (owner question)

**Yes, eventually — after 003–007.** Prefer extract loaders / observation surfaces; do not
big-bang rewrite `JourneyDetailView` in the same change as drag isolation. Spike = plan 008
([`008-result.md`](../plans/journey-detail-composition-2026-11-24/008-result.md): PR A loaders → B
MapHost → C StoryHost; veto rewrite of map coordinator / timeline / Replay).

## Related

- Spec: `carodo-ios/docs/specs/journey-detail.md` (Journey Reveal; Data and privacy — one track).
- Replay isolation precedent: carodo-ios `896edf3` (`ReplayArrivalWatcher`).
- Broader delta audit same day: [2026-11-24 ios delta audit](2026-11-24-ios-delta-audit.md).
