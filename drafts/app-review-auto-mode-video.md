# App Review video: Auto Mode in the background

Status: script, not filmed. The video Apple's reviewer watches to see why Carodo asks for Always
location. Published at `https://media.carodo.app/review/carodo-auto-mode.mp4` (R2 `carodo-media`,
`review/`), linked from the App Review notes (`carodo-ios/docs/app-store/metadata.md`).

## What it must prove

1. Always is asked only when the person turns on Auto Mode, after Carodo says what it is for.
2. A drive records with **no tap**: Carodo is never opened from the moment the car moves until it
   is parked.
3. The trigger is location, not the car: no CarPlay, no Bluetooth, no Shortcut automation.
4. The drive is there afterwards, with its route and its start time before Carodo was opened.

Length: 60–90 s. Portrait, the iPhone's screen recording, MP4 (H.264), 1080p is enough. Captions
in English (the reviewer reads English), short, white on a dark band at the bottom; no voice, no
music.

## Before the drive

- [ ] **A fresh Always prompt.** iOS shows it once. Either a second iPhone with the TestFlight
      build, or delete and reinstall Carodo on this one: a reinstall erases its drives, so make a
      `.carodo` backup first (Settings > Data) and restore it after filming.
- [ ] Location While Using already given (onboarding), Precise Location on.
- [ ] Background App Refresh on for Carodo, Low Power Mode off.
- [ ] **iPhone not connected to the car:** Bluetooth off, CarPlay unplugged, no car audio linked in
      Carodo, no Carodo automation in Shortcuts. A linked car connecting can start a drive by
      itself and would hide what the video proves.
- [ ] A car in the Garage (one is enough).
- [ ] Do Not Disturb on, so no notification covers the screen.
- [ ] Route: a public road away from home, at least 10 min and 3 km, ending somewhere that is not a
      saved place. **A passenger holds the iPhone; the driver never touches it.**
- [ ] Auto-finish saves the drive 5 min after the car stops; plan to wait there.

## Shot list

| # | Clip | On screen | Caption | Keep |
|---|---|---|---|---|
| 1 | Screen recording | Map tab, Auto Mode button off. Tap it: the Auto Mode sheet. | Auto Mode records drives without opening Carodo. | 6 s |
| 2 | Screen recording | Turn on **Record drives automatically**. Motion & Fitness prompt: Allow. | Motion helps detect driving with less battery. | 6 s |
| 3 | Screen recording | The Always prompt: tap **Change to Always Allow**. | Always is asked only here, when Auto Mode is turned on. | 6 s |
| 4 | Screen recording | The sheet reads **On · Ready**; nothing listed as missing. | Auto Mode is ready. | 4 s |
| 5 | Screen recording | Swipe up to the Home Screen (don't force-quit Carodo). The clock is visible. | Carodo is not opened again until the car is parked. No CarPlay, no Bluetooth. | 5 s |
| 6 | Second camera or Home Screen recording | The car pulls away; the iPhone stays on the Home Screen or locked. | Driving. Nobody touches the iPhone. | 8 s |
| 7 | Cut | Black card. | 12 minutes later, parked. | 2 s |
| 8 | Screen recording | Home Screen, clock visible (12 min after clip 5). Open Carodo. | Carodo opened for the first time since the drive began. | 5 s |
| 9 | Screen recording | The drive on the Map (pending chip "I'm driving …"); tap to confirm. | Carodo found the drive by itself and asks only who drove. | 8 s |
| 10 | Screen recording | Journeys: the drive at the top, its start time before clip 8; open it: route, distance, time. | The whole drive, recorded in the background. | 10 s |
| 11 | Screen recording | Settings > Auto Mode, turn it off. | Auto Mode can be turned off at any time. Every feature works without it. | 5 s |

About 65 s. Clip 6 is optional: if it is filmed, it is filmed from the back seat, never the driver.

### If something goes differently

- **No pending chip** (the drive is already sure): skip clip 9. A car audio link was still there,
  which also makes clip 5's caption false: check the setup and film again.
- **Live Activity appears while driving:** something opened Carodo; film again. An Auto Mode drive
  started in the background gets its Live Activity only once Carodo is opened
  (`carodo-ios/docs/specs/drive-recording.md`, Live Activity).
- **No drive in Journeys:** read the log (Settings > Info & Feedback > Drive diagnostics > Show Log) before filming
  again; note what it says in `plans/technical-debt.md` if it is a fault.

## Privacy before publishing (P5)

The file is public. Before uploading:

- Crop or blur the map around the start and the end (at least 500 m, like a shared route's
  privacy trim), and any place or street name near them.
- No plate, house or face in clip 6.
- Nothing from the video goes in a commit; keep the edit files in `drive-data/` or the scratchpad.

## After filming

- [ ] Upload to `review/carodo-auto-mode.mp4`, check the URL plays in Safari without signing in.
- [ ] Check the notes still match the video (`metadata/review-information.json.example`).
- [ ] Restore the `.carodo` backup if the iPhone was reinstalled.
