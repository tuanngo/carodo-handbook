# Routes glow on the Map tab, the Passport's memory, the Explorer's close

Status: **Handoff, not started (owner, 2026-11-25).** Audit and plan first; no code until the owner
approves the plan (`AGENT_WORKFLOW.md`). Three items the Footprint Explorer work left
(`passport-footprint-explorer.md`, "Handed over", items 3–5). Each is its own outcome and commit.

## Where things stand (carodo-ios `62e32d0`)

- The Map tab: Routes is Copper on a casing and follows the appearance; Discovery and Footprint
  put the map dark in Light too, and the map's buttons, the layers popover, the tab bar and the
  drive panels turn dark with it, all from one rule, `MapRenderingPolicy.darkensMap(under:)`.
  Satellite and Hybrid have a 50 % Charcoal veil under any history (`MapTuning.imageryDimOpacity`).
- The Footprint Explorer draws Routes as a glow (`AtlasHistoryLook.glowsRoutes`,
  `CarodoRouteStyle.historyGlow`, `historyGlowLayers` overlays by journey, over the near-black
  dimming in `AtlasOverlays.dimmingColor`), on the dark Standard map only.
- Measured on iPhones (`carodo-ios/docs/operations/device-testing.md`, 2026-11-25): the Map tab at
  rest 0.02–0.11 % CPU, no GPU (iPhone 14, Release, unplugged); the Explorer +106 MB, freed on
  close, the longest transition hitch 33 ms (iPhone 12 Pro Max, Release).

## 1. Routes as a glow on the Map tab (Addendum C of `passport-footprint-explorer.md`)

The glow reads only on a dark ground. **Decision for the owner first:**

| Option | What it means |
|---|---|
| A | Routes always on the dark map (as Discovery and Footprint): every history layer dark in Light, one look everywhere, the glow everywhere |
| B | The glow only where the map is already dark (Dark appearance, imagery); Copper on its casing stays in Light |
| C | Keep Routes as today on the Map tab; the glow stays the Explorer's |

Audit: what the Map tab adds over the Explorer (the live drive's Signature route over the history,
places markers on the glow, 3D, imagery, the zoom thinning `AtlasZoomThinning` on glow layers); the
2026-11-19 contrast figures under a dimming; whether `darkensMap` takes Routes (A) or the look
alone changes (B). Then screenshots (Light, Dark, imagery, 3D, xxxLarge, Vietnamese) and the
iPhone: CPU at rest and GPU while panning a long history (Release, unplugged).

**Owner, 2026-11-25: B**, the glow only where the Standard map is already dark (Dark appearance),
because every other tab stays light; Light keeps Copper, imagery keeps its casing (as the Explorer).
Rides stay a thin grey line under the glow. Built: `AtlasHistoryLook.glowsRoutes = isDark && !imagery`
(one rule for the Map tab and the Explorer), rides under the glow (carodo-ios `c6467ce`); device checks at the end.

## 2. The Passport tab holds ~150 MB (iPhone 12 Pro Max: Map tab 226 MB, Passport 377 MB)

Not explained yet. Audit before any fix: an Allocations or a memory-graph capture on the iPhone
(Release) opening the Passport, and name what holds it: medal artwork (image sizes decoded at full
resolution?), the Footprint dots (`FootprintDots`, `PassportFootprintImage`), the header's
signature glyph, the rhythm charts, the exploration lines kept in `PassportViewModel`. Then the
fix for the largest, with before and after from the same capture. A budget for the page if the
owner wants one.

**Simulator audit (2026-11-25, 2,000 sample drives, `vmmap`/`heap`):** about 34 MB of heap grows
on the Map tab alone, without opening the Passport: `NewRoadCounter`'s own `RouteHeatIndex`
(4,000 `[UInt64]` cell and block arrays, 24 MB, its slots and routes), built by the first count
after launch and kept for the app's life by design. The Passport itself adds about 13 MB of heap
and 14 MB of IOSurface. On the iPhone 12 Pro Max the journal had just been restored, so every drive
was counted: the 226 → 377 MB rise likely coincided with that count. To confirm on the iPhone.

**Owner, 2026-11-25: (a)**, the counter builds its index for each run and drops it. Done (carodo-ios
`7e8c849`): heap after 70 s on the Map tab 113.6 → 81.5 MB, footprint 182.5 → 150.8 MB (simulator,
2,000 sample drives); one new drive 7.8 → 320 ms off the main actor, the whole history 0.6 s
unchanged (`NewRoadsPerformanceTests`, -O). iPhone (12 Pro Max, Release `ae6d83d`, 36 drives, 2026-11-25 evening): Map 236 MB, Passport 251 MB;
the 377 MB did not happen again. The Passport keeps ~33 MB of its own (15 MB layer surfaces).
**Closed:** no budget needed now (carodo-ios `629e2d4`, device-testing.md).

## 3. Closing the Explorer: hitches and a colour fade

On close the Passport redraws with 69 offscreen passes a frame (glass and shadows) and drops one
or two two-frame hitches; a tab icon on the Passport fades from the Explorer's dark to Light.
Opening drops 6–10 single frames while the Explorer's map draws. The owner saw no stutter.
Audit: which views cost the offscreen passes (Instruments' offscreen highlight or the hitch's
render detail), why the icon carries the dark appearance (the cover's `colorScheme` reaching the
zoom source, or the floating bar), and whether opening can show the map's first frame before the
zoom ends. Fix only what the audit ties to a cause; check again with Animation Hitches on the same
iPhone.

**iPhone, 2026-11-25 evening:** close hitches 1–3 × 33 ms (59–67 offscreen passes), open 8–10
single frames, longest 50 ms at the Passport's first appearance; the owner saw no stutter and the
tab icon no longer fades. **Closed without a change** (polish only what is seen).

## Still open

- Item 1 on the iPhone: Power Profiler, Dark, unplugged: Map tab Routes glow 10 min at rest, 2 min
  panning. Measured from a Release build of the HEAD of that day (a worktree made
  for it, removed after); the iPhone 12 Pro Max keeps the restored journal.

## How to run the checks

- Simulator: one of your own (`Carodo <task>`), deleted when handed over; tests on the shared one
  through `task test`.
- iPhone: `task pull-db DEVICE=<udid>` before installing; a Release build from a clean worktree at
  your commit when the shared tree has other sessions' unfinished work (copy `Configs/Local.xcconfig`);
  `xcrun xctrace record --device <udid> --template <…> --launch -- app.carodo.ios
  -carodo.mapVisualization <layer> -carodo.mapStyle <style>` (Release reads these preferences, not
  the `-carodo.debug…` flags). Ask the owner before each capture: unplug, Auto-Lock off, hands off.
- Results in `carodo-ios/docs/operations/device-testing.md`; traces in the scratchpad only.
