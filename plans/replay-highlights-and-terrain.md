# Replay Highlights then Terrain Reveal

Status: **Phase 1 shipped in code** (H0–H3 done 2026-11-28; PV-54 still open for formal device
recordings). Next: P1 (tunnel/toll chip hold). Catalogue and placement decided, plan approved for
code by the owner 2026-11-28. One plan, two shippable phases. Behaviour contract:
[`carodo-ios/docs/specs/replay.md`](../../carodo-ios/docs/specs/replay.md) (R.2C, Terrain Reveal
under R.2). Parent order: [`cinematic-replay.md`](cinematic-replay.md) (R.2B Terrain, R.2C). This
file holds the order, the catalogue, the slices and the ship gates; thresholds that land in code
update `replay.md` in the same change.

## Outcome

Replay feels more like a short film of the drive: a verified moment (a province entered, the top
speed) is named for a few seconds where the eye already is, under the wheel; then, if Apple's map
shows relief where we drive, the chase camera opens on clear climbs and descents. Each phase ships
alone to **Release** (everyone), not behind Developer (unlike video export / TD-41).

## Why one plan

Highlights and Terrain Reveal share `Core/Replay`, `ReplayPlayer`, `CameraDirector`,
`ReplayCameraRig` and `ReplayView`. The owner ordered Highlights first (visible “wow”), then
Terrain Reveal.

## Non-goals

- Share link (`share.md` link path): deferred.
- Unlocking Replay video / Recap from Developer (Apple Maps terms, TD-41).
- **Highlights in the video** (`ReplayVideoDrive`, `ReplayVideoRenderer`, `ReplayVideoOverlay`):
  not drawn there in this plan; the video path is never handed the highlight script.
- Invented events, MapKit or network lookups while playing.
- A camera move for a highlight: the chip is the highlight; revisit only after the device pass (H3).
- A highlight chip for stops: stops keep today's pill and Rest camera (D6).
- Schema, API, permission, entitlement or package changes (P6).

## Owner decisions (2026-11-28)

