# Auto Mode wake, detection GPS and battery audit — 2026-11-19

`carodo-ios` at `355dad3` (working tree also held unrelated weather/journey detail work; this
audit read only Location / Tracking / Motion / Recording GPS ownership and `docs/tracking.md`).
Audit only, read-only; **no code before the owner approves each finding**
(`AGENT_WORKFLOW.md`, Plan before code).

**Question (owner, 2026-11-19):** review Core Location services, Tracking Rule / Mode / Wake for
GPS and Motion — keep Auto Mode able to start on strong drive signals, cut battery when parked,
and explain why the Dynamic Island / status-bar **location arrow** shows while Carodo is not open
(and other apps do not). Compare open-source drive / tracking apps. Is the GPS engine too complex?

This file keeps apart **Today** (what the code does, with its file), **Proposed**, and **Assumed**
(not checked on device in this pass). Related prior work (do not re-litigate fixed items):

| Prior | What it covered | Relation |
|---|---|---|
| [`plans/gps-engine.md`](../plans/gps-engine.md) | Engine build + open field checks | Idle night battery still open |
| [`plans/gps-perf-audit.md`](../plans/gps-perf-audit.md) | Always / Map / MainActor cost after B1–B6 | Different axis (CPU/UI); standby design already judged sound |
| [`audits/2026-11-16-ios-location-runtime-audit.md`](2026-11-16-ios-location-runtime-audit.md) | Sensor ownership, one current-position, liveUpdates vs standard | F1–F4 fixed; this audit is **wake → detect → record** battery / indicator |
| [`plans/gps-accuracy-tiering.md`](../plans/gps-accuracy-tiering.md) | Recording GPS tiers, early-exit PV | Recording path; detection Best still separate |

**Status (2026-11-19 evening):** F1 **diagnosed on device** (owner). Persistent Location Island after
swipe-kill / while at rest was **orphan Core Location state** left after many Debug installs of the
same bundle — not a stuck Carodo detection window in the current process. **Restarting the iPhone
cleared it.** Launch reconcile for SLC/regions left by a prior process landed in carodo-ios working
tree (first `apply` / Auto Mode off at launch) — see `docs/tracking.md` Tracking modes. **§6
recommended balance** (Shortcuts/Driveline primary + OwnTracks-light detect) recorded from owner
discussion; awaiting approval of D3/D6 before behaviour code.

Owner observation that raised F1: phone **at rest**, Dynamic Island location arrow
(screenshot `~/Downloads/Ảnh màn hình 2026-11-19 lúc 20.37.54.png`); later: Privacy lagged after
swipe-kill; arrow survived until reboot.

## 1. Summary

Idle Auto Mode **by design** uses significant-change + geofences only; continuous Best GPS is
supposed to run only in `.detecting` or while a drive records. The location **arrow** (not the
recording blue **pill**) during detection with Always is intentional as of owner 2026-11-19
(`showsBackgroundLocationIndicator = false`). A **persistent** arrow while the phone sits still
was, in this incident, **orphan iOS location/session state** after repeated installs — reboot fixed
it. Short arrows during a real detection wake remain expected.

The GPS / Auto Mode stack is **appropriately complex**, not tangled: a four-mode machine with
earned wake filters. Cognitive load sits in wake policy (`WakeQuieting`, `DeparturePace`,
`ParkedCheck`, `WakeGate`, `EarlyExit`, shadow wayOut), not in a god location state machine.
`DrivingDetectionEngine` itself is ~80 lines.

| # | Finding | Severity | Confidence |
|---|---|---|---|
| F1 | Location arrow while phone at rest — orphan CL state after many installs | High (UX) → **resolved this incident** | Confirmed (owner: reboot cleared; multi-install) |
| F2 | Detection GPS always Best for the whole window (up to 120 s, optionally +120 s) | Medium | Confirmed in code |
| F3 | Wake-strategy docs claim “GPS only for automotive”; code opens GPS more often | Low (docs) | Confirmed |
| F4 | Significant-change / unclear motion still opens full Best windows | Medium | Confirmed |
| F5 | Detection policy layered beyond the 4-mode core (shadow B2, StillCheck, rich gates) | Low (maintainability) | Confirmed |
| I1 | Escalate accuracy only after strong composite signals (OwnTracks-style ladder) | Idea | — |
| I2 | Recording power tiers under thermal / low battery (Pilgrim-style) | Idea | Partly overlaps existing RecordingGPS / PV-9 / PV-17 |
| I3 | `CLVisit` as a third idle wake — already listed open in `tracking.md` | Idea | Leave open |

## 2. Architecture today (sensor ownership)

