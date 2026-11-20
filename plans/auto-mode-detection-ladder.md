# Auto Mode detection ladder — cheap while waiting, Best only briefly when a drive is likely (2026-11-19)

Status: **Approved by the owner 2026-11-19 (D1–D5 as recommended).** Step 0 (baseline, no code)
runs from the owner's drive on 2026-11-20 07:00; S1 starts after its numbers are read.
Source: [`audits/2026-11-19-ios-auto-mode-battery-audit.md`](../audits/2026-11-19-ios-auto-mode-battery-audit.md)
F2, F3, F4, I1; OwnTracks `owntracks/ios` read 2026-11-19. No coordinates in this file.

## Outcome

Auto Mode spends Best GPS only when a drive is likely: a weak wake (a significant change) first
listens cheaply (coarse location + Core Motion) and climbs to Best only on a strong sign; a strong
wake (leaving the parking circle or a saved place, a departure at vehicle pace) goes to Best at
once, as today. Never a continuous tracker ("Move" mode): standby stays significant changes and
regions.

User story: as a driver with Auto Mode on, my phone lasts the day as if Carodo were not
installed, and my drives still start on time, motorbike included.

## What the code does today (files read)

- `Core/Tracking/TrackingMode.swift`: four modes; `TrackingModePolicy.services` — standby
  `[significantChanges, parkingGeofence, placeGeofences]`, detecting adds `.detectionGPS`.
  `ParkedCheck.verdict` holds a significant change inside the **parking circle** (radius + accuracy
  capped at the radius). Saved places are not checked.
- `Core/Location/CoreLocationServices.swift`: one manager for significant changes and regions; a
  second (`detector`) for detection GPS: `kCLLocationAccuracyBest`, no distance filter,
  `.automotiveNavigation`, no automatic pause, background updates on, no blue pill. A delivery over
  `staleDeliveryS` (120 s) is not a wake; `DeparturePace` turns a fast one into `.departing`.
- `Core/Tracking/TrackingModeController.swift`: `wake` → `WakeQuieting.admits` → for a
  significant change only, `holdWake` (Core Motion lookback) → `open` (window of
  `detectionWindowS` = 120 s, one extension of 120 s when rolling, `expireDetectionIfDue`).
- `Core/Tracking/DetectionWindow.swift`: `WakeGate` (lookback 300 s; only a **confident rest**
  holds: still or on foot with no vehicle reading), `EarlyExit` (a still window closes after
  ~30–60 s with enough usable fixes), roll-out join, `WayOut` shadow.
- `Core/Tracking/DrivingDetectionEngine.swift`: confirms on 4 trusted moving fixes at ≥ 12 km/h;
  "trusted" needs a Doppler speed above `speedTrustFactor` × its accuracy: **GPS only** (a Wi-Fi or
  cell fix reports speed −1).
- `Core/Tracking/AutoModeCoordinator.swift`: wires `holdWake`, reads window fixes for the lead-in
  (`leadIn source=window`), Core Motion queried on wake and once per window.
- `docs/tracking.md` Tracking modes and Wake strategy: the Wake strategy text still says motion
  must be automotive before GPS; the code opens on unclear motion (audit F3).

Evidence so far: the 2026-11-19 log (17:13–19:25, the rest erased by a reinstall): 5 windows
(2 `leftParking`, 3 `significantChange`), 2 confirmed in 3 s and 27 s, 1 fruitless timed out at
121 s with the phone still. Too little for a battery figure: Step 0 measures it.

## OwnTracks, what transfers

| OwnTracks | Here |
|---|---|
| Significant mode while waiting (SLC + Visits) | Standby already is this |
| Move mode (continuous Best) | **Not taken**: Carodo needs a drive's start, not a track |
| Mode chosen by region enter/exit | Taken as: the wake's **strength** chooses the rung |
| Battery downgrade Move → Significant under X % unplugged | Taken: low battery / Low Power Mode keeps weak wakes on the cheap rung |
| Adapt: stationary inside a follow region → Significant | Taken: a significant change inside a **saved place** is held like the parking circle |
| Visits | Not now (minutes late; a later idea to re-anchor the circle) |

## Proposal

```
standby (unchanged)       significant changes + parking circle + places · no GPS
   │ WEAK: significantChange (not departing), WakeGate did not hold
   ▼
rung 1 "listen" (new)     detector at kCLLocationAccuracyHundredMeters, distance filter 25 m,
   │                      + Core Motion live updates (the coprocessor), at most listenS = 60 s
   │ climb when any: automotive ≥ medium · moved > max(150 m, 2 × accuracy) from the delivery ·
   │                 a trusted speed ≥ 3 m/s (if a GPS fix happens to arrive)
   │ close early when: Core Motion still/on foot for 20 s and nothing moved
   ▼
rung 2 "confirm"          today's window: Best, 4 trusted fixes, early exit, one extension
   ▲ STRONG goes straight here: leftParking, leftPlace, departing
   ▼
recording (unchanged)
```

Why rung 1 keeps a location stream: after a significant change the app has ~10 s in the
background unless it receives location updates; a coarse stream keeps it running on Wi-Fi/cell,
far cheaper than GPS. It still shows the location arrow (any background updates do). Rung 1 never
confirms a drive (no Doppler speed) and its fixes never feed the lead-in (rung 2 fixes only).

Slices, each its own commit after approval:

- **S1 Places are parked spots (smallest, first).** A significant change inside a saved place's
  circle (radius + accuracy capped, the same rule as `ParkedCheck`) is held:
  `woke reason=significantChange parked=1 place=1 distM accM`. Leaving the place stays a strong
  wake (its region exit). Files: `CoreLocationServices` (the check over `places`), `TrackingMode`
  (`ParkedCheck` reused, no copy), tests both sides of the edge.
