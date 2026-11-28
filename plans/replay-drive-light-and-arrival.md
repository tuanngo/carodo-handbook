# Replay: the drive's own light, then an arrival summary

Status: **Drive Light shipped in code** (L0–L3 2026-11-28; PV-55 for device). **Arrival Summary
shipped in code** (A0–A3 2026-11-28, reworked to one share-card block (D7) and cleaned up after
review, carodo-ios `2d879e62`; PV-57 for device). Plan closed in code; only the device passes remain. Approved for code 2026-11-28 (D3, D6). One
plan, two shippable parts, built in order: Drive Light, then Arrival Summary. Behaviour contract:
[`carodo-ios/docs/specs/replay.md`](../../carodo-ios/docs/specs/replay.md). Follows
[`replay-highlights-and-terrain.md`](replay-highlights-and-terrain.md) (Phase 1 and P1 shipped;
Terrain Reveal stopped at T0: Apple's map has no relief in Vietnam, 2026-11-28).

## Outcome

Replay looks like the drive felt: a drive at night plays on the dark map, a drive into the sunset
turns dark as the sun goes down on the way. And Replay gets an ending: when the wheel arrives and
the camera stands back over the whole route, the drive's few best facts come up one by one, with a
way to share it as a card. Both ship to **Release**, no Developer gate.

## Why these two

Terrain Reveal cannot show anything on Vietnam's flat map. These two need no 3D, no MapKit lookup,
no network, and the data is already on the device: the sun (`SunPosition`), the page's figures,
the badges a drive earned. Both cost nothing per frame while playing.

## Non-goals

- A gradual dusk (the map has two looks, light and dark; MapKit has no in-between). The change is
  one crossfade at the moment.
- Weather on the map, badge chips during playback, a ghost of an earlier drive: later, separately.
- Either part in the video (`ReplayVideoRenderer`, Developer only): not in this plan.
- Schema, API, permission, entitlement or package changes (P6).

## Decisions

| # | Decision | State |
|---|---|---|
| D1 | Build Drive Light first, then Arrival Summary; each its own commit. | Owner, 2026-11-28 |
| D2 | Dark below **civil dusk**: the sun's centre more than 6° under the horizon (`SunPosition.elevationDegrees < -6`). At sunset (−0.833°) the sky is still light; the dark map at that moment reads early. | Owner, 2026-11-28 (with the plan) |
| D3 | **The whole Replay screen** (map and chrome) follows the drive's light, not only the map: a dark map under light glass and a light edge fade looks broken. The person's appearance setting still rules every other screen. | Owner, 2026-11-28 |
| D4 | The light changes at most once a minute of the drive, and one change is one crossfade (about 0.8 s); a seek or a scrub sets it at once, without the fade. Reduce Motion: no fade, a cut. | Owner, 2026-11-28 (with the plan) |
| D5 | Arrival Summary shows only facts the drive already has; a missing or pending one is left out (never "0", never "—"). At most five lines. | Owner, 2026-11-28 (with the plan) |
| D7 | The Arrival Summary is **one block in the share card's look** (distance; drive time · average speed; the route drawn across it, start on the left, end on the right) plus a chip row (provinces, new badge). Top speed and climb blocks dropped: top speed already shows as a chip while playing, climb lives on the journey page. Supersedes the five-line list of D5. | Owner, 2026-11-28 |
| D6 | The summary ends with **Share card** (opens the existing `ShareCardView`) beside Play again. Today the spec says "Replay's way out to others is its video; the image card is shared from the journey's page", but the video is Developer only, so Release Replay has no way out at all. `replay.md` Layout is updated with it (A0). | Owner, 2026-11-28 |

## Today (audited 2026-11-28)

| Need | Already there | Where |
|---|---|---|
| Light/dark of the Replay map | `ReplayMapView(isDark:)` from the app's `colorScheme`; a change sets `overrideUserInterfaceStyle`, `preferredConfiguration` (`CarodoMapLook.standard`) and the route casing (`groundChanged`) | `ReplayView.swift:88`, `ReplayMapView.swift:185-195` |
| The sun at a place and time, offline | `SunPosition.elevationDegrees(latitude:longitude:at:)`, `horizonDegrees` (used by the dawn/midnight badges) | `Carodo/Core/Domain/SunPosition.swift` |
| Where the wheel is on the story | `ReplayTimeline.moment(atStory:)` (time, coordinate), keyframes, `story(at:)` | `Carodo/Core/Replay/ReplayTimeline.swift` |
| The arrival | Camera goes ahead to the finish over the last 2.5 s, then back to the whole route 0.8 s after it stops (`ReplayArrivalWatcher`) | `ReplayView.swift:247`, `replay.md` Playback |
| Facts the detail page holds | Distance (GPS), drive time, top speed, provinces (`ProvinceCrossing`, `ProvincesCrossed`), climb (`ElevationSummary`), new roads explored; handed to Replay as the passages and crossings are | `JourneyDetailViewModel.replayModel(unit:)` |
| Badges a drive earned | `BadgeRepository.unlocks(forTrip:)` (no reader yet) | `Carodo/Core/Repositories/BadgeRepository.swift` |
| Share card | `ShareCardView` / `ShareCardModel` from the journey's page | `Features/Journeys/Views/Share` |

## Part 1 — Drive Light

### Rules

- **Prepared once** with the timeline, off the main actor: `DriveLight` (pure, `Core/Replay`) walks
  the drive's recorded time in one-minute steps (keyframe positions), computes the sun's elevation
  at each, and bisects each change of side of −6° to the second. The result: whether the drive
  starts dark, and the story instants where it flips. Most drives: none (all day or all night).
- A flip closer than one minute of recorded time to the next is dropped with it (a drive along the
  line of dusk never flickers); `Configuration` holds the −6°, the step and the minimum.
- **Each publish** reads `DriveLight.isDark(atStory:)` by binary search; `ReplayPlayer.Shown` gains
  `isDark`. The screen changes only when it flips.
- **Opening** (paused at the departure, whole route): the departure's light.
- **The change:** one crossfade over the old picture (the map's snapshot view over the live map,
  faded out as the new look loads) so tiles reloading never flash. A seek or scrub: at once, no
  fade. Reduce Motion: a cut. L0 decides the exact technique on a device.
- **The chrome** follows (D3): the Replay screen sets its `colorScheme` from `Shown.isDark`; the
  status bar follows. The rest of the app keeps the person's setting, and closing Replay returns
  to it.
- Nothing per frame: at most a few map configuration changes per drive; the sun is never computed
  while playing.

### Slices

| Slice | Outcome | Done when |
|---|---|---|
| **L0** Spike | On the Simulator, then an iPhone: switch the Replay map light ↔ dark mid-play; how does it look (flash, tile reload time)? Try the snapshot crossfade. Check that a colour scheme set on the Replay cover does not leak to the screen under it | **Done** (sim 2026-11-28); note below; recording in session scratchpad — **waiting for owner** before L1 |
| **L1** `DriveLight` | Pure type + `Configuration`; `isDark(atStory:)` | **Done** 2026-11-28 (`DriveLight`, `DriveLightTests`: day / night / dusk / dawn / pair drop / −6° sides) |
| **L2** Wire | `ReplayViewModel.prepare` builds it; `Shown.isDark`; `ReplayView` passes it to `ReplayMapView` and the screen's colour scheme; crossfade from L0; seek/Reduce Motion rules; `replay.md` (Layout, Playback) says the drive's light | **Done** 2026-11-28 (player tests; DEBUG L0 toggles removed; crossfade fallback 0.5 s) |
| **L3** Device | A real evening drive replayed on an iPhone at 15× and 60× | **Done** for the PV row (**PV-55**); owner still approves the look on device |

### L0 note (2026-11-28, Simulator — Carodo L0 drive-light)

Sample evening drive (Củ Chi → Thủ Đức, 21:15), Replay at 15×, DEBUG toggles mid-play. Recording:
session scratchpad `l0-drive-light-v2.mp4` (and stills `l0-v2-*.png`). **iPhone pass still open** for
the owner (same toggles left in the Debug working tree until L1).

| What | Result |
|---|---|
| Hard cut (`overrideUserInterfaceStyle` + `preferredConfiguration`) | Map and chrome flip; **tile flash** visible while Standard reloads (muted dark ↔ default light). |
| Snapshot crossfade | **Chosen:** `UIView.drawHierarchy` still of the map (wheel + route included) pinned as a `UIImageView` over `MKMapView`, then fade out (~0.8 s) once tiles are ready. Not `MKMapSnapshotter` (wrong camera / no overlays). |
| Tile reload time (sim, mid-play) | `mapViewDidFinishLoadingMap` often **does not fire** on a style change. Fallback timer **~1.21 s** then the 0.8 s fade (cover up ~1.2 s, then crossfade). First open of the map: `didFinishLoadingMap` in **~0.075 s**. |
| Chrome (D3) | `.preferredColorScheme` on the Replay `fullScreenCover` darkens map + Liquid Glass together. |
| Leak | Close Replay after forcing dark: journey page stayed **light** (system appearance unchanged). |

**Ruling for L1/L2:** ship the snapshot-cover crossfade; do **not** wait only on
`didFinishLoadingMap` — start the fade on a short fallback (~0.4–0.6 s on device to tune, 1.2 s was
safe on the sim) or on finish, whichever first. Seek / Reduce Motion: cut (no cover). Remove the
DEBUG moon / crossfade buttons when wiring `DriveLight`.

## Part 2 — Arrival Summary

### What it shows

When the wheel has arrived and the camera is back over the whole route (the moment
`ReplayArrivalWatcher` calls `onArrived` today), a compact card takes the place of the chip slot
and telemetry over the transport row. Its lines come up one by one (about 0.15 s apart, opacity and
a small rise); Reduce Motion: all at once, opacity only. No title (no decorative headings), no
"credits" word.

| Line (if known) | Source | Example (EN; VI written in A0) |
|---|---|---|
| GPS distance and drive time | the page's figures (P2: GPS distance, never the odometer) | "21.2 km · 42 min" |
| Top speed | `Journey.maxSpeedMps` | "Top speed 64 km/h" |
| Provinces | the crossings the page had (as R.2C) | "Hà Giang › Cao Bằng" (2 or more only) |
| Climb | `ElevationSummary.gainM`, as the page shows it | "Climbed 482 m" |
| Badges earned on this drive | `BadgeRepository.unlocks(forTrip:)` | the badge's glyph and name, at most two, "+1 more" |

Then, in the transport row: **Play again** (the existing Play) and **Share card** (D6).

- Any Play, seek or scrub hides the card at once.
- VoiceOver: the card is one element read as a sentence when it appears (one announcement, at the
  end only).
- The figures are the page's: the card computes nothing the page already has, and reads only the
  badges itself (once, as Replay opens, beside the passages; not read → no badge line).
- Nothing while playing: the card exists only when stopped at the end.

### Slices

| Slice | Outcome | Done when |
|---|---|---|
| **A0** Spec + copy | `replay.md`: Arrival Summary under Playback (lines, order, when hidden, Reduce Motion, VoiceOver, Share card); the Layout line "Replay's way out to others is its video; the image card is shared from the journey's page" rewritten for D6; EN/VI strings with translator comments | **Done** 2026-11-28 (`LocalizationTests` green) |
| **A1** Data | `ReplayArrivalSummary` (value, `ViewModels/Replay`): built from what `JourneyDetailViewModel` hands over (figures, crossings) plus the trip's badges; unknown → line absent | **Done** 2026-11-28 |
| **A2** View | The card in `ReplayView` after `onArrived`; stagger; hides on Play/seek/scrub; Share card opens `ShareCardView` (D6) | **Done** 2026-11-28, reworked per D7 (`8b4e04a5`, `2d879e62`; device screenshots → PV-57) |
| **A3** Device | iPhone look and timing | **PV-57** waiting |

## Acceptance

- A drive at night replays on the dark map and chrome; a day drive on the light; a drive through
  dusk changes once, near civil dusk, with no flash; seeking across it sets the light at once.
- The person's appearance setting is unchanged everywhere outside Replay.
- No sun computation, no lookup and no state write per frame for either part.
- At the arrival the summary shows only known facts, one by one (all at once under Reduce Motion),
  and goes at the first Play, seek or scrub.
- Neither part appears in the video.
- Release build, no Developer gate; lint, warnings and tests pass.

## Files likely touched

- Create: `Carodo/Core/Replay/DriveLight.swift`, `CarodoTests/Core/Replay/DriveLightTests.swift`
- Create: `Carodo/Features/Journeys/ViewModels/Replay/ReplayArrivalSummary.swift` and its tests
- Modify: `ReplayViewModel.swift`, `ReplayPlayer.swift`, `ReplayView.swift`, `ReplayMapView.swift`
  (crossfade), `JourneyDetailViewModel.swift` (hand figures and badges)
- Modify: `carodo-ios/docs/specs/replay.md`; Journeys string catalog (EN + VI)

## Pending validations (add to `technical-debt.md` when a part lands)

| When | What |
|---|---|
| After L3 | Drive Light on an iPhone through a real dusk, 15× and 60×; no flash at the change (**PV-55**) |
| After A3 | Arrival Summary on an iPhone, Light/Dark, Reduce Motion (**PV-57**) |

## Implementation order

1. Owner approved this plan for code, D3 and D6 confirmed (2026-11-28).
2. L0 spike — **Done** (sim 2026-11-28); owner accepted → L1.
3. L1–L3 Drive Light — **Done** 2026-11-28 (one commit after lint / warnings / test; PV-55 open).
4. A0 → A3, one Arrival Summary commit (after lint / warnings / test). **Done** 2026-11-28.
5. Update `cinematic-replay.md` status rows.