```
DependencyContainer
├─ TrackingModeController     → sole owner of TrackingMode / TrackingServices
│    └─ apply → LocationServicesControlling
├─ CoreLocationServices       → two CLLocationManagers
│    ├─ manager: SLC + parking + place regions
│    └─ detector: startUpdatingLocation only while .detectionGPS
├─ AutoModeCoordinator        → wake → WakeGate → detection → DriveSessionManager.start
│    ├─ DrivingDetectionEngine (4 trusted moving fixes)
│    ├─ DetectionWindow (pure: wakeGate, earlyExit, rollOut, wayOut shadow)
│    └─ MotionActivityQuerying (query on wake / once per window; follow only when recording GPS lowered)
├─ CoreLocationSource         → recording GPS + blue pill + CLBackgroundActivitySession
└─ DriveActivityController    → Live Activity UI only (no CLLocationManager)
```

| Mode | Continuous GPS | `allowsBackgroundLocationUpdates` (detection/recording) |
|---|---|---|
| `off` | none | — |
| `standby` | none (SLC + regions) | detection false |
| `detecting` | detector Best, no distance filter, `.automotiveNavigation` | detection **true**; pill **off** (arrow still shows with Always) |
| `recording` | session manager; standby keeps SLC only for relaunch | recording **true**; pill **on** |

Evidence: `TrackingMode.swift` (`TrackingModePolicy.services`), `CoreLocationServices.swift:65-68,78-89,287-300`,
`CoreLocationSource.swift:35-63`, `docs/tracking.md` Tracking modes + Wake strategy.
`project.yml`: `UIBackgroundModes` includes `location`.

**Motion:** not always-on for Auto Mode. `WakeGate` queries the last `lookbackS` (300 s) before a
significant-change opens GPS; window open queries recent activity and may end on `onFoot`;
`follow()` only while recording GPS is lowered for a stop.

## 3. Findings

### F1. Location arrow while the phone sits still

**Today.** Detection starts with:

```swift
// CoreLocationServices.startDetectionGPS
detector.allowsBackgroundLocationUpdates = true
detector.showsBackgroundLocationIndicator = false
detector.startUpdatingLocation()
```

Docs (`tracking.md`, Tracking modes): with Always, iOS then shows the **status-bar / Dynamic
Island arrow**, not the blue pill. Closing detection clears `.detectionGPS` → `stopDetectionGPS`
(`allowsBackgroundLocationUpdates = false`). Timeouts: `Task.sleep` for the window
(`TrackingModeController.scheduleTimeout`); every detection sample and foreground catch-up call
`expireDetectionIfDue`.

Recording path uses a **separate** manager with the pill on, and may keep
`CLBackgroundActivitySession` until `endDrive` even while paused (arrow/pill territory).

**Owner observation (2026-11-19 ~20:37).** Home screen, Dynamic Island location arrow visible,
Carodo not open. Owner: phone was **at rest**. Screenshot path above. Other apps did not show the
indicator. After swipe-kill, Privacy took a moment to stop showing Carodo as using location, while
the Island arrow could linger.

**Diagnosis (owner, same evening).** Cause was **orphan Core Location state** after installing the
app many times (Debug / reinstall churn on the same bundle id). iOS kept a location session (or
equivalent “in use” attribution) that outlived the process the owner expected. **Restarting the
iPhone cleared the Island arrow.** Not explained by Debug vs Release APIs (same location path),
nor by the widget / Live Activity (no `CLLocationManager` there).

**Impact (this incident).** False alarm for “Auto Mode GPS stuck hot in our mode machine”; trust
hit while the orphan lived. Battery cost possible while iOS still attributed location to Carodo.

**Proposed (after diagnosis).**

1. **No detection-threshold rewrite for F1** unless the arrow returns after a clean reboot with a
   single current install and a clear `mode to=detecting` without close in the log.
2. **Dev hygiene:** after heavy reinstall churn, reboot (or delete app → reboot → reinstall) before
   judging Location Island / Privacy “still using”. Note in device-testing / Auto Mode field notes.
3. **Optional hardening (only if it recurs without multi-install):** on first `apply` after launch,
   ensure detection GPS is stopped if mode is not `.detecting` (belt-and-braces against a stale
   manager); wall-clock `closeDetection` if `detectingUntil` expired — still useful, not proven
   needed for this incident.
4. Short arrows during a **real** detection wake remain by design (copy later if wanted).

**Tests.** None required to close this incident. If F1 returns post-reboot: PV-42 log pull as
originally written.

**Assumed.** Orphan was Carodo’s prior install(s), not another app; reboot cleared system-side
state rather than only flushing a UI cache (Privacy lag + arrow both gone after restart).

