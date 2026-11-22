# GPX: export a journey, import drives

Status: Moved to `carodo-ios/docs/specs/gpx.md` (built 2026-11-22), which wins; this draft is history. Plan: [`../plans/gpx-import-export.md`](../plans/gpx-import-export.md).
Lands in `carodo-ios/docs/specs/gpx.md` with its first code. Builds on the decided GPX shape in
`carodo-ios/docs/specs/account.md` (Decided, GPX) and the three ways data leaves the device in
`carodo-ios/docs/specs/backup.md`.

Before TestFlight a tester must be able to take one drive out of Carodo to another app, and bring
drives recorded elsewhere (another app, a Garmin, an older phone) into the journal.

## Why GPX

GPX 1.1 (Topografix, 2004) is the one track format nearly every tool reads and writes: Strava,
Komoot, RideWithGPS, Garmin Connect, Google Earth, Gaia, OsmAnd, QGIS (OGR's GPX driver), GPS
Visualizer. It is plain XML, carries per-point position, elevation and UTC time, and lets each app
add its own data in a namespace that others ignore.

What it is not:

- **Not a backup.** A GPX has no vehicle, rider, edits, places, badges or fill-ups. The `.carodo`
  file stays the person's restorable copy; GPX is for other apps.
- **Not a promise every app wants a drive.** Strava accepts the file, but it is a place for
  human-powered activities: a drive uploaded there is a Ride or Run unless changed, and motorised
  activities get flagged off segments and leaderboards. Komoot imports it as a tour or route,
  RideWithGPS as a trip. Apple Maps reads no GPX.
- Alternatives set aside: FIT (binary, Garmin's; better for Strava, far more code), KML (Google
  Earth, weak on time), GeoJSON (no standard for time per point), TCX (fitness laps). Revisit only
  if a tester asks.

## Export a journey

Journey Detail → ⋯ → **Export GPX…** (Section with Report), for a journey with a drawable route.

- A small sheet: the file name, the point count and size, one switch **Hide start and end**
  (on by default: the person's privacy zone and private places, exactly as the share card cuts
  them), the line "The file shows where you drove, to the second." / "Tệp này cho thấy bạn đã lái
  ở đâu, đến từng giây.", and **Export** (the share sheet: Files, AirDrop, Strava, Mail…).
- Off by default would break P5: a GPX sent to another app is a shared route.
- **What goes in:** the journey as it shows, every recorded fix of the kept range (its trim
  respected, joined parts included). One `<trk>`; each recorded segment (a pause, a joined part) is
  its own `<trkseg>`, so no app draws a straight line across a wait.
- **Per point:** `lat`/`lon` (7 decimals), `ele` (when known), `time` (UTC, `Z`, milliseconds);
  speed and course in Garmin's `TrackPointExtension` **v2** (`gpxtpx:speed`, `gpxtpx:course`;
  Strava and most apps read it); horizontal accuracy in Carodo's namespace (`carodo:hAcc`).
  Invalid values are left out, never written as 0.
- **Per file:** `<metadata>` with the journey's title and its start time; `<trk><type>driving`;
  the trip id in `carodo:tripId` so Carodo knows its own file again (Import, duplicates). No
  vehicle name, plate, place names or narrative.
- **File name:** local date and time then the title, `2026-11-22 0815 Home to Office.gpx`;
  characters a file system refuses become `-`, at most 80 characters.
- Made only when asked, off the main actor, in a temporary file cleared after sharing; works
  offline and with no account. Nothing about it reaches a log or analytics.

## Extensions

Other apps ignore a namespace they do not know, so Carodo's fields never break a reader. The
namespace URI and element names are data (iOS invariant 8): never renamed once a build writes them.