- **S2 The listen rung for weak wakes.** `TrackingServices.detectionListen` beside
  `.detectionGPS` (one detector, its accuracy and filter switched by the controller);
  `TrackingModeController` opens rung 1 for `.significantChange`, rung 2 for the rest, climbs on a
  `DetectionWindow.Listen` verdict (pure, `now` injected). `AutoModeCoordinator` starts Core
  Motion live updates only for rung 1 and stops them when it ends (`[weak self]`). Log: `mode
  to=detecting rung=listen woke=…`, `detection rung=confirm climbedBy=motion|moved|speed
  listenS=…`, `detection end=listenClosed listenS=… motion=…`.
- **S3 Low battery.** While Low Power Mode is on, or the battery is under 20 % and not charging:
  rung 1 for weak wakes lasts at most 30 s and a fruitless one counts double in `WakeQuieting`;
  strong wakes unchanged (never miss a real departure). Read once per wake (`battery` is already
  logged). Log: `rung=listen lowPower=1`.
- **S0' docs (with S1):** audit F3: rewrite Wake strategy layer 3 and its flow to the code (gate
  holds only a confident rest; circle and departure never ask), plus the ladder table.

## Acceptance criteria

1. **Battery (Step 0 vs after S2, same iPhone 17 Pro Max, Debug build, unplugged, Auto Mode on, a
   normal day + night):** Best-GPS seconds from weak wakes per 24 h drop by ≥ 70 %; total
   detection seconds (both rungs) do not rise. Measured from the tracking log (`windowS`,
   `listenS` by `woke`).
2. **No missed or later starts:** every Auto Mode drive in the week after S2 starts by the same
   wake as before; for drives started from a weak wake, the time from the wake to `driveStarted`
   rises by at most 20 s (median), motorbike included. A drive Auto Mode misses fails the slice.
3. Tests on both sides of every new threshold (`listenS`, the climb distance, the 3 m/s speed,
   the 20 s still close, the place edge, the 20 % battery), the climb and close transitions, and
   no Core Motion updates left running after a rung ends.
4. `task lint`, `task warnings`, `task test` pass; `docs/tracking.md` table updated per slice.

Check that the steps can reach 1: Step 0 tells how many Best seconds come from weak wakes. If weak
wakes are under a third of Best seconds, S2 cannot move the total much: S2 is then reconsidered
before it is built (S1 and S3 stand alone).

## Step 0 — baseline from 2026-11-20 07:00 (no code)

Build `67f697d` on the iPhone (installed 2026-11-19 23:05). Auto Mode on, the phone as usual,
unplugged except overnight charging as normal.

1. Drive as usual from 07:00 (Auto Mode, no manual start); note each departure's time and the
   vehicle (car or motorbike) in a line each.
2. In the evening: `task pull-db`, then the agent reads per day: windows by `woke` reason;
   confirmed vs `timedOut` / early-closed; sum of `windowS` per reason; `woke … quiet=1`,
   `parked=1`, `stale=1`, motion-held counts; per drive, wake → `driveStarted` seconds; `battery`
   lines at start and end.
3. Do not reinstall during the day (a schema change erases the log; an install over a running
   window can leave the Island mark, `docs/tracking.md`).

## Non-goals

- A continuous tracking mode, or Best GPS while parked.
- `CLVisit`, `CLMonitor`, a new permission or background mode, any schema change.
- Changing the confirmation rule (4 trusted fixes at 12 km/h) or the recording GPS tiers.
- Copy changes (the Auto Mode help line about the brief arrow is a separate decision).

## Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| D1 | Weak wakes listen first (rung 1), strong wakes go straight to Best | **Yes** |
| D2 | A significant change inside a saved place is held like the parking circle (S1) | **Yes** — leaving the place still wakes by its region |
| D3 | Low battery / Low Power Mode shortens weak-wake listening only, never strong wakes (S3) | **Yes**, threshold 20 % unplugged |
| D4 | Order: Step 0 → S1 + docs → S2 → S3, each measured before the next | **Yes** |
| D5 | If Step 0 shows weak wakes are a small share of Best seconds, drop S2 | **Yes** |

## Risks and assumptions (not checked yet)

- Assumed: `kCLLocationAccuracyHundredMeters` in the background keeps the app running without
  powering GPS most of the time (Apple documents lower accuracy as cheaper; the share of GPS use
  is iOS's choice). Checked only by Step 0 vs after.
- A motorbike Core Motion reads as still, on a weak wake, climbs only by the 150 m move: up to
  ~30–60 s later Best; the lead-in from the parking spot covers the missed metres (`GapHealing`).
- Coarse fixes jump indoors (Wi-Fi changes): the climb distance takes twice the accuracy, and a
  climb that finds nothing is a fruitless window for `WakeQuieting` as today.

## Relevant files / docs

`Carodo/Core/Location/CoreLocationServices.swift`, `Core/Tracking/{TrackingMode,TrackingModeController,DetectionWindow,AutoModeCoordinator,TrackingRules,WakeQuietingStore}.swift`,
`Core/Motion/MotionActivity.swift`; `docs/tracking.md` (Tracking modes, Wake strategy, Auto Mode
detection), `docs/operations/device-testing.md`.

Constraints: P1 (no network on the path), P5 (no coordinates in logs: distances to 10 m),
iOS invariant 3 (deterministic, `now` injected, hysteresis), resource rules (Core Motion updates
stop with the rung that started them).