---

### F2. Detection GPS runs continuous Best for the whole wake window

**Today.** Detector: `desiredAccuracy = kCLLocationAccuracyBest`, no distance filter,
`activityType = .automotiveNavigation`, `pausesLocationUpdatesAutomatically = false`
(`CoreLocationServices.swift:65-68`). Window default 120 s (`TrackingRules.AutoMode.detectionWindowS`);
extension another 120 s when roll-out criteria hit (`DetectionWindow.Configuration.extensionS`).
Early exit (on since 2026-11-19) can close still windows after ~30–60 s + enough usable fixes.

**Impact.** Main Auto Mode battery cost when wakes open a window. Fruitless Best GPS at ~1 Hz for
tens of seconds adds up overnight if SLC or unclear motion fires often.

**Proposed.**

- (a) **Tiered detection accuracy (recommended spike):** keep Best only after first trusted speed
  or automotive motion; start window at `nearestTenMeters` or a modest distance filter after
  WakeGate opens. Measure miss rate on slow roll-outs (history: 2026-11-06 ~1 m/s for 71 s).
- (b) Shorter `afterS` / stricter earlyExit for `.significantChange` only (leave geofence /
  `departing` at 60 s). Device logs first (`wouldExitS`, `motion=`).
- Do **not** switch detection to `CLLocationUpdate.liveUpdates` in background (already rejected).

**Tests.** Unit tests on both sides of any new accuracy/filter threshold; replay / field: no
increase in missed Auto Mode starts on known slow departures.

---

### F3. Wake-strategy docs overstate how aggressive the motion gate is

**Today.** `docs/tracking.md` Wake strategy layer 3 and the flow diagram say motion must be
automotive before GPS. Code `RecentActivity.rest` (`MotionActivity.swift:118-127`) only **holds**
confident `still` / `onFoot` with no confident vehicle in the lookback; **unclear / no readings /
vehicle → open**. Geofence exit and `departing` **never** ask (`AutoModeCoordinator` / `TrackingModeController`).

**Impact.** Wrong battery diagnosis (“why GPS without automotive?”). Agents and future plans
mis-tune the gate.

**Proposed.** Rewrite layer 3 + ASCII flow to match WakeGate + “circle exit / departure always
opens GPS”. Point at `DetectionWindow.WakeGate` and the Auto Mode detection table (E).

**Tests.** Docs-only; Localization / behaviour unchanged.

---

### F4. Significant-change path can still open full Best windows

**Today.** Mitigations already in tree: stale delivery guard (`staleDeliveryS` 120 s,
`CoreLocationServices.swift:250-254`, commit trail 2026-11-19), `WakeQuieting` after drive /
fruitless windows, `WakeGate` for confident rest, `ParkedCheck` / `DeparturePace`. Residual: when
motion is unclear or gate does not hold, SLC still opens Best until earlyExit or timeout.

**Impact.** Indoor / home cell churn is the residual overnight cost if F1 is “many short detects”
rather than one stuck detect.

**Proposed.** After a night log pull: if many `woke reason=significantChange` without `motion=still`
and long `detection` lines, tighten gate or earlyExit for SLC only; keep `departing` never quiet.

**Tests.** Both sides of any new quieting / earlyExit numbers; update `tracking.md` table.

---

### F5. Detection stack is layered beyond the four-mode machine

**Today.** Modes + OptionSet are small (`TrackingMode.swift`). Extra: WakeQuieting, DeparturePace,
ParkedCheck, DetectionWindow (WakeGate, EarlyExit, rollOut, wayOut shadow), coordinator StillCheck,
shadow `logWayOut` motion query after confirm. Roughly 2.5k lines across Tracking +
`CoreLocationServices` + `MotionActivity`.

**Impact.** Harder to reason about the battery path. Shadow B2 adds queries/log without changing
recording yet. Not a reason to rewrite the mode machine.

**Proposed.** Keep mode/services core. Quarantine B2/wayOut as explicitly shadow in docs and code
layout comments; do not merge StillCheck into TrackingMode. Collapse only after field proof that a
gate is redundant (dates in comments are real misses — high risk to delete).

**Tests.** None until a gate is removed; then regression on the drive that motivated it.

---

## 4. Complexity verdict

**Appropriately complex** for background Auto Mode on iOS.

| Piece | Verdict |
|---|---|
| Four modes + one `apply` + two managers | Right-sized |
| `DrivingDetectionEngine` | Simple (confirm drive) |
| Wake filters with dated device failures | Earned complexity — keep until proven redundant |
| Shadow wayOut + dense logging | Cognitive overhang; quarantine, don’t merge into modes |

