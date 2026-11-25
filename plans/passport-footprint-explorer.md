# Passport Footprint redesign and the Footprint Explorer

Status: **Approved (owner, 2026-11-24): D1–D29 as recommended, glow B (D27). S0 drawn** (spec draft `drafts/footprint-explorer.md`, board `design/mockups/passport/footprint-explorer.png`); **S1 done** (carodo-ios `1ceb60b`); **S2 done** (`64e2cce`); **S3 done** (`7d08bc0`, glow revised in Addendum D, look kept by the owner); **S4 done** (`b2c7efd`, with D8; every period names its days, a fitted dates sheet with Apply, selection haptics, rolling figures); a review and polish pass in a later session; **S5 done** (`1b2a546`); next: the handoff below.

Outcome: Passport's "Your Footprint" becomes an editorial section: a heading, a large all-time map,
two figures under it. Tapping it opens a **Footprint Explorer**, a full-screen map presented from
the Passport with its own period filter, layers, map style and a compact summary. The Map tab
becomes the person's own map only: the Passport no longer switches tabs.

Keep three things apart below: **Today** (what the code does, with its file), **Proposed**, and
**Assumed** (not checked yet).

---

## 1. Audit: what the code does today

### 1.1 Passport → Your Footprint

| Piece | File | What it does |
|---|---|---|
| Card | `Carodo/Features/Passport/Views/PassportExplorationSection.swift` (`PassportExplorationCard`, 448 lines) | `carodoCard()` background, `PassportCardHeader` (symbol tile + title), segmented `Picker` over `PassportScope` (All time / This year / This month), map image, figures row. Places Visited is computed but hidden (`showsPlacesVisited = false`). |
| Map preview | same file, `PassportFootprintImage` | **A still image, not a live map:** `JourneyMapSnapshotService` (`MKMapSnapshotter`, footprint style, `MapVeil`), cached by line fingerprint + size + scale + appearance (Caches directory). 16:10, radius 16. The old image dims under a spinner until the new one is ready. |
| Figures | same file, `figureViews` | "38 km² Explored" (+ (i) popover) and "1,240 km Road driven" (All time) / "86 km New road" (year, month). Each figure is a button. |
| Taps | same file | Map → `appState.openMap(MapIntent(layer: .routes, scope:))`; area → `.footprint`; road → `.discovery`. The only three `MapIntent(` call sites in the app. |
| Model | `Carodo/Features/Passport/ViewModels/PassportViewModel.swift` (`loadExploration`, `refreshNewRoad`, `geometry`, `signature`) | On every scope change: reads places → `PrivateRegionRedaction.circles` → `journeyRepository.drivenRoutes(in: interval)` (decodes every route blob in the scope) → `@concurrent geometry` (gap-free parts, redaction, `FootprintGrid` cells, area, FNV fingerprint). The header's artwork (`signature`) is always all time: for a non-all-time scope it reads **every route a second time**. `newRoadM(in:)` is a separate aggregate, re-read on `AppState.newRoadsRevision`. |
| Page wiring | `Carodo/Features/Passport/Views/PassportView.swift` | `.task(id: "\(scope)-\(factsRevision)-\(loaded)")` runs `loadExploration`. |
| Domain | `Carodo/Core/Domain/Passport/PassportExploration.swift` | `PassportScope` (allTime / thisMonth / thisYear, local calendar, half-open, by drive **start**), `PassportGeometry` (gapFreeParts, segments, cells, area, fingerprint), `PassportVisits`. |
| Spec | `docs/specs/passport.md` §2 | Describes all of the above, including the Map-tab hand-off. |

### 1.2 Map tab

