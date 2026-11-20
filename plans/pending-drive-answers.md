# Pending drive: answers that guess first

Status: Items 1–2 built (carodo-ios `a2bf91c`, 2026-11-18), waiting for the owner's iPhone test;
item 3 not started. Owner decisions so far: the copy
below (a, 2026-11-18); no habit learning that makes a drive sure by itself (b, 2026-11-18: it
goes against "the parked spot picks, never confirms"); "Don't keep this trip" while recording
confirms with the dialog Needs a look uses (decision 1, 2026-11-18); 300 m / 60 s as the starting
thresholds (decision 2, 2026-11-18); a dismissed link offer hides for that drive only (decision 3,
2026-11-18). Item 3 is shaped by real car drives: built after 1–2, committed only once tried in
a car (owner, 2026-11-18).

## Problem

On an Auto Mode drive that is not sure (`vehicle-detection.md`, Sure or pending), the answer sheet
gives its two largest buttons to the two "no" answers, while the answer that is right most often,
the guessed vehicle, is a small chip that looks already selected. "I'm not driving" and "Not me"
read as the same answer; one keeps the drive as a passenger trip, the other deletes it.

## Today (audited 2026-11-18)

- **Pending rule** (`DriveConfirmation.isPending`, `Core/Domain/Journey/…`): every Auto Mode start
  is pending unless linked car audio is seen while it records. Not tied to the garage holding a
  two-wheeler: one car, several cars or an empty garage alike.
- **Auto Mode start** (`docs/tracking.md`): GPS turns on only for a Core Motion `automotive`
  reading of medium confidence or better, and `DrivingDetectionEngine` needs 4 consecutive trusted
  moving fixes. A pending drive records quietly: no panel, no Live Activity, no toast.
- **Sheet** (`DesignSystem/Components/PendingDriveSheet.swift`): title, detail, vehicle chips
  (guess first, in Copper, tap confirms), then two `.bordered .large` buttons: passenger, and
  "Not me" (`role: .destructive`). Shared by the Map (`App/MainTabView.swift`, `copy: .recording`)
  and Journeys' Needs a look (`Features/Journeys/Views/Explore/NeedsLookSheet.swift`, `copy: .ended`).
- **Guess** (`Core/Tracking/PendingVehicleGuess.swift`): the session's vehicle, else the
  last-used motorized vehicle. It never guesses "passenger".
- **Signals already measured, logged only** (`Core/Diagnostics/DriveDiagnostics.swift` `logRide`):
  `fromParkedM` (first fix to where the previous drive ended, `JournalStore.leadInStart`),
  `walkBeforeS` (Core Motion walking in the 10 min before the start), `RideProfile` (stops, dwell,
  speeds). `DriveSessionManager.start(…fromParkedM:)` receives `fromParkedM` at the start and keeps
  it only as `missedStartM`.
- **Not me** (`DriveSessionManager.notMine`): stops GPS and discards the drive at once, no Undo.
  Needs a look confirms with a dialog first. **Docs disagree:** `vehicle-detection.md` says
  "with Undo for 5 s"; the code has none. Code wins; the spec is corrected in this change.
- **Car audio** (`Core/Connections/CarConnections.swift`): `unlinkedPort` is the car audio
  connected now and linked to no vehicle; `link(_:to:how:)` links it. A link connecting while a
  drive records makes it sure (rule 2). Linking is offered today only in Settings → Auto Mode
  ("Connected · No vehicle linked").

## Proposal

### 1. The likeliest answer leads