Compared to OSS (section 5): Carodo’s idle path matches OwnTracks’ Significant-while-waiting idea;
recording-only apps look “simpler” because they skip Auto Mode entirely.

## 5. Open-source comparison (sources for improvements)

Paths read 2026-11-19 under `~/code/oss/`:

| Project | Idle / waiting | Continuous GPS when | Complexity | Steal for Carodo? |
|---|---|---|---|---|
| **OwnTracks** `owntracks/ios` | Significant (+ visits); Quiet / Significant / Move ladder | Move mode (Best) | Complex (~930 LOC `LocationManager` + AppDelegate battery adapt) | **Primary model:** escalate/de-escalate whole modes; battery downgrade Move→Significant; adapt when stationary in a region |
| **pilgrim-ios** | No parked Auto Mode | While walk instrumented | Medium + Seek subsystem | Multi-signal stillness voting; in-session power tiers (accuracy + filter under thermal/low battery) |
| **OutRun** | Foreground idle still calls updates but BG off | Recording (BG + no filter) | Simple–medium | Background updates **only** while recording (Carodo already separates managers) |
| **Driveline** | No GPS Auto Mode; Shortcuts CarPlay/BT | Recording via `liveUpdates` + `CLBackgroundActivitySession` | Simple | Parallel strong start (Carodo already has `carodo://trip/start` / intents) — not a substitute for Always idle |
| **traccar-client** | Opaque Flutter SDK | Config: distance / interval / stopDetection | N/A in-repo | Knobs vocabulary only |

**Transferable lessons (ordered):**

1. Idle = Significant (+ regions), never continuous GPS — **Carodo already does this in standby.**
2. Escalate to Best only on strong composite signals; de-escalate when parked — OwnTracks ladder;
   Carodo escalate is abrupt (standby → Best detecting).
3. Motion-first cheap veto before GPS — Carodo WakeGate is a soft veto (rest only), not
   automotive-required.
4. Pill / BG flag only while a drive is open — Carodo recording yes; detection deliberately arrow-only.
5. Recording thermal/battery tiers — overlaps RecordingGPS / existing PVs; keep separate from idle.
6. Region exit debounce (OwnTracks ~3 s hold-down) — optional; Carodo already filters parked SLC.
7. Visits as third wake — already an open question in `tracking.md`; low priority vs F1–F4.
8. Do not copy Driveline’s “Shortcuts only” as the sole Auto Mode — misses drives without car audio.

## 6. Recommended balance (owner discussion 2026-11-19 evening)

**Direction to record:** hybrid — **Driveline for connected cars** + **OwnTracks-light for Auto Mode
idle**, not a full OwnTracks Move tracker and not “Shortcuts only”.

### 6.1 What is equal to which OSS

| How the person starts | Idle GPS cost | Closest OSS |
|---|---|---|
| CarPlay / Bluetooth **Shortcuts** (`StartDriveIntent`) — Auto Mode on or off | No detection window to *start*; recording GPS only while a drive is open | **Driveline** (start path). End still differs: Carodo never finishes on disconnect alone (P4) |
| Auto Mode **off** (or no Always), manual or Shortcut only | Standby services off — no SLC/geofence from Carodo | Driveline-like idle |
| Auto Mode **on** + Always | SLC + regions; Best only in `.detecting` after a wake | **OwnTracks Significant** while waiting; abrupt escalate to Best (not OwnTracks’ full Move ladder yet) |

Recording while a drive is open is the same class as OutRun / Pilgrim / Driveline regardless of
start trigger (continuous GPS + pill / hold).

### 6.2 Vehicle class does **not** gate the idle GPS path

A common memory: “the geofence / detect machinery is for two-wheelers.” **False in code.**

- `TrackingModePolicy.mode` is only `autoMode && always` (and session / detecting window). No
  `VehicleClass` check.
- **Motorbike** field drives (crawl-out, quieting, lead-in) are why the Always path is *tuned* and
  why it matters for people without CarPlay — not a switch that enables it.
- **Bicycle** is special only at *confirmation*: “Bike rides too” (shown only if the garage has a
  bicycle). Off → Core Motion `cycling` skips starting a drive (`AutoVehicleChoice`). It does not
  disable standby or detection GPS.
- A garage of cars only, Auto Mode on → still Always idle + detect. Same battery class as a
  motorbike garage on that path.

### 6.3 What to balance (do) vs what not to copy

