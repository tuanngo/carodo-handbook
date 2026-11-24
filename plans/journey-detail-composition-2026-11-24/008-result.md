# 008 result — Journey Detail god-object split (spike)

**Date:** 2026-11-24  
**Against:** carodo-ios after plans 001–007 (`bd47273` and earlier on this series)  
**Sizes now (after PR A–C):** `JourneyDetailView` ~834 lines · `JourneyDetailMapHost` ~136 · `JourneyDetailStoryHost` ~169 · ViewModel still owns façade + loaders  

## Verdict

**Worth splitting eventually — not yet as a rewrite.** Prefer extracting **loaders** and **view hosts** behind the façade that already owns `loadGeneration` / `openTrack` / `JourneySheetDrag`. Do **not** big-bang rewrite the view or map coordinator.

Rejecting the split entirely would leave every future detail change in two hot files; rejecting a rewrite-now is correct.

## 1. Proposed types and who owns generation

Keep **`JourneyDetailViewModel` as the page façade** (composition root for repositories, generation, and what the view binds). Extract **file-private or `Detail/` loaders** that do not own `@Observable` state; they write back through the façade (or return values the façade applies after a generation check).

| Type | Responsibility | Generation |
|------|----------------|------------|
| `JourneyDetailViewModel` (façade) | `beginLoad` / `isCurrentLoad`, `openTrack`, `reloadJourney`, user actions (edit, merge, trim, vehicle) | **Owns** `loadGeneration` |
| `JourneyDetailRouteLoader` | Cache hit vs `detailTrack` → analysis, `tunnelGaps`, `trimmedAway`, `apply` / `clearAnalysisOutputs` | Receives `request`; guards via façade |
| `JourneyDetailPassageLoader` | `trip_passages` + layers + shared track for gap times; `passagesKnown` | Same |
| `JourneyDetailProvinceLoader` | Provinces from shared track + places | Same |
| `JourneyDetailWeatherLoader` | WeatherKit facts / end readings | Same |
| `JourneyDetailSecondaryLoader` | Details, vehicles, drive logs, commute, merge candidates, milestones, parts, narrative settle | Same |

Orchestration stays one `load(request:)` on the façade (order and `async let` fan-out unchanged). Loaders are move-out-of-file first; they are not new long-lived services.

Replay / Share / GPX keep calling the façade (and may still read `detailTrack` for their own purpose — 007).

## 2. What stays `@Observable` on the façade vs moves

**Stay on the façade** (story + map + chrome all read these today):

- Identity / editing: `journey`, `details`, `hasDetails`, context (`rider`, `vehicle*`, `isPending`)
- Map + pace: `mapContent` / `mapContentRevision`, `speedShares`, `elevation*`, `stops`, `points`, `passages`, `weather`, `provincesCrossed`
- Story extras: `narrative`, `commute`, `milestones`, `driveLogs`, `mergeCandidates`, `joinedParts`, `trimmedAway`, `pointCards`

**Stay `@ObservationIgnored` on the façade:** `loadGeneration`, `openTrack`, `routeAnalysis`, `tunnelGaps`, passage waiters, point-card load counters.

**Do not move to child `@Observable` bags in the first PRs.** A `MapModel` / `StoryModel` split would multiply observation edges and reintroduce the 006 class of bug unless every host’s inputs are audited. Revisit only if Instruments still shows whole-page invalidation after view-host extraction.

## 3. View split (align with 006)

006 already isolated drag (`JourneySheetDrag` + `JourneySheetRide`). Continue that grain:

| Host | Contains | Must not observe |
|------|----------|------------------|
| `JourneyDetailMapHost` | `mapLayer`, top fade, weather badge | `sheetDrag.translation` |
| `JourneyDetailStoryHost` | `JourneyStorySheet` + `story` sections | — (may bind drag) |
| `JourneyDetailChrome` | toolbar / date header / sheets / covers / confirmations | optional; keep thin |

`page`’s `ZStack` remains the compositor. Map controls content can stay wired through `JourneySheetRide` as now.

## 4. PR sequence (max 4) and tests first

Characterization / sharing tests **must stay green** before and after each PR (already from 003–005, 007):

- `JourneyDetailLoadCharacterizationTests` (failed reload clears; older generation dropped)
- `JourneyDetailTrackSharingTests` (one `detailTrack` per open)
- Existing passages / narrative / drive-log tests in `JourneyDetailViewModelTests`

| PR | Change | Proof |
|----|--------|-------|
| **A** | Move load helpers → `*Loader` types; façade API unchanged | `task test` JourneyDetail* green; no behaviour change |
| **B** | Extract `JourneyDetailMapHost` (006-safe inputs only) | Build; manual drag still does not thrash map (device / Instruments optional) |
| **C** | Extract `JourneyDetailStoryHost` (+ chrome if cheap) | Build; open detail Light/Dark smoke |
| **D** (optional) | Observation bags — only if A–C done and a measured invalidation problem remains | New characterization for observation scope; else **skip** |

Stop after C if the files are already navigable (~loaders out, hosts out).

## 5. Explicit do not (veto list)

- Rewrite `JourneyMapCoordinator` / reveal display link / MapKit overlay pipeline  
- Rewrite `JourneyRouteTimeline` / section UI layout  
- Rewrite Replay, Trim, or Share card flows in the same change  
- Drop or redesign `loadGeneration` / `openTrack` / clear-on-reload without extending the characterization tests  
- One PR that both splits observation bags and rewrites `JourneyDetailView`  
- “One type per file” churn for every section file (still rejected unless a host extraction needs it)

## Recommendation to owner

Schedule **PR A** when the next detail feature would otherwise touch `load(request:)` heavily; **B–C** when editing `page` / map chrome. No production code in this spike.

## Follow-through

**PR A (2026-11-24, `0f3582d`):** `JourneyDetailRouteLoader`, `PassageLoader`, `ProvinceLoader`, `WeatherLoader` — façade still owns generation / `openTrack`. Next detail pieces (provinces-in-trip, acceleration) extend `RouteLoader` / province outcome rather than growing the VM.

**PR B (`af33232`):** `JourneyDetailMapHost` — map layer, top fade, weather badge; inputs exclude `sheetDrag.translation` (006-safe).

**PR C (`490a518`):** `JourneyDetailStoryHost` — `JourneyStorySheet` + story sections; owns the drag binding. Chrome (toolbar / date header / covers) stays on `JourneyDetailView`. **Stop here** unless Instruments shows whole-page invalidation (PR D skipped for now). Device check still recommended: sheet drag must not thrash the map.

**Option A closed (owner, 2026-11-25):** after Foundation controlled baseline acceptance — no Option B chrome extract, no Option C observation bags, unless a real need or Instruments evidence appears. See [`008-foundation-delta.md`](008-foundation-delta.md).