| Piece | File | What it does |
|---|---|---|
| Screen | `Carodo/Features/Map/Views/MapAtlasView.swift` (943 lines) | Owns the camera commands, the viewport (`settle` → `AtlasViewport`), the layer request (`layerRequest` → `model.showLayer`), the legend, Layers button + popover, style button, recenter/follow modes, user location, compass, place cards/sheets/editor, status line, Auto Mode button, the drive session's live line, the **Passport focus** (`intentHandling`, `MapFocusChip`, `cameraBeforeFocus`, `closeFocus`), take-down/reveal when off screen. |
| Model | `Carodo/Features/Map/ViewModels/MapAtlasViewModel.swift` (651 lines) | `Style` (Standard / Hybrid / Satellite, saved in `carodo.mapStyle`), `visualization` (saved in `carodo.mapVisualization`), `showsPlaces`, the journal `HistoryAtlas` (unredacted, passengers included), **and a second `focusAtlas`** for a `MapIntent`: `apply(_ history:)` reads places + `drivenRoutes(in:)`, redacts with `PassportGeometry.segments`, splits into pieces (`pieceID`), **rebuilds `focusAtlas` from scratch** (`replace([])` then `replace(lines)`), and frames on `bounds(of:startingIn:)`. |
| MapKit view | `Carodo/Features/Map/Views/AtlasMapView.swift` (966 lines) | `UIViewRepresentable` over `MKMapView` (ADR 0015): `AtlasMapState` (history layer + token, look, live line, accuracy, points, inset), `AtlasMapConfiguration` (style, 3D, dark, mutesLight), `AtlasCameraCommand`, `AtlasOverlaySync` (overlays replaced by group and token, so a camera move never re-adds history), place selection/editing callbacks with no-op defaults. **Already reusable:** nothing in it depends on the drive session or the Map tab's model, except `MapAtlasViewModel.Style` as a type. |
| Overlays | `Carodo/Features/Map/Views/AtlasOverlays.swift` | One `MKMultiPolyline` per class (Discovery), per kind (routes), one `MKMultiPolygon` + fog (Footprint). |
| History engine | `Carodo/Core/Atlas/HistoryAtlas.swift` (actor) | Holds display routes, answers `layer(mode, in: viewport, newSince:, footprintDetail:)` with a small cache keyed by mode, viewport, revision. Per-entry thinned lines and footprint cells are cached; Discovery's `RouteHeatIndex` is built once per atlas and updated by journey. **No date filter:** a period is expressed only by which routes are put into the atlas. |
| Layers | `Carodo/Core/Atlas/HistoryAtlas.swift` (`MapVisualizationMode`), `Carodo/Features/Map/Views/MapLayersPicker.swift` | **Routes**, **Discovery** (roads by first driven + how often: New / Explored / Familiar; always on Apple's dark muted map), **Footprint** (≈300 m squares under a fog). The brief's "Frequency" and "Explored Roads" are assumed to mean Discovery and Footprint (decision D1). |
| Hand-off | `Carodo/App/MapIntent.swift`, `AppState.openMap` / `mapIntent` | Switches tab and hands the Map a transient focus; the person's saved layer is never written. |
| Decision | `docs/decisions/0015-the-map-tab-draws-on-mkmapview.md` | Big history maps are `MKMapView`; **each screen owns its own map view** and they share `DesignSystem/Map`; "`MapIntent` carries only the Passport's view of history". |
| Rules | `docs/design-system.md#map-rules--learned-the-hard-way` | A map nobody sees is taken down; no live map where a still image does. |

Other full-screen precedents: `JourneyDetailView` and `ReplayView` use `.fullScreenCover(item:)`.

### 1.3 Queries and figures

- `JourneyRepository.drivenRoutes(in:)` (`GRDBJourneyRepository.swift:243`): driven, in journal,
  `route IS NOT NULL`, `started_at` in `[start, end)`, decodes every blob in range.
- `newRoadM(matching:)` (`GRDBJourneyRepository+NewRoads.swift`): `TOTAL(trip_new_roads.new_road_m)`
  over the drives in range; **nil while any drive in range waits for its count**. Each drive's
  `new_road_m` is road new *to the whole journal at that drive*, so the sum over a range is
  "road first driven in this range"; over all time it equals every distinct road driven.
- Explored area: `PassportGeometry.area(of: cells(of: redactedLines))`, the squares the redacted
  lines of drives started in range cross. It is "area covered in the range", not "area first
  explored in the range".
- Distance: `JourneyRepository.summary(in:)` exists (GPS distance, P2).

### 1.4 Answers to the brief's questions

1. **Reuse the Map view?** Not `MapAtlasView`: two thirds of it is the drive session, location,
   follow modes, places and Auto Mode, none of which belongs in the Explorer. **`AtlasMapView` +
   `AtlasOverlaySync` + `AtlasOverlays` + `HistoryAtlas` are already the shared renderer** and need
   no fork. What sits in `MapAtlasView` and both screens need (legend, layers button, style button,
   viewport settling, the dark/muted rule) gets extracted into small shared views/functions.
2. **The preview** is a cached `MKMapSnapshotter` image. A bigger editorial version costs one new
   snapshot per size and appearance, then hits the cache. It stays an image: a live `MKMapView`
   in a scrolling page breaks the design-system map rules.
3. **Time filters across layers and stats?** Partly. Routes and Footprint follow a period only by
   rebuilding an atlas with that period's routes. Discovery under a focus reads the **whole**
   journal, colours the period's first-driven roads New, and frames on the period. Explored area
   follows the period; the road figure becomes "New road" under a bounded period. Nothing supports
   a custom range in the UI, though every query takes a `DateInterval`.
4. **Explored km² and Road driven km**: see 1.3. They answer different questions under a filter
   (covered vs. first driven), which is decision D2.
5. **Camera fitting** today: Passport snapshot uses `RouteFraming.rect(forLines:minimumSpanM:)`
   (all lines, at least 2 km, none dropped); Map focus fits `AtlasRect` bounds.
6. **Presentation**: `.fullScreenCover` from `PassportView` (precedent: Journey Detail, Replay).
7. **Shared vs. independent state**: see section 3.4.

---

## 2. Gap analysis

| Target | Today | Gap |
|---|---|---|
| Editorial section, heading, no nested card | `carodoCard()` + symbol tile header | Restyle section; drop card background and tile icon |
| Large full-width all-time preview | 16:10 snapshot inside card padding | Bigger snapshot, page gutters, always all time |
| No segmented control on Passport | `PassportScope` picker | Remove; Passport always all time |
| Figures under the map | Present, as chevron buttons | Keep figures, quieter; taps open the Explorer |
| Tap opens Footprint Explorer | Tap switches to Map tab with a focus | New full-screen screen; retire `MapIntent` |
| Full-screen map, Close / Layers / Style | Map tab has Layers + style; no Close | New chrome, reusing extracted controls |
| Month / Year / All + custom range | `PassportScope` has month/year/all; no custom | Add a custom range and its picker |
| Reuse Routes / Discovery / Footprint | Done by the Map focus with a rebuilt atlas | Atlas-level date filter so a period change rebuilds nothing |
| Compact stats for the range | Passport has area + road; distance in `summary(in:)` | New summary strip, one source for area and squares |
| Fit and reset-to-footprint | Map has "fit routes" for focus | Fit per range plus a reset button |
| Light / dark | Map has `mapIsDark` rule inside the view | Extract the rule so both screens agree |
| Independent from Map tab | Focus lives in Map tab's model | Move it out into the Explorer's own model |

---

## 3. Recommended architecture

### 3.1 One renderer, two screens (ADR 0015 already says this)

The Explorer owns **its own `AtlasMapView` instance** (ADR 0015: "each screen owns its own map
view"), fed by **its own `HistoryAtlas`** holding the redacted, driven-only lines. No second map
implementation: same representable, same overlay sync, same overlays, same atlas type, same
layers picker.

### 3.2 The Explorer's pipeline (moved, not new)

`MapAtlasViewModel.apply(_ history:)` / `redactedRoutes` / `pieceID` / `bounds(of:startingIn:)` are
exactly the Explorer's data pipeline. They move into a new
`Features/Passport/ViewModels/FootprintExplorerModel.swift` (`@Observable`), and the Map tab's focus
is deleted afterwards (slice 6).

**Change that matters for speed:** today a period change rebuilds the focus atlas from scratch,
re-reads and re-redacts the routes, and rebuilds Discovery's heat index. Proposed:

- On open (and on `journalRevision` change while open), read places + `drivenRoutes(in: nil)` once,
  redact off the main actor, fill the Explorer's atlas **with the whole journal**.
- Add an optional `interval: DateInterval?` to `HistoryAtlas.layer(...)` (part of the cache key) and
  `bounds(startingIn:)`: Routes and Footprint keep only entries whose `startedAt` is in range
  (their thinned lines and cells are already cached per entry); Discovery keeps today's rule
  (whole journal, `newSince` = range start), so its heat index is built **once per open**.
- Add `exploredCells(startingIn:)` / area to the atlas, so **the squares drawn and the km² shown
  are the same set** (today the Passport computes them separately with the same rule).

A period change then becomes a cache lookup plus an overlay swap: no database read, no decode, no
redaction. **This is a hypothesis to measure** (section 4, slice 1), not a claim.

### 3.3 Shared pieces extracted from `MapAtlasView` (no behaviour change)

- `DiscoveryLegend` (today `legend`, `legendClasses`, `legendAccessibility`).
- `MapLayersButton` (today `layersButton` + the popover around `MapLayersPicker`), with the places
  switch optional (the Explorer has none).
- `MapStyleButton` (the Standard → Hybrid → Satellite cycle).
- `AtlasViewport.settled(camera:rect:previous:)` (today `settle`'s tilt clipping).
- `AtlasHistoryLook.isDark(style:visualization:colorScheme:)` and the `mutesLight` rule (today
  `mapIsDark`, `onDarkMap`), so Discovery is dark on both screens.
- `MapAtlasViewModel.Style` moves to `DesignSystem/Map` (it is a map type, not Map-tab state).

### 3.4 State: shared vs. independent

| Shared (read-only or global) | Independent (Explorer's own, discarded on close) |
|---|---|
| `JourneyRepository`, `PlaceRepository`, `AppState.journalRevision` / `newRoadsRevision` | Its `HistoryAtlas` instance and layer cache |
| `JourneyMapSnapshotService` cache (preview image, also the cover's placeholder) | Period, layer, style, camera, fitted bounds |
| `PrivateRegionRedaction`, `PassportGeometry`, `FootprintGrid`, `RouteFraming` | Summary figures for the period |
| `DesignSystem/Map` (route style, look), `MapTuning` | Nothing written to UserDefaults (decision D7) |

The Map tab's saved style/layer keys are never read or written by the Explorer. Its unredacted
journal atlas is never shared with the Explorer: the Explorer must only ever hold redacted lines.

### 3.5 Presentation

`.fullScreenCover(item:)` on `PassportView`, with iOS 26's zoom transition
(`.matchedTransitionSource` on the preview, `.navigationTransition(.zoom)` on the cover): the
preview grows into the Explorer. While MapKit draws its first frame the Explorer shows the cached
snapshot under the map (the Map tab's `historyVisible` reveal, reused). A cover hides the floating
bar by itself. On close the `MKMapView` is taken down (`removeAll`), and the model and its atlas
are freed.

### 3.6 Periods

`PassportScope` stays the type and gains `case custom(DateInterval)` (local calendar days, start of
the first day to the start of the day after the last, half-open, by drive start: the same rule as
today). It loses its `String` raw value (used only in a `.task` id). Bottom bar:
`Month · Year · All time · 📅`. Month and Year mean the current ones (the Passport spec's
"no month browsing" stands); the calendar button opens a sheet with two `DatePicker`s (from, to),
bounded by the first drive and today, which covers any past month or year (decision D4).

### 3.7 Camera

- **Fit:** the period's redacted lines' bounds, at least 2 km across (the preview's rule), padded
  for the top controls and the bottom bar (`AtlasMapState.bottomInset` + edge padding). Far-apart
  drives are all kept (Passport spec: "none is dropped"); a one-off far trip widens the frame.
- **On a period change:** refit.
- **Reset:** a "Fit" button (the system's `arrow.up.left.and.arrow.down.right` or similar) shows
  once the person has moved the camera, and refits.
- **Across 180°:** `AtlasRect` already counts a viewport across the 180th meridian
  (`AtlasGrid.swift`); whether *bounds of lines* that straddle it frame the short way is not
  checked. S3 adds a test with drives on both sides.
- Cluster-aware framing ("frame the main area, the far trip off screen") is **not** in this plan.

### 3.8 Privacy and offline

No network beyond what MapKit tiles already need; no geocoding; no place markers (a Home marker
would undo the redaction); no user-location dot; private places cut as today; if places cannot be
read, the Explorer draws nothing and says so (today's focus rule).

---

## 4. Phased plan (each slice one reviewable commit)

**S0 — Spec, ADR, mockup (docs only).** Done as a draft (2026-11-24): the spec lives in `drafts/footprint-explorer.md` until the first code (AGENT_WORKFLOW, Spec), and the carodo-ios edits below land with S1/S3. `docs/specs/passport.md` §2 rewritten for the editorial
section; new `docs/specs/footprint-explorer.md`; `docs/specs/navigation.md` drops the "From your
Passport" chip; ADR 0015 edited in place (pre-release): the Explorer is the third `MKMapView`
screen, `MapIntent` goes. Mockup in `design/mockups/passport/` (Light, Dark, xxxLarge, Vietnamese).
*Accept:* owner approves spec and mockup.

**S1 — Date filter in `HistoryAtlas`.** `layer(..., interval:)`, `bounds(startingIn:)`,
`exploredArea(startingIn:)`. *Tests:* routes and footprint filtered at both edges of the interval
(start inclusive, end exclusive); distinct cache entries per interval; area equals
`PassportGeometry.area` for the same lines (regression); Discovery unchanged with an interval.
*Measure:* an opt-in test in `CarodoTests/Performance` with the sample journal: period change
today (rebuild focus atlas) vs. filtered query, same build, numbers in the report.
Map tab untouched (`interval` nil).
*Done 2026-11-24 (`1ceb60b`):* 6 tests; the Map's focus now asks the atlas for its bounds (the copy in `MapAtlasViewModel` removed). Debug, simulator, 2,000 drives: this month 5 ms filtered vs 9 ms rebuilt, this year 34 vs 80 ms, three years 68 vs 227 ms. One period's squares are kept at a time.

**S2 — Extract shared map controls from `MapAtlasView`.** Section 3.3, no behaviour change.
*Owner, 2026-11-24:* the Explorer lives in **`Features/Map`** (`FootprintExplorerView`,
`FootprintExplorerModel`), beside `AtlasMapView`: a feature never uses another feature's views,
and the Passport opens it through `AppDestination` / `MainTabView` (cross-feature navigation is
wired in `App/`). This replaces "`Features/Passport/ViewModels/`" in section 3 and S3.
*Done 2026-11-24:* `DiscoveryLegend`, `MapLayersButton` (own file; the places switch stays, the
Explorer uses it for Visited Places, D15), `AtlasViewport.settled` (tested), `AtlasMapStyle`
(lifted out of `MapAtlasViewModel`, kept in `Features/Map` since both screens are there). Not
extracted: the `mapIsDark` rule, because the Explorer is always dark (D13) and shares no rule with the
Map tab. Map tab screenshots before and after identical (Routes, Discovery, Footprint; Light, Dark).
*Accept:* `task test`, `task warnings`, `task lint` pass; Map tab screenshots (Routes, Discovery,
Footprint; Light, Dark) identical before and after.

**S3 — Footprint Explorer, All time.** `FootprintExplorerModel` + `FootprintExplorerView`
(`Features/Passport/Views/`), cover + zoom transition from today's Passport card (all three taps go
to the Explorer on their layer). Close, Layers, Style, Fit/Reset. Reload on `journalRevision`.
*Tests:* model on fakes: redacted lines only; places unreadable → `.failed`, nothing drawn; a
superseded load never fills the atlas; deinit frees the atlas. *Accept:* screenshots in all three
layers, Light, Dark, xxxLarge, Vietnamese; Map tab unaffected.

**S4 — Periods and summary.** Bottom bar (Month / Year / All time / custom), custom range sheet,
summary strip (decision D5), refit on change, empty period message. *Tests:* `PassportScope.custom`
intervals across month/year/DST edges; summary figures equal the Passport's for All time; road
figure hidden while a drive waits for its count. *Accept:* fast switching never shows the previous
period's figures as the new one's (dimmed while loading, as the preview does today).

**S5 — Passport editorial section.** No card background, plain heading "Your Footprint", larger
snapshot in the page gutters (aspect per mockup), two figures under it, no picker.
`PassportViewModel` drops `scope`: exploration is always all time and the header artwork shares
that one read (removes the second `drivenRoutes(in: nil)`). *Tests:* existing Passport tests
adjusted; one read per load. *Accept:* screenshots; Passport figures equal S4's All time summary.

**S6 — Retire the Map tab's Passport focus.** Delete `MapIntent`, `AppState.mapIntent/openMap`,
`MapFocusChip`, `focusAtlas`, `Focus`, `focus.*` strings and focus legend variants that moved to
the Explorer; update docs. *Accept:* Map tab tests pass, no dead strings (`LocalizationTests`),
`ArchitectureTests` pass.

Dependencies: S0 → S1 → S2 → S3 → S4; S5 after S3 (needs a destination); S6 last.
Device checks after S4: memory with the Explorer open over a long journal; first-frame time of the
cover; period switching on the owner's real history; under 1 % CPU at rest.

---

## 5. Decisions for the owner (each with a recommendation)

| # | Decision | Recommendation |
|---|---|---|
| D1 | The brief's "Frequency" / "Explored Roads": rename layers, or keep Routes / Discovery / Footprint? | Keep today's names; the Explorer uses the same picker. |
| D2 | Road figure under a bounded period: "New road" (first driven in the period, stored) or "Road driven" (all distinct roads driven in the period, not stored; needs a heat walk per period)? | Keep today's: All time "Road driven", other periods "New road". It matches Discovery's Copper. |
| D3 | Discovery under a period: today's (every road, the period's first-driven ones New) or only roads driven in the period? | Today's; the other needs per-run drive membership in `RouteHeat` (not checked). |
| D4 | Month / Year: current only plus custom range, or browsable ‹ › months and years? | Current only + custom range (keeps "no month browsing in the Passport"). |
| D5 | Explorer summary figures | Three: GPS distance, Explored km², New road / Road driven. Drive count in the VoiceOver label only. |
| D6 | Passport taps | Map → Explorer on Routes; area → Footprint; road → Discovery. |
| D7 | Remember Explorer layer / style / period between opens? | No: opens on All time, Routes, Standard. No new UserDefaults keys. |
| D8 | A drive starts (Auto Mode) while the Explorer is open | Close the Explorer so the recording panel shows. |
| D9 | Remove the Map tab's "From your Passport" focus | Yes, in S6. |
| D10 | Preview: still snapshot, page gutters, aspect | Snapshot; in gutters; 4:3 (final from mockup). |
| D11 | Places markers / my location in the Explorer | Neither. |
| D12 | Where the Explorer's spec lives | Its own `docs/specs/footprint-explorer.md`. |

## 6. Risks

- **Semantics:** explored area (covered in range) and new road (first driven in range) answer
  different questions under a filter; the captions must say which (D2).
- **Memory:** two atlases (Map tab's + Explorer's) hold every display route while the Explorer is
  open. Measure on device with the owner's journal; the Explorer's is freed on close.
- **Drive flow under a cover:** `DriveFlow` panels and sheets sit on `MainTabView`; a cover from
  the Passport may hide or fight them (D8). Assumed, not checked: how `DriveFlow` presents its
  finish summary while a cover is up.
- **Transition seam:** the snapshot carries `MapVeil` (faded off-route), the live map does not; the
  zoom transition may jump. Option: fade the snapshot out over the live map's first frame.
- **Map tab regression** in S2/S6: guarded by screenshots and the existing tests.
- **Time zones:** periods are the device's local calendar by drive start (today's rule); a drive
  recorded in another zone near midnight may fall in the neighbouring day of a custom range.
- **Dynamic Type xxxLarge / Vietnamese:** the bottom bar and summary must wrap (`ViewThatFits`), never cut.
- **Assumed, not checked:** `HistoryAtlas.footprint` can union per-entry cells for a subset
  cheaply; `RouteHeatIndex` cannot filter runs by drive.

---

# Addendum A (2026-11-24): dark editorial map, Visited Places, Journey Discoveries

Owner's follow-up after the first review: audit only, no code, spec or ADR change. Sections A1–A3
are findings; A4 revisits D1–D12; A5 is the consolidated decision table. The conversation summary
is in Vietnamese; this document stays English.

## A1. Dark editorial map and Copper glow

### Reuse (exists today)

- **A dark map whatever the system appearance is already shipped:** the Map tab's Discovery layer
  is always on Apple's dark muted map, in Light too (owner, 2026-11-19). Mechanism:
  `.environment(\.colorScheme, .dark)` on `AtlasMapView` (MapKit draws its dark tiles from the
  view's traits; `emphasisStyle` has no dark of its own), `CarodoMapLook.standard(isDark:...)`
  gives `.muted`, and the controls over the map take the same forced scheme
  (`MapAtlasView.swift` around lines 283 and 297, `mapIsDark`).
- **The snapshot takes an appearance per request:** `JourneyMapSnapshotService.Request(dark:)` →
  `MapSnapshotRequest.isDark` (snapshot traits), cached per appearance. A forced-dark preview is one
  image for both system appearances (half the cache entries).
- **Lines on a dark map have a recipe:** `CarodoRouteStyle.casing(isDark:)` (Charcoal 70 % under
  Copper on a muted dark map), the history casing, `atlasThinning` far out, and the imagery casing.
- **Layer compatibility:** Discovery is already dark-only. Footprint has a dark fog
  (`footprintFogDark`, Charcoal 60 %) and a dark square wash (`footprintFillDark`). Routes has a
  dark casing. All three draw correctly on a forced-dark map today.

### Constraints found (owner decisions on record)

- `docs/design-system.md` (Principles): "No accent picker, no neon, **no heavy glow**."
- `docs/design-system.md` (Route line colours, Discovery): **owner, 2026-11-15, on the iPhone:
  a glow on New read as a thick band, and a blurred one weighed the map down zoomed out**, so New
  is solid. Any glow is a revisit of that call and needs the owner's approval and a design-system
  amendment.
- Discovery's three classes are colour-coded; a glow on Plum or on New would blur the legend's
  distinctions. Footprint draws squares, not lines: a glow has no meaning there.

### Feasibility of a subtle Copper glow

| Approach | Live map (`MKMapView`) | Snapshot (Core Graphics) | Verdict |
|---|---|---|---|
| **Halo strokes**: one extra wide, low-alpha Copper stroke under the casing (e.g. +5 pt at 15–25 %) | One more `StyledMultiPolyline` in the routes group (`AtlasOverlays.lineGroups`); no custom renderer; thins far out like the others | One more `path.stroke()` before the casing in `JourneyMapSnapshotService.draw` | **Feasible, same recipe in both.** Cost: one more full-history stroke pass per tile (assumed roughly +30–50 % of the routes layer's draw time: to measure) |
| **Blur** (`CGContext.setShadow`) | Needs a custom `MKOverlayPathRenderer` subclass: blur per tile at every zoom, visible seams at tile edges, expensive on thousands of lines | Cheap (drawn once, cached) | Not on the live map; would make the preview and the Explorer differ |
| `blendMode = .plusLighter` on the halo so busy roads brighten | Overlaps accumulate only **across** overlays; inside one `MKMultiPolyline` the path strokes once, so no frequency effect | Same | Not worth it; frequency is Discovery's job |

**Recommendation:** halo strokes only, **Routes layer and the Passport preview only**, defined
once in `DesignSystem/Map` (e.g. a `CarodoRouteStyle` history-glow token) and read by both
`AtlasOverlays` and the snapshot so the preview and the Explorer look the same. Discovery and
Footprint unchanged. Chosen on the iPhone between two intensities.

### Shared treatment, preview vs. live

The preview adds `MapVeil` (the map faded to the card's ground away from the lines) and, in Light,
desaturation. On a forced-dark map the desaturation step disappears (it runs only for Light), and
the veil fades into Charcoal: closer to the live map than today. The remaining seam is the veil
itself (the live map is not faded). Options: keep the veil (editorial, a picture) and cross-fade
on the zoom transition, or drop it on the preview. To decide on the mockup (D26).

### Technical risks

- **Forcing dark inside a cover:** `.preferredColorScheme(.dark)` on presented content can change
  the whole window's appearance (the Passport behind it). Use `.environment(\.colorScheme, .dark)`
  on the cover's content (as the Map tab does) and check the status bar style. Assumed, not checked.
- **GPU cost** of the halo on long histories: measure with the existing `Map history overlays`
  signpost and the iPhone's Instruments run, before and after, same journal.
- **Contrast:** the Explorer's controls, period bar and summary use the Dark palette in both
  appearances; xxxLarge text and Vietnamese still to check.

## A2. Visited Places layer

### What exists (reuse)

| Data | Where | Facts relevant here |
|---|---|---|
| Saved places | `Place` (`Core/Domain/Places/Place.swift`), `PlaceRepository.places()` | Role Home / Work / School / Family **private by default**; Other public; `isPrivate` can be turned off by the person; private radius ≥ 100 m; the hidden centre is offset (`hideOffsetNorthM/EastM`) |
| Detected places | `PlaceDetection`, `PlaceRepository.detectedPlaces()`; `docs/specs/places.md#detected-places` | **Cars only**; made from a recorded start or end, a stop ≥ 15 min, or a stop ≥ 8 min next to a memorable POI; never private; 25–100 m; merged within 120 m; named by the person or by Apple's POI (asked once, kept a week at most), else unnamed |
| Visits | `PlaceVisitLog`, `PlaceMatch` | A visit is **a drive that ended** in the place (smallest containing place); mid-route stops are **not** visits. Derived on read from `DriveFact`s, so filterable by period |
| Regular places | `RegularPlaces`, `RegularPlacesPage` | ≥ 3 visits, top 10; `isHidden` = private, or inside a private place (`Place.isPrivate(latitude:longitude:in:)`): its tile shows no map |
| Stop position | `Core/Domain/Journey/StopPosition.swift` | The quality of a stop's position (still, creeping, scattered, sparse) for Journey Detail. **Not a place and not a visit: not used here** |
| Markers, clustering, cards | `AtlasPointMarkers`, `AtlasAnnotationSync`, `PlaceCard`, `PlaceGroupSheet`; `AtlasMapState.points`, `onSelectPlace`, `onOpenGroup` | Detected places cluster far out (`MKClusterAnnotation`); a card per place; a group's list. Reusable through `AtlasMapView` as is |
| Detail | `AppRoute.placeVisitsID` → `PlaceVisitsPage` / `PlaceVisitsView` | The visits page (arrivals by month, stays, Edit) |

### Exposure analysis

- **Redaction cuts routes, not markers.** The Map tab shows every place, Home included: it is
  the person's own map. The Passport is treated as screenshotted (its spec), and the Explorer
  opens from it, so it follows the Passport's rule.
- **A public place just outside a private circle reveals it.** The private circle is offset from
  the real centre to blur it; a café 150 m from home with 40 visits points at home. Detection
  never makes a place *inside* a private circle, but makes them right outside it, and a place
  made before the person marked home private can sit inside.
- **Roles leak even when not private:** the person can switch Home's private flag off; Home on a
  shareable screenshot still exposes it.
- **Unnamed detected places** are "where the car stood": a friend's house, a relative's home not
  set as Family. Their only label is the area name.

### Proposed safety rule (for the owner's approval)

A place appears in the Explorer's Visited Places only when **all** hold:

1. Live (not dismissed, not suggested).
2. At least one visit **in the period** by a drive the person drove (`rider = driver`).
3. **No sensitive role** (Home, Work, School, Family), whatever its private flag.
4. **Not private**, and its centre **not inside any private circle** (`Place.isPrivate(latitude:longitude:in:)`).
5. **Not near a private circle:** its circle at least *M* metres beyond every private circle's
   edge (proposal *M* = 500 m; decision D16).
6. **Named:** the person's name, or Apple's POI name (from the cache). Unnamed stands are left
   out (D17).
7. If the places cannot be read, no marker at all (never unfiltered).

Off by default, a switch under the layers (as the Map tab's Places switch); clustering and cards
reused. A card's "visits" opens `PlaceVisitsView`, which needs a `NavigationStack` inside the
cover (the Passport's stack is behind it).

### Missing

- A pure `VisitedPlacesFilter` (rules above) with tests on both sides of *M* and each role.
- Period-scoped visit counts per place (pure, from `DriveFact` + `PlaceMatch`: no new query).
- A `NavigationStack` in the cover for the visits page.

## A3. Journey Discoveries: provinces, toll stations, tunnels

### What exists

| Metric | Data | Pipeline | Offline | Reliability |
|---|---|---|---|---|
| **Provinces reached** (where drives ended) | `DriveFact` end coordinates + bundled `vn-provinces.json` (`BoundaryIndex`, `ProvinceBoundaries`) | `PassportAnalysis.endRegion`, used by the new-province highlight and the Provinces medal (`BadgeLedger.countedDrives`) | Yes, on device | Good inside Vietnam; a point within 100 m of two provinces is left unknown; abroad not counted (no layer) |
| **Provinces crossed** (along the route) | Raw tracks (`trip_tracks`) + gaps | `RouteProvinceSource` / `ProvinceBisection` for Journey Detail, per journey, **not stored**; abroad asks Apple (cached a week) | Inside Vietnam yes; abroad needs network | Good, but a period figure would decode **every raw track** in range: too slow for a filter |
| **Toll stations** | `trip_passages` (kind `toll`, `feature_id`, `at`, `way_through`), `vn-tolls.json` (288 named stations, booths as points) | `RoadMatch` / `PassageAnalysis`, after-drive enrichment `road_match`, on device | Yes | Built 2026-11-23/24; **device check pending (PV-47)** |
| **Tunnels** | `trip_passages` (kind `tunnel`, `length_m`), `vn-tunnels.json` (50 tubes, ≥ 300 m) | same | Yes | same; one feature per **tube** |
| Counts | `TripStores.passageCounts(kind:from:to:)` → `(passages, features)` | One `COUNT` / `COUNT(DISTINCT feature_id)` on `(kind, at)` | Yes | **Not used by any screen yet** |

### Unique vs. total

- Tolls: `features` = distinct stations, `passages` = every passing. Both available today.
- Tunnels: `features` counts **tubes**; a twin-bore tunnel driven both ways is two. Unique
  *tunnels* need grouping, e.g. by the layer's name (`GeoFeature.Names`; to verify that twin tubes
  share a name) (D19).
- Provinces reached: unique count and drives per province from `DriveFact`s, in memory.

### Period filtering

- Provinces reached: yes, by drive start, like every other figure.
- Passages: the query filters by **passage time** (`at`), not by drive start: a drive starting
  23:50 on 31 Dec and passing a toll at 00:20 is counted in different years by different figures
  (D20; fix by joining on `t.started_at`).

### Gaps in `passageCounts` (to fix before any screen reads it)

1. **No driver filter:** it filters deleted, trashed and child trips but not
   `rider = 'driver'` / `confirm_by IS NULL` (`GRDBJourneyRepository.driving`), so passenger rides
   and unconfirmed Auto Mode drives count.
2. **Unknown is not zero:** drives whose `road_match` has not run (it runs only while the app is
   on screen) or failed are silently missing; the figure must hide while any drive in range is
   pending, as `newRoadM` returns nil.
3. **Vietnam only:** abroad nothing is matched; the label must not claim "every toll".
4. Feature ids follow the layer build (TD-97): fine for counts, matched again on rebuild.

### Focusing the map on a metric

- **Tolls / tunnels:** feature geometry is in the bundled layers (`RoadLayers`, `NearRouteIndex`),
  so the passed features can be drawn offline (toll points as markers, tunnel lines). Needs a new
  read: distinct `feature_id`s passed in range (small query) and markers in the design system
  (`docs/design-system.md#map-markers--one-source`: a new marker kind there, never drawn by hand).
- **Provinces:** drawing province polygons is **blocked** by the owner's rule: a drawn boundary
  layer must show Hoàng Sa and Trường Sa as Vietnam's, and `vn-provinces.json` does not hold Hoàng
  Sa (`docs/architecture.md#geodata-layers`). Without drawing: fit the camera to the province's
  bounding box and keep only routes of drives that ended there. Drawing borders is future
  geodata work (`carodo-geodata`).
- **Privacy:** never mark drive ends (ends are mostly Home and Work). Tolls and tunnels are public
  infrastructure on highways and a toll marker reveals little, but the visible set still says
  where the person drove: the Explorer stays a private screen.

### Future work (not in this plan)

- A stored per-trip provinces-crossed table (derived, local, like `trip_passages`), so "provinces
  driven through" can be a period figure. Schema change: P6.
- Province boundaries with Hoàng Sa and Trường Sa for drawing.
- Bridges, mountain passes, borders as new `Passage.Kind` values (the data model already allows).

## A4. D1–D12 revisited

| # | Original recommendation | Keep / revise | Why |
|---|---|---|---|
| D1 | Keep layer names Routes / Discovery / Footprint | **Keep** | Visited Places is a switch beside the layers (as on the Map tab), not a 4th history mode |
| D2 | Road figure: All time "Road driven", periods "New road" | **Keep** | Unchanged by the additions |
| D3 | Discovery under a period as today | **Keep** | It stays solid, without glow (owner's 2026-11-15 call) |
| D4 | Current month/year + custom range | **Keep** | Discoveries follow the same period |
| D5 | Summary: GPS distance, Explored, road | **Revise** | The three figures stay the compact summary; provinces, tolls and tunnels go into the Discoveries panel (D22), never into the always-visible strip |
| D6 | Map → Routes, area → Footprint, road → Discovery | **Keep** | |
| D7 | Nothing remembered between opens | **Keep**, refined | Opens on All time, Routes, dark Standard, Places off, Discoveries collapsed |
| D8 | Close the Explorer when a drive starts | **Keep** | |
| D9 | Retire the Map tab's Passport focus | **Keep** | |
| D10 | Still snapshot, 4:3, in gutters | **Revise** | Forced dark with the halo recipe (D13, D14, D26); still a snapshot |
| D11 | No place markers, no location dot | **Revise** | No location dot stays; Visited Places becomes an optional, filtered switch (D15–D17) |
| D12 | Own spec file | **Keep** | Discoveries and Visited Places in the same spec |

## A5. Consolidated decision table

| # | Decision | Recommendation |
|---|---|---|
| D1 | Layer names | Keep Routes / Discovery / Footprint |
| D2 | Road figure under a period | New road; All time Road driven |
| D3 | Discovery under a period | As today, solid |
| D4 | Periods | This month, this year, all time, custom range |
| D5 | Compact summary | GPS distance, Explored, road figure |
| D6 | Passport taps | Map → Routes, area → Footprint, road → Discovery |
| D7 | State between opens | Nothing remembered |
| D8 | Drive starts while open | Close the Explorer |
| D9 | Map tab's Passport focus | Remove |
| D10 | Passport preview | Still snapshot, 4:3, in gutters, dark |
| D11 | Location dot | None |
| D12 | Spec | Own file, `docs/specs/footprint-explorer.md` |
| D13 | Dark map vs. system appearance | Always dark, Explorer and preview; style cycle Dark → Hybrid → Satellite |
| D14 | Copper glow | Halo strokes, no blur; Routes and preview only; two intensities shown on the iPhone; design-system amendment |
| D15 | Visited Places default | Off; a switch under the layers |
| D16 | Distance from a private circle | 500 m beyond its edge |
| D17 | Unnamed detected places | Left out |
| D18 | Provinces definition | Reached (drive ended there), as the medal; crossed is future work |
| D19 | Unique tunnels | Group twin tubes by name, if the layer allows; else count tubes and say so |
| D20 | Passage period rule | By drive start, as every other figure |
| D21 | Discovery figure while drives await matching | Hidden, never a low count |
| D22 | Discoveries UI | Collapsed under the summary, expandable; the map stays minimal |
| D23 | Selecting a metric | Tolls and tunnels drawn from the bundled layers; a province fits its box and keeps its drives' routes, no borders drawn |
| D24 | Provinces abroad | Not counted (layer only), labelled as Vietnam's |
| D25 | Passenger rides in Discoveries | Excluded (driver only) |
| D26 | Preview's veil on the dark map | Keep the veil; cross-fade on the zoom transition (final from the mockup) |

---

# Addendum B (2026-11-24): mechanisms learned from a studied implementation

An open-source iOS app with an "all places" map and a night route atlas was read for its
mechanisms (owner's request; not named, not a reference: mechanisms and lessons only). Nothing
below is copied code; each item says how it applies to Carodo.

## B1. How the "glowing routes" look is made (no blur anywhere)

- **Forced night map:** `MKMapView.overrideUserInterfaceStyle = .dark`, `MKStandardMapConfiguration`
  muted, no points of interest, no traffic, pitch off. The SwiftUI side also sets
  `.environment(\.colorScheme, .dark)`.
- **A dimming polygon over the world:** one `MKPolygon` covering `MKMapRect.world`, filled dark navy
  at about 55 % opacity, added at `.aboveRoads`, so Apple's roads sink and the history lines,
  added above it, stand out. One overlay, drawn once; the same technique as Carodo's Footprint fog,
  without holes.
- **Halo + core, two strokes of the same geometry:** a wide, very faint halo (about 10 % alpha,
  5 pt, 7 pt at street detail) under a thin, **translucent** core (about 42 % alpha, 1.6 pt, 2.2 pt
  at street detail), round caps and joins, no casing. The "glow" is the halo plus the translucency
  of the core, not a blur.
- **Frequency brightening by splitting into layers:** the lines are spread round-robin over 4
  `MKMultiPolyline`s per colour (halo and core each). Inside one multi-polyline a path is stroked
  once, so overlaps do not add up; **across** overlays they composite, so a road driven by drives in
  several layers gets brighter (up to 4 layers: 1 − 0.58⁴ ≈ 89 % opacity for the core). The
  geometry is stroked twice in total (halo, core), not 8 times: each layer holds a quarter of it.
- **Detail by zoom, cached:** three precomputed detail levels (country, city, street) chosen from
  the region's span; the redraw key is the detail plus a grid-snapped centre, so small pans
  rebuild nothing; the world-level overlays are cached; above 3,000 visible lines at street detail
  it draws city detail instead.

**Lessons for Carodo**

1. The approach recommended in A1 (halo strokes, no blur, no custom renderer) is confirmed as
   viable at scale on `MKMultiPolylineRenderer`.
2. The reference look comes from a **translucent thin core without a casing** on a dimmed dark map.
   Carodo's Signature route is opaque Copper 3.5 pt on a casing ("one route looks the same wherever
   it is drawn", owner 2026-11-13). Getting that look means a distinct **history glow style** for
   many drives (the Map tab's history is already thinner than the Signature route, so there is a
   precedent for a many-drives style). Decision D27.
3. Layer splitting gives a cheap "often driven glows" effect, but **round-robin by index is
   unstable**: when a filter changes the list, a drive moves to another layer and brightness
   shifts; two drives of one road in the same layer do not brighten. If used, assign the layer by a
   stable hash of the drive id (`StableHash`). Carodo already has a true count (`RouteHeat`,
   Discovery): the glow should not become a second, approximate frequency layer (D27).
4. A single dimming polygon is the cheapest way to make a dark map darker under the lines; it
   composes with Carodo's existing fog code (`AtlasOverlays.fog`).
5. Detail-by-zoom with cached far-out overlays and a snapped redraw key is what `HistoryAtlas` +
   `AtlasViewport` + `atlasThinning` already do; nothing to add.

## B2. Places map and its full-screen presentation

- **Places as dots, thinned, not clustered:** a SwiftUI `Map` with one `Annotation` per dot,
  limited to 150–200 dots by keeping one per grid cell sized to the view (`span / 18–22`),
  recomputed when the camera stops. Carodo already clusters detected places with
  `MKClusterAnnotation` on `MKMapView` (`AtlasPointMarkers`): keep ours.
- **Framing across the 180th meridian:** longitudes rounded to 0.1°, sorted, and the **widest empty
  gap** on the circle (including the wrap from the last back to the first) is left out of the
  frame; the centre is the middle of the rest. This frames "Tokyo and San Francisco" across the
  Pacific. Carodo has no such rule for fitting lines (A1 open point): adopt it for the Explorer's
  fit (`AtlasRect` across the meridian is already supported for viewports).
- **Default framing is not "everything":** the routes map opens on the main region of the last
  year's drives (flights left out), a range with nothing in it opens where most drives are, and a
  narrow filter (walks) frames the busiest city-sized cell. Relevant to D28.
- **Presentation:** the preview card is a **live, non-interactive** SwiftUI map (240 pt, radius 28)
  with a glass capsule "expand" label at the bottom leading corner; it opens a `fullScreenCover`
  with `.navigationTransition(.zoom(sourceID:in:))`, a `NavigationStack` inside the cover, Close at
  the leading toolbar slot, a Places / Routes segmented control in the toolbar, and a sheet for a
  place's detail. Carodo keeps a **snapshot** for the preview (design-system map rules: no live map
  in a scrolling page), but the cover + zoom transition + inner `NavigationStack` pattern matches
  section 3.5 and A2.
- **Appearance:** the cover switches with `.preferredColorScheme(layer == .routes ? .dark : nil)`.
  That is the window-wide override flagged as a risk in A1; Carodo forces dark on the map and its
  chrome through the environment instead.
- The routes map fades in (0.9 s) once its data is loaded, with an empty state over it when the
  range has none: Carodo's `historyVisible` reveal is the same idea.

## B3. Decisions added

| # | Decision | Recommendation |
|---|---|---|
| D27 | Routes look in the Explorer and the preview | A **history glow style**: Copper core, thin and translucent, a faint wide halo, no casing, on the dark map; the Signature route stays as is for one drive. Overlaps do not brighten: one `MKMultiPolyline` per stroke is painted once, so only nearby halos meeting add light; no layer split (Discovery stays the frequency view). Two intensities shown on the iPhone |
| D28 | Default framing when the Explorer opens on All time | Fit everything (as the preview, "none is dropped"), with the meridian-aware gap rule; "main region of the last year" kept as an option if a far trip makes home a dot |
| D29 | Darken the dark map under the lines | One dimming polygon (Charcoal, about 30–50 %) at `.aboveRoads` under the routes, Routes layer only; chosen on the iPhone with D27 |

---

# Addendum C (2026-11-24): the same look on the Map tab, later

Owner, 2026-11-24: the direction of Addendum B (history glow style, dark map, dimming) is
approved for the Explorer, and wanted on the Map tab too. Recorded here as a **follow-up plan**,
not part of S0–S6: the Explorer is the testbed (no live drive, no places, dark only), the Map tab
takes what is proven on the iPhone.

| Lesson | Map tab today | Applies? |
|---|---|---|
| History glow style (translucent core, halo, no casing) | Routes layer: Copper on a casing, follows system appearance (Light by default) | Yes, but a glow reads only on a dark ground: Routes would move to the dark map as Discovery did (owner, 2026-11-19), or keep the current style in Light (decision) |
| Dimming polygon under the lines | Discovery on the bare dark muted map; Footprint has its own fog | Discovery and Routes: yes, re-measure the 2026-11-19 contrast figures; Footprint: no (its fog already does it) |
| Live drive vs. history | Live line is the Signature route, history hidden while recording | Unchanged: history only shows while idle, so the glow costs nothing during a drive, and the opaque live line stays distinct from a translucent history |
| Meridian-aware fit (widest empty longitude gap) | `fitRoutes` fits `AtlasRect` bounds | Yes, shared helper |
| Thinned dots, round-robin layers | Clustered places, `RouteHeat` counts | No |

Shared by construction: the glow token in `DesignSystem/Map`, `AtlasOverlays` reading it through
`AtlasHistoryLook`, the dimming polygon beside the fog, the fit helper (extracted in S2). The Map
tab's change is then mostly a look switch plus screenshots and a device check (CPU at rest, GPU
with a long history, Light/Dark, imagery, 3D).

---

# Addendum D (2026-11-24): the glow, revised after the iPhone

On the owner's iPhone the first glow B read as a faint line on a teal map. Causes found:

- **The dimming never drew.** `AtlasOverlaySync`'s fog key followed Footprint's squares only; the
  Explorer opens with no lines, so when Routes arrived the key did not change and the dimming was
  never added. Fixed (the key follows "Routes has lines to dim"), with a test.
- **Brightness comes from overlaps, not from one opacity.** The studied implementation spreads the
  drives over four overlays; MapKit paints one overlay once, so overlaps add up only across
  overlays. With one overlay a road driven forty times looks like one driven once, and raising the
  core's opacity turns every road into the same solid line.

Owner, 2026-11-24, **revises D27 and D28**:

| # | Was | Now |
|---|---|---|
| D27 | One overlay per stroke, no layer split | Four overlays by a **stable hash of the journey's UUID** (`AtlasOverlays.glowLayer`): a drive keeps its overlay in every period and at every detail, so its brightness never shifts. Halo 7 pt at 10 %, core 2.2 pt at 45 %, light Copper (228, 176, 134); a road driven by four drives or more reaches about 90 %. Discovery stays the counted frequency view |
| D29 | Charcoal about 40 % | Navy black (5, 8, 20) at 55 %, which sits with Apple's sea |
| D28 | Open on every line | Open on the main region (`HistoryFraming`: busiest whole-degree cell of the last year's drives, their centres framed, at least 4 km); Fit still frames every line |

S3 stays uncommitted until the owner reviews the whole Explorer on the iPhone.

---

# Addendum E (2026-11-24): the Passport's Footprint as dots

On the owner's iPhone the dark snapshot with the glow read poorly in both appearances: in Light
the map under the lines came out a flat grey band, in Dark the dusk and the veil left a thin line
on black, and a fixed dark block clashed with a Light Passport. Owner, 2026-11-24, **revises D10,
D13 (for the Passport) and D26**: the Footprint is drawn as **dots, no map** (board
`design/mockups/passport/footprint-dots.png`, A chosen over a finer grid A′ and lines B):

- A 5 pt grid on the image; every cell a redacted line crosses is a dot, radius 1.25–2.6 pt and
  opacity 0.6–1 on a log of the lines through it (full from 30). `FootprintDots`, pure, off the
  main actor; drawn with a SwiftUI `Canvas`.
- Light and Dark each: Copper Deep on a shade off the Ivory page; the glow's light Copper with a
  soft glow on Charcoal. No snapshot, no MapKit quota, no tiles; the footprint branch of
  `JourneyMapSnapshotService` and the `footprintLineWidth` tokens are removed.
- The Explorer keeps its map and its glow; the Map tab keeps its looks.

**Follow-up (not started):** the Footprint *layer* on the Explorer and the Map tab drawn as the
same dots (one dot per square merged to the view, weighted by `cellCounts`), so Footprint reads
the same everywhere. Routes and Discovery stay lines (a dot per 300 m square says nothing about a
road at street zoom). Needs a dot renderer on `MKMapView` and a CPU and GPU check on the iPhone.

---

# Handoff (2026-11-24): the next session

State at handoff: S1 `1ceb60b`, S2 `64e2cce`, S3 `7d08bc0`, S4 `b2c7efd`, **S5 `1b2a546`**
(editorial section, `PassportViewModel` without a scope, the Footprint as dots with its figures in
the panel and every state in the same panel, the snapshot's footprint branch removed; `task lint`,
`task test` (3068) and `task warnings` passed) committed in carodo-ios. **Step 1 done (2026-11-25):** the Swift audit's five findings fixed in `96ae81a` (atlas rebuilt and framed in one actor call that refuses a late older load; Retry through each screen's task; the dots' glow one shadow of the layer, at full opacity to keep the look; every panel state at the same height; the dates sheet on the model's clock), and `33cd6d9` split the exploration file and recorded the files-and-views rule in carodo-ios AGENTS.md. **Step 3 (S6) done:** `6c8a9f1` retired the Map tab's Passport focus. **Step 4 done, committed `9b7a555` after the owner's check on an iPhone 14 (the Map tab at rest 0.13–0.15 % CPU, Debug)** (D30 as recommended): `FootprintSquare` (a square and the drives that crossed it; a merged square takes its busiest base square's count), one `FootprintDotsOverlay` drawn by `FootprintDotsRenderer`, dot radius 16–30 % of the square's side and opacity 0.6–1 by `FootprintDots.weight`, the glow's light Copper with a halo; the squares' wash, the outline (`FootprintOutline`) and their tunings removed. Owner, 2026-11-25: Footprint on the Map tab is always on the dark map, as Discovery (one look with the Explorer), so the Light fog (`footprintFogLight`), Copper Deep dots, `mutesLight` and the overlay style's `thins` flag went too; the fog group is now only the glow's dimming (`AtlasOverlayGroup.dimming`); the Explorer names the map style just picked beside its controls, as the Map tab (owner, 2026-11-25), and the four map screens share the hint's timeout (`hidesMapControlHint`; the Map tab's own hid a quick second pick's hint at once); Satellite and Hybrid get a Charcoal veil at 50 % under any history layer (`MapTuning.imageryDimOpacity`, the same dimming overlay as the glow's; owner, 2026-11-25, chosen from 0, 35 and 50 % on the simulator); over the dark map in Light the layers popover (`preferredColorScheme` from the button) and the tab bar with the drive panels (`MainTabView.isOverDarkMap`) turn dark, one rule (`MapRenderingPolicy.darkensMap`) for the map, its controls and the bar (owner's iPhone screenshot, 2026-11-25); `task test` 3060, lint and `task warnings` clean. **Step 2:** checked on the simulator: the period bar at xxxLarge Vietnamese fits; the dates sheet's calendar popover is light over the dark sheet (it follows the system's appearance; neither `preferredColorScheme` nor the picker's colour scheme reaches it), left as is and documented. Closed 2026-11-25: the no-route, all-private and failed Footprint panels seen on the simulator through `-carodo.debugFootprint` and `-carodo.debugReadFailure places:S` (carodo-ios `f0d6b78`; Retry recovers); the dots, the veil and the chrome checked by the owner on an iPhone 14, and the Map tab at rest measured there in Release, unplugged, 10 minutes each (0.02–0.11 % CPU, no GPU; carodo-ios `94d808d`). The task's simulator is deleted. **Device checks after S4 done (2026-11-25, iPhone 12 Pro Max, Release; carodo-ios `62e32d0`):** the Explorer adds ~106 MB and frees it on close, opens in ~2 s of CPU, switches a period in 1–2 s, rests at 0.1–0.2 % CPU; the zoom transition has no hang (longest hitch 33 ms); a drive starting while it is open closes it and shows the recording panel (D8).

**Handed over (owner, 2026-11-25), not debt of this task, to decide or polish later:**
1. Places Visited is hidden from the Footprint card (`PassportExplorationCard.showsPlacesVisited = false`); its visits are still computed and `VisitedPlacesView` is unused: show it again, or remove it and what only it uses.
2. The dates sheet's calendar popover stays light over the dark sheet in Light (the system's popover follows the window): keep, or an inline graphical calendar.
3. Addendum C: the Routes glow on the Map tab (not started).
4. The Passport tab holds ~150 MB more than the Map tab (226 → 377 MB on the iPhone 12 Pro Max): find what (medal art, the Footprint dots, the signature) before adding more to the page.
5. Closing the Explorer: one or two two-frame hitches as the Passport redraws (69 offscreen passes a frame: glass and shadows), and a tab icon fades from the Explorer's dark to Light; opening drops 6–10 single frames while the map draws. Polish only if the owner sees it. The working tree is shared with the Journey Detail and
Journey analytics sessions: stage S5's paths only (the S3/S4 way: a worktree at HEAD, the files
copied, `xcodegen generate` there, blobs staged with `git update-index`).

```text
Outcome: the Footprint Explorer and the Passport's Footprint reviewed and polished, the Map tab's
  old Passport focus removed, and the Footprint layer drawn as dots on both maps.
User story: as a driver I open my Footprint from the Passport and explore every drive on a calm
  dark map, with the same dots for "where I have been" everywhere.
Existing behaviour (files read): Features/Map/Views/FootprintExplorer{View,Panel,DatesSheet}.swift,
  Features/Map/ViewModels/FootprintExplorerModel.swift, Core/Atlas/{HistoryAtlas,HistoryFraming}.swift,
  Features/Map/Views/AtlasOverlays.swift (glow), Core/Journal/FootprintDots.swift,
  Features/Passport/Views/PassportExplorationSection.swift, Features/Passport/ViewModels/PassportViewModel.swift.
Owner decisions needed: none for steps 1–3; step 4 needs the dot look on a live map (D30 below).
Spec (Ready?) and mockups: docs/specs/navigation.md (Footprint Explorer), docs/specs/passport.md §2;
  board design/mockups/passport/footprint-dots.png (A chosen).
Steps, in order:
  1. Audit with the Swift skills, read-only first: swiftui-pro on the views above,
     swift-concurrency-pro on the models, HistoryAtlas and FootprintDots; report findings ranked;
     fix the agreed ones as one commit (polish), with screenshots.
  2. Check what the simulator could not: the empty and failed Footprint panels (a .carodo made for
     each: drives with no GPS route, drives all inside Home), the dates sheet's date popover in
     Light, the zoom transition from the Passport.
  3. S6: delete MapIntent, AppState.mapIntent/openMap, MapFocusChip, focusAtlas, Focus, the focus.*
     strings and MapIntentTests; FootprintExplorerModelTests keeps its own fakes (move shared ones
     to CarodoTests/Support if two files still need them).
  4. Footprint layer as dots on the Explorer and the Map tab (Addendum E follow-up): one dot per
     square merged to the view, weighted by HistoryAtlas.cellCounts; Routes and Discovery stay lines.
Acceptance criteria: task lint, task test, task warnings pass after the last change; screenshots
  Light, Dark, xxxLarge, Vietnamese of every state touched; the Map tab unchanged except step 4.
Non-goals: Visited Places (D15–D17) and Discoveries (D18–D25); the glow on the Map tab (Addendum C).
Constraints: no other session's files; MapKit overlays stay a handful per layer (ADR 0015); a
  screen at rest under 1 % CPU on the iPhone.
Validation commands/device checks: task lint, task test, task warnings; on the iPhone: Explorer
  open over a long history (memory, first frame), period switching, the dots layer's CPU and GPU.
Do not: commit another session's hunks; add a launch flag read by a view or model.
```

| # | Decision for step 4 | Recommendation |
|---|---|---|
| D30 | The Footprint layer's look on a live map | Dots in the squares' centres, radius by zoom and weight, drawn by one custom overlay renderer (not one polygon per dot). Owner, 2026-11-25: always on the dark map, as Discovery; no fog |