| Do | Why |
|---|---|
| Keep **Shortcuts / CarPlay as the primary reliable start** in Auto Mode UX (sheet already has Start on connection; push it first for cars with audio) | Idle can stay light for people who live on automations; matches Driveline without deleting Auto Mode |
| **OwnTracks-light escalate** for detect (I1 / F2 / F4): Best only after strong signals (geofence / `departing` / confident automotive); SLC + unclear motion → tighter gate or short/coarse GPS first, then Best | Cuts the main Auto Mode battery residual without OwnTracks Move-all-day |
| Keep four modes; de-escalate hard to standby when the window ends (already) | Ladder idea without a new state machine |
| Product copy: Always = catch drives **without** car audio (motorbike, no Shortcuts); car + Shortcuts may not need Always | Person chooses the cost |
| Dev hygiene: no install-over while recording/detecting; reboot clears orphan Island (F1, PV-42) | Already in `device-testing.md` / `tracking.md` |

| Do **not** | Why |
|---|---|
| Replace Auto Mode GPS with Shortcuts-only | Misses drives with no CarPlay/BT automation |
| Finish drive on CarPlay disconnect (Driveline) | Breaks P4 |
| OwnTracks Move (continuous Best while “monitoring”) | Tracker product, not a drive journal |
| Gate Always idle on “has motorbike / bicycle in garage” | Cars without CarPlay still need the path; wrong product cut |
| Switch standby detection to `liveUpdates` | Already rejected for background wakes |

### 6.4 Complexity / battery one-liner (after the above)

The GPS engine is **appropriately complex**. It costs more battery than recording-only OSS **only
while Auto Mode + Always idle can open Best detection windows**. Compensate by **stronger
Shortcuts-first UX** and **stricter escalate** (OwnTracks-light), not by rewriting Core Location
or dropping Auto Mode for car-only garages.

## 7. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| D1 | Treat at-rest Dynamic Island arrow as a bug to diagnose before changing detect thresholds? | **Done this incident** — orphan CL after multi-install; reboot cleared. Reopen only if it returns on a clean boot |
| D2 | Accept short arrows during real detection windows (copy only)? | **Yes** — pill stays recording-only |
| D3 | Spike tiered / escalated detection (F2 + OwnTracks-light §6)? | **Yes as next behaviour slice** after optional night log; prefer escalate policy over only shortening 120 s |
| D4 | Fix Wake strategy docs (F3) in the same change as any detect tweak? | **Yes** — docs-only OK as a small approved slice alone |
| D5 | Full OwnTracks Move / Visits now? | **No** — escalate within four modes (I1); Visits stay open (I3) |
| D6 | Adopt hybrid balance §6 (Shortcuts primary + OwnTracks-light detect)? | **Recommended** — record as product direction; implement as slices under D3/D4 + Auto Mode sheet copy |

## 8. Suggested next slices (after approval)

1. **F1** — closed for this incident (PV-42 Done); reopen only post-clean-boot regression.
2. **F3 docs** — align Wake strategy with WakeGate (can ship alone or with D3).
3. **D3 / F2 / F4** — OwnTracks-light escalate for detection GPS (plan before code).
4. **D6 copy** — Auto Mode sheet / help: CarPlay first; Always when catching non-connected drives.
5. **I2** — recording power tiers only if separate from idle work.

## 9. Not audited here

- Instruments Energy on a physical iPhone overnight with Auto Mode on.
- Full StopDetector / wait-join / gap-healing behaviour.
- Live Activity update cadence (decoupled from GPS; prior PV-30).
- Map `showsUserLocation` / foreground `CoreCurrentPosition` (not the Island-while-home path).
- Whether Settings showed Carodo using location at screenshot time.

## 10. Sources read (this pass)

**carodo-ios:** `Core/Location/CoreLocationServices.swift`, `CoreLocationSource.swift`,
`Core/Tracking/{TrackingMode,TrackingRules,TrackingModeController,AutoModeCoordinator,DetectionWindow,WakeQuietingStore,DrivingDetectionEngine}.swift`,
`Core/Motion/MotionActivity.swift`, `Core/Recording/RecordingGPS.swift` (ownership only),
`docs/tracking.md` (modes, wake strategy, Auto Mode detection), `project.yml` (background modes).

**OSS:** OwnTracks `LocationManager.m/.h` + AppDelegate battery adapt; pilgrim
`LocationManagement.swift`, `WalkSessionGuard.swift`, `SeekStillnessDetector.swift`; OutRun
`LocationService.swift`; Driveline `LocationService.swift` / `LocationStreaming.swift`;
traccar-client `preferences.dart` / iOS Runner shell.

**Owner artefact:** Dynamic Island location arrow screenshot 2026-11-19 20:37, phone at rest.