| Namespace | Prefix | Where | Fields | Read by |
|---|---|---|---|---|
| Garmin `TrackPointExtension/v2` | `gpxtpx` | `trkpt` | `speed` (m/s), `course` (°) | Garmin, most track apps; Strava recomputes speed from positions |
| Carodo `https://carodo.app/xmlschemas/gpx/v1` | `carodo` | `trkpt` | `hAcc`, `vAcc` (m), `speedAcc` (m/s), `courseAcc` (°), `pressure` (kPa) | Carodo only |
| Carodo | `carodo` | `metadata` | `tripId` (UUID), `formatVersion` (1) | Carodo only |

Every field is written only when known. Not written: heart rate, cadence, temperature (no such
data); Garmin `GpxExtensions v3` (route colours, addresses); figures (distance, durations, speeds:
derived again on import, never trusted from a file). An XSD at the namespace URL is not needed to
read the file; one may be published with the web later.

## Import drives

Settings → **Data** → **Import GPX file** (a new group, below). The Files picker, `.gpx` only,
several files at once.

- **Each `<trk>` is one journey**, its `<trkseg>`s its segments. A `<rte>` (a planned route, no
  times) and `<wpt>`s are not drives and are skipped. A track needs at least 2 points with a time
  and a position, and a positive duration.
- **Points** are taken as the file gives them, sorted by time, with exact duplicates and invalid
  positions dropped and the GPS plausibility jump cap applied; the recorder's live filters are not
  run (another device already chose its fixes). Speed and accuracy come from the file when it has
  them (`gpxtpx:speed`, GPX 1.0 `<speed>`, `carodo:hAcc`), otherwise unknown, never invented.
- **The journey:** completed, `start_trigger` = `imported`, no end reason, sure (no "Is this you
  driving?"), time zone unknown (NULL: shown in the iPhone's zone), the name from `<trk><name>`
  when present, the vehicle the person picks once for the whole import (default: none). Its
  figures, route, places, weather and summary are derived as for a restored drive. It syncs to
  iCloud and is in the next backup like any drive.
- **Never on the Feed** (decision 4): an imported drive is never published, so a made-up file
  cannot reach others. Badges and the Passport count it (they are the person's own, ADR 0013).
- **Already in the journal:** a track whose `carodo:tripId` exists, or that overlaps an existing
  journey (trashed ones included) by half or more of the shorter, is skipped and counted.
- **Carodo's own file keeps its id:** imported on another iPhone or after a reinstall, the journey
  takes the file's `carodo:tripId`, so the same drive arriving later from iCloud or a `.carodo` is
  the same journey, never a second one. A foreign file's track gets a new UUID.
- **Accuracy unknown** is stored as unknown (`horizontal_accuracy_m` NULL, `TrackCodec` v3), never
  as an invented figure.
- **Result:** one line, e.g. "3 drives imported · 1 already in your journal · 1 without times" /
  "Đã nhập 3 chuyến · 1 chuyến đã có · 1 chuyến không có thời gian", with **Show in Journeys**.
  A file that cannot be read says so and imports nothing from it; files are all or nothing each.
- **Limits** (foreign bytes, `AGENTS.md`): at most 50 MB a file, 200 tracks a file, 200 000
  points a track (a 1 Hz drive of 55 h); refused before parsing (size) or while parsing (counts).
  External entities are never resolved.

## Settings: the Data group

New group between General and Privacy (decision 1):

- **Import GPX file** (new).
- **Backup & restore ›** (moved from Privacy).
- Later: **Export your data** (`account.md`), the archive with one GPX per trip from the same writer.

Footer: "Backups bring everything back. GPX files carry routes to and from other apps." / "Bản sao
lưu khôi phục mọi thứ. Tệp GPX mang lộ trình qua lại với ứng dụng khác."

## Acceptance

- A Carodo export opens in Strava, Komoot and QGIS with the right times, segments and speeds
  (manual check, synthetic route).
- Export → import on an iPhone without the original gives the same fixes (to the written
  precision), segments and figures within rounding; with the original, it is skipped.
- With **Hide start and end** on, no exported point lies within the privacy zone or a private
  place's region at either end.
- A damaged, truncated, huge or hostile file imports nothing and never crashes.
- Everything works with no network and no account.