A pure `PendingAnswerGuess` (beside `PendingVehicleGuess`, which it uses for the vehicle) returns
`.drove(Vehicle?)` or `.passenger` from the signals above. Rule (a hypothesis, conservative: a
wrong "passenger" costs more than today's wrong vehicle):

- **Passenger first** only when the start was more than 300 m from where the previous drive ended
  **and** Core Motion read walking for 60 s or more in the 10 min before it.
- Otherwise **drove**, with today's vehicle guess. No previous drive, or no Motion access: drove.

Sheet, top to bottom (one layout for both moments, past tense once ended):

```
Who's driving?                                  (ended: Who was driving?)
<one line: what answering does>
[ I'm driving Honda ]          ← prominent: the guess (or "I'm a passenger" when it leads)
Another vehicle: (Kia Sportage) (City Cab)      ← neutral chips; hidden with one motor vehicle
[ I'm a passenger ]            ← bordered, a second line: "Kept, not in your driving figures"
  Don't keep this trip         ← small destructive text button
```

With an empty garage the prominent button is "I'm driving" (or the passenger one when it leads).
The Map chip's left half follows the guess too ("I'm driving Honda" or "I'm a passenger").

At the start the session has `fromParkedM`; `walkBeforeS` is read the way `logRide` reads it. The
guess is computed once when the drive starts (recording) or once per drive the sheet shows (Needs
a look) and never changes under the person's finger.

Before shipping, check the rule on the pulled databases in `drive-data/` (`ride` log lines against
each drive's answer): how many drives it would have put "passenger" first, and how many of those
were wrong. If the logs hold too few answered passenger rides, ship it and keep reading the logs.

### 2. Nothing asks while the car moves

Unchanged on purpose and written down: no sheet opens by itself during a pending drive; the chip
and the floating button only open it on a tap. The questions come after the drive, in Needs a look.

### 3. One answer that saves the next ones

When the person confirms a car (not a motorbike or a bicycle) on a recording pending drive and
`CarConnections.unlinkedPort` is connected, the recording panel that appears shows one offer:
"Link this car's audio to Kia? Next drives start sure." · **Link** · ×. Link calls
`CarConnections.link(_:to:how: .manual)` (the drive is already sure; the next ones will be).
× hides it for this drive only. Nothing is offered once the drive has ended (the port is gone); a
motorbike has no car audio, so its drives keep asking.

### Copy (decision a)

| Key (today's) | English | Vietnamese |
|---|---|---|
| title (recording / ended) | Who's driving? / Who was driving? | Ai đang lái? / Ai đã lái? |
| `Drive.pendingPassenger`, `Journeys.needsLookPassenger` | I'm a passenger / I was a passenger | Tôi là hành khách / Tôi đi với tư cách hành khách |
| `Drive.pendingNotMine`, `Journeys.contextNotMine` (in this sheet) | Don't keep this trip | Bỏ chuyến này |

Detail lines and the link offer are written in the change and shown in screenshots. Keys stay
(a catalog key is not stored data); only values change. Where `Journeys.contextNotMine` is also
used outside this sheet is checked first; if it is, the sheet takes a key of its own.

## Scope

In: items 1–3, the copy, the spec corrections. Out (non-goals): any rule that makes a drive sure
without the person or linked car audio (decision b); `RideProfile` in the guess (bus/metro shapes
stay logged only); the per-vehicle parked spot (rule 3, not built); "My other vehicle" and the
"Add your motorbike?" hint; any schema, API, permission or dependency change (none needed).

## Files

- `Core/Tracking/PendingVehicleGuess.swift`: add `PendingAnswerGuess` (pure, thresholds in a
  `Configuration`).
- `Core/Recording/DriveSessionManager.swift`: keep the start's `fromParkedM` and walk seconds for
  the guess (in memory; nothing new persisted).
- `Core/Tracking/AutoModeCoordinator.swift`: pass the walk seconds it already reads, if it does
  (to check; else read as `logRide` does).
- `DesignSystem/Components/PendingDriveSheet.swift`: the layout above; takes the answer guess.
- `DesignSystem/Components/LiveStatusLabel.swift` (the Map chip): the left half follows the guess.
- `App/MainTabView.swift`, `Features/Journeys/Views/Explore/NeedsLookSheet.swift`: pass the guess.
- The recording panel (`FloatingDriveControls` / `RecordingExpandedPanel`): the link offer.
- `Resources/Localization/Drive.xcstrings`, `Journeys.xcstrings`.
- Docs: `docs/specs/vehicle-detection.md` (While a pending drive records, After a pending drive,
  the Undo correction), `docs/specs/drive-recording.md`, `docs/specs/journeys.md` (Needs a look),
  `docs/specs/auto-mode.md` (where a link can be made).

## Tests

- `PendingAnswerGuessTests`: both sides of 300 m and of 60 s; no previous drive; no Motion; empty
  garage; the vehicle guess unchanged when drove leads.
- The link offer's condition (car vs motorbike, port connected or not) as a pure function, tested.
- `LocalizationTests` (English and Vietnamese, comments). Screenshots of the sheet, both moments,
  both guesses, Light and Dark, xxxLarge, Vietnamese (a simulator of our own, sample data).

## Acceptance

- The guessed answer is the one prominent button; no other control on the sheet is filled.
- "Don't keep this trip" is the smallest control and confirms before deleting, in both moments.
- A pending drive started 1 km from the last drive's end after 2 min of walking leads with
  "I'm a passenger"; one started at the last drive's end leads with the last-used vehicle.
- Confirming a car with unlinked car audio connected offers the link once; Link makes the next
  drive in that car sure at its start.
- `task lint`, `task warnings`, `task test` pass.

## Decisions for the owner

1. **Not me while recording: confirm or Undo?** Recommend the **same confirmation dialog** Needs a
   look uses (one mechanism, already built); Undo would need the discard deferred for 5 s in
   `DriveSessionManager`. The spec is corrected either way.
2. **Thresholds 300 m / 60 s:** recommend these as the starting hypothesis, tuned from the logs.
3. **Link offer dismissed:** recommend for this drive only (no new stored preference). Asking
   again on each car drive with that audio is the cost; a permanent "not now" would be a new
   UserDefaults key (P6/naming).

## Device checks still required

- `walkBeforeS` is available at an Auto Mode start in the background (Core Motion query while
  suspended-then-woken).
- The link offer on a real car's Bluetooth and CarPlay.