| # | Decision |
|---|---|
| D1 | One handbook plan, two shippable phases: Highlights → Terrain Reveal. |
| D2 | Phase 1 catalogue: **province entered** and **top speed**. |
| D3 | Top speed shows in the person's Replay only; never in the video or any shared surface in this plan (ADR 0007). |
| D4 | Both phases ship to **Release**, not Developer-only. |
| D5 | Deferred: milestones; long climb as a chip (Terrain handles grade); a stop's saved-place name in the stop pill ("Stopped at Home · 12 min"). |
| D6 | No stop highlight: the stop pill ("Stopped 12 min") and Rest already make a stop a moment; a second label would repeat it. |
| D7 | A highlight is a **moment of 3 s on screen** from its instant, not a stretch of the drive. |
| D8 | **One chip slot**: the one over the telemetry, under the wheel, where tunnel/toll and stop/gap already show (owner, 2026-11-24). The header slot reserved for R.3 highlights is dropped from the spec. One chip at a time. |
| D9 | No camera move for highlights in Phase 1. |
| D10 | Phase 2 starts with a device spike: does Apple's map draw relief on our mountain drives? If not, Phase 2 stops there and the reason is recorded. |
| D11 | Tunnel and toll chips stay at least **3 s on screen** (the highlights' `holdS`, one rhythm for the whole chip slot): a drive-through station's 300 m reads under a second at 15× today. Its own commit after Phase 1 (P1 below). |

## Today (audited 2026-11-28)

| Need | Already there | Where |
|---|---|---|
| Timeline, compressed journal stops | `ReplayTimeline` from `JourneyAnalysis.stopIntervals` | `Carodo/Core/Replay/ReplayTimeline.swift` |
| The chip slot over the telemetry | `ReplayView` shows `shown.passing` (tunnel/toll, `ReplayPassingChip`), else `shown.span` (stop/gap pill); a stop at a station is the station's chip alone | `ReplayView.swift` (bottom stack), `ReplayTimeline` (`Mark`, `Passing`, `Span`, `passing(atStory:)`, `span(atStory:)`) |
| What a frame shows | `ReplayPlayer.Shown` (story, moment, span, passing, speed), published when it differs | `Features/Journeys/ViewModels/Replay/ReplayPlayer.swift` (`publish`) |
| How Replay gets facts the detail page read | `marks:` closure handed to `ReplayViewModel`: the page's passages, else read now; none read, none shown | `JourneyDetailViewModel.replayModel(unit:)`, `knownPassages` |
| Provinces on a journey | `ProvinceCrossing` (`province`, `from`, `at: Date`), found asynchronously on the detail page (`provinceCrossings`) | `Carodo/Core/Domain/Places/ProvinceCrossings.swift`, `JourneyDetailViewModel` |
| Top speed | `Journey.maxSpeedMps` / `maxSpeedAt` (nil unless > 0) | `Journey.swift`, `TripReplay.swift` |
| Camera Director | Pure `CameraDirector` + `ReplayCameraRig`; Reduce Motion: no Director behaviour | `CameraDirector.swift`, `ReplayCameraRig.swift` |
| Road facts ahead | `CameraScript` (straightness, turning); **no elevation**: `ReplayTimeline` does not carry altitude | `CameraScript.swift` |
| Elevation analysis | `ElevationSummary` (`source` gps/barometer, `coverage`, `steepestGrade`), `JourneyAnalysis.elevationNoiseM(for:)`, `ElevationTerrain` thresholds by source. Flat roads read 3–6 % grade on GPS and barometer alike | `Carodo/Core/Domain/Journey/JourneyDetails.swift`, `ElevationTerrain.swift` |
| Stored elevation | Altitude, vertical accuracy, pressure per fix | `TrackCodec.swift`, `LocationSample.swift` |

Director priority today (screen time): person's hand > Arrival > Opening > Rest > Reveal >
Terrain (draft) > Cruise > Follow. Highlights do not touch the camera.

```
JourneyDetailViewModel.replayModel(unit:)   marks: + crossings: (the page's, never awaited)
ReplayViewModel.load
  → ReplayTimeline.marking(passages) + CameraScript + HighlightScript   (@concurrent, once)
ReplayPlayer.publish
  → Shown.highlight = script.highlight(atStory:, rate:)   (O(log n) over a handful of moments)
ReplayView chip slot: passing > span > highlight
ReplayCameraRig → CameraDirector → FollowCamera                          (unchanged in Phase 1)
```

## Phase 1 — Highlights (R.2C)

Ship gate: the two kinds show on Release Replay in the shared chip slot; Terrain not required.

### Catalogue

| Kind | Instant | Chip (EN / VI, catalog keys in Journeys) | Shown when |
|---|---|---|---|
| Province entered | `ProvinceCrossing.at` | "Into Khánh Hòa" / "Vào Khánh Hòa" (province name in the app's language, as the detail page names it) | The crossings the detail page had found when Replay opened; none found yet → none shown (as passages) |
| Top speed | `Journey.maxSpeedAt` | "Top speed 112 km/h" / "Tốc độ cao nhất 112 km/h" (figure and unit through `Core/Formatting`) | `maxSpeedAt` present and `maxSpeedMps` > 0 |

Unknown is not zero: a missing or pending fact means no moment, never a placeholder.

### Rules

- **A moment is 3 s on screen** from its instant (`Configuration.holdS = 3`), so 15× and 60× read
  alike: its window on the story is `holdS × rate` from its instant, at the rate playing now.
- **Seek:** a playhead landing inside a window shows the chip at once; outside, it is gone at once
  (both fall out of computing it from the playhead, with no state of its own).
- **One chip, fixed priority, no queue:** tunnel/toll > stop/gap > province entered > top speed
  (the first two as today). A highlight that loses is dropped, not delayed (a late "Into Khánh Hòa"
  would name the wrong place). Two highlights closer than `holdS`: the higher priority wins.
- A moment whose instant falls inside a compressed stop or gap is placed at that span's end (keeps
  it from playing inside the compressed second, under the stop pill).
- **Reduce Motion:** chips still show; they appear and leave by opacity only (as the passing chip).
- **VoiceOver:** the chip is a static text element; no announcement while playing.
- **Performance:** the script is built once with the timeline, off the main actor; `publish` reads
  it by binary search over a handful of moments. The chip is its own small `View` taking only the
  highlight (Equatable), so its body runs only when the highlight changes, not with every frame's
  moment. One Liquid Glass surface for every chip (a second glass layer re-blurs the moving map
  every frame).

### Reuse

- The chip is the existing passing chip's look (same glass, place, typography): extract what
  `ReplayPassingChip` and the highlight share rather than copying it.
- `HighlightScript` is separate from `ReplayTimeline.Passing` because a passing is a stretch of the
  drive (a tunnel's length, 150 m around a station) while a highlight is an instant held in screen
  time.
- `Core/Replay` takes `ProvinceCrossing` (domain), never `JourneyCrossingLine` (a detail view
  model type).

### Slices

| Slice | Outcome | Done when |
|---|---|---|
| **H0** Spec + copy | `replay.md`: R.2C section (catalogue, 3 s moment, priority, seek, Reduce Motion, VoiceOver); the R.2 behaviours row for Highlights and the R.3 Highlights bullet agree with D2/D5/D6; the Layout line reserving a header slot removed and the chip-slot paragraph names highlights; the status lines (top, "Not yet") updated. EN/VI strings with translator comments | **Done** 2026-11-28 |
| **H1** `HighlightScript` | Pure: moments (kind, story instant, payload) from crossings + `maxSpeedAt` on the timeline; `Configuration` with `holdS`; `highlight(atStory:rate:)` | **Done** 2026-11-28 (`HighlightScript`, `HighlightScriptTests`) |
| **H2** Wire + chip | `replayModel` hands the found crossings beside `marks`; `ReplayViewModel.prepare` builds the script; `ReplayPlayer.Shown` gains `highlight`; `ReplayView` shows it after passing and span; `prepareVideo` / `ReplayVideoDrive` unchanged | **Done** 2026-11-28 (owner reviewed Replay in place of H2 screenshots) |
| **H3** Device | Screen recordings on real drives at 15× and 60× | **Done** 2026-11-28 (owner reviewed Replay); formal recordings still **PV-54** |

### Acceptance (Phase 1)

- A drive that crosses a province shows "Into …" for 3 s on screen at the crossing, at any rate; a
  drive that crosses none shows none.
- A crossing still being found when Replay opens shows nothing (no wait, no late chip).
- Top speed chip only when `maxSpeedAt` exists.
- Under a tunnel/toll chip or a stop/gap pill, no highlight shows.
- The video (Export) shows no highlight.
- No MapKit, geocoding or network for highlights.
- Release build shows chips without Developer mode.
- `task lint`, `task warnings`, `task test` pass; touched Swift formatted.

### Files likely touched (Phase 1)

- Create: `Carodo/Core/Replay/HighlightScript.swift`
- Create: `CarodoTests/Core/Replay/HighlightScriptTests.swift`
- Modify: `Carodo/Features/Journeys/ViewModels/Replay/ReplayViewModel.swift`, `ReplayPlayer.swift`
- Modify: `Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift` (hand crossings)
- Modify: `Carodo/Features/Journeys/Views/Replay/ReplayView.swift` (the chip slot)
- Modify: `carodo-ios/docs/specs/replay.md`; Journeys string catalog (EN + VI)

## P1 — Tunnel and toll chips held on screen (after Phase 1, before Phase 2)

Found reviewing Phase 1 (owner, 2026-11-28): a toll chip is shown over road distance (150 m
before the station to 150 m after, `ReplayTimeline.marking`, `passingAroundM`), so its time on
screen falls with the drive's speed and the rate. Through a station without stopping:

| Through at | 300 m takes | At 15× | At 60× |
|---|---|---|---|
| 40 km/h | ~27 s | ~1.8 s on screen | ~0.45 s |
| 80 km/h | ~13.5 s | ~0.9 s | ~0.2 s |

The chip has two lines (name, how the car went through): unreadable under a second. A short
tunnel (200–300 m) has the same fault. A stop at the station does not (the compressed stop holds
the chip).

**Rule:** a passing shows over its stretch **or** `holdS × rate` of story on screen, whichever is
longer (`holdS` = 3, shared with `HighlightScript.Configuration`, one constant, not two):

- a station: the held window centred on its instant (half before, half after), so the chip still
  comes up as the wheel reaches it;
- a tunnel: the held window from its portal; a long tunnel (Hải Vân) keeps its whole stretch.
- Computed at publish from the playhead and the rate playing now, like the highlight window: no
  state, a seek in or out shows or clears at once; per frame a scan of a handful of passings.
- Priority unchanged: tunnel/toll > stop/gap > highlight. A highlight inside a passing's held
  window (not only its stretch) is dropped, so `HighlightScript.make`'s passing check reads the
  held window at the rate, or the check moves to the player.
- Video path: `ReplayVideoDrive` names a tunnel by `passing(atStory:)`; decide in the slice whether
  the video keeps road distance (its rate curve already slows) or takes the same hold, and say so
  in the spec.

| Slice | Outcome | Done when |
|---|---|---|
| **P1** | `passing(atStory:rate:)` (or the selector) with the held window; `ReplayPlayer.makeShown` passes the rate; `replay.md` "Tunnels and toll stations" says the minimum on screen | Tests: a drive-through station at 80 km/h shows ≥ 3 s on screen at 15× and 60×; a long tunnel keeps its stretch; seek into and out of the held window; a highlight in the held window is dropped. `task lint`, `task warnings`, `task test`; device look folded into PV-54 |

Files likely touched: `Carodo/Core/Replay/ReplayTimeline.swift`, `HighlightScript.swift`,
`Features/Journeys/ViewModels/Replay/ReplayPlayer.swift`, their tests, `carodo-ios/docs/specs/replay.md`.

## Phase 2 — Terrain Reveal

Starts after Phase 1 is accepted on device.

### T0 first: the relief spike (D10)

On a physical iPhone, open Replay on a mountain drive (Mã Pí Lèng; Vĩnh Hy's coast road as a
second), Follow at 15×, and screen-record: does Apple's map draw relief there with the existing
realistic-elevation style? MapKit gives no API to ask whether a place has 3D terrain, so the answer
is looked at, not computed.

- **Relief drawn:** continue with T1–T5.
- **Flat map there:** stop Phase 2 (a lower pitch over a flat map shows no climb, only a camera
  moving for no reason); record the finding in `cinematic-replay.md` and in `replay.md`'s Terrain
  Reveal row (not built: no relief on the map there, with the date checked).

### Behaviour (if T0 passes)

- Widens and lowers pitch to show a climb or descent ahead.
- Trigger on **accumulated** climb or descent over the road ahead, not an instantaneous grade (flat
  roads read 3–6 %). Starting hypothesis to tune on device: ≥ 40 m up or down within the next
  600 m, counting changes above `JourneyAnalysis.elevationNoiseM(for: source)`, only where the
  stretch's altitude coverage is high (barometer preferred; GPS only with good vertical accuracy).
  Untrusted or missing elevation → nil, never a guessed slope.
- Never across a gap or a pause (same evidence rule as Reveal).
- Priority: under Reveal, above Cruise; hysteresis, hold and cooldown in screen seconds like Cruise
  and Reveal.
- Reduce Motion: none (no Director behaviour).

### Slices

| Slice | Outcome | Done when |
|---|---|---|
| **T0** Relief spike | Recording on device; go / stop | Owner decides from the recording |
| **T1** Spec thresholds | Enter/leave, hold, cooldown, ease in `replay.md` (a table like the Reveal's); the row's "falls back to nothing where MapKit has no 3D terrain" replaced by T0's finding | Owner agrees the numbers as hypotheses |
| **T2** Elevation on the script | The timeline (or `CameraScript` from the route) carries altitude and its source; climb/descent ahead prepared once, reusing `ElevationSummary`'s smoothing and noise rules rather than a second elevation analysis | Tests: trusted climb and descent enter; flat noisy track (3–6 % wobble) stays nil; low coverage / gap → nil |
| **T3** Director | Intent field (or the existing lift/distance scales); ease in/out; yields to Reveal/Rest/Opening/Arrival | Director tests both sides of each threshold; priority matrix |
| **T4** Wire | `ReplayCameraRig` reads the climb fact by index each frame | Simulator recording on a hilly showcase or restored drive |
| **T5** Device | Real climbs/descents; flat town batch stays quiet | Owner approves; thresholds tuned; PV if needed |

### Acceptance (Phase 2)

- Trusted sustained climb or descent trips Terrain Reveal; noisy or missing elevation does not.
- Reveal (bends) still wins when both apply.
- Per frame: O(log n) script reads only.
- Release build; no Developer gate. Lint, warnings, tests as Phase 1.

### Files likely touched (Phase 2)

- Modify: `Carodo/Core/Replay/ReplayTimeline.swift` or `CameraScript.swift`, `CameraDirector.swift`, `ReplayCameraRig.swift`
- Modify: `carodo-ios/docs/specs/replay.md`
- Tests: `CameraScriptTests`, `CameraDirectorTests`; drive-data figures only locally (no coordinates in commits)

## Pending validations (add to `technical-debt.md` when a phase lands)

| When | What |
|---|---|
| After H3 | Highlight chips on a physical iPhone at 15× and 60× |
| After T5 | Terrain Reveal on real mountain / pass drives; false-positive check on the flat town set |

## Implementation order

1. Owner approved **this plan for code** (2026-11-28).
2. Phase 1 H0→H3, ship, record PVs / debt.
3. P1 (tunnel and toll chips held 3 s on screen), its own commit.
4. Phase 2 T0 (spike); on go, T1→T5, ship.
5. Update [`cinematic-replay.md`](cinematic-replay.md) status rows as each phase completes.

Share link and video-out-of-Developer stay out of scope until their own decisions (terms / product).
