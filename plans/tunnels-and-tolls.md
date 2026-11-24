# Tunnels and toll stations on a journey — bundled OSM layers, matched on the device

Status: **S1–S5 built and committed; the final whole-branch review done and its fixes committed
(carodo-ios `770ef82`, `3ae5783`, `5e42fac`, 2026-11-24).** Open: TD-91, TD-92, TD-94–TD-97, KL-12,
PV-47 (now also: a tunnel where GPS held, an urban underpass and twin bores, recorded on the
iPhone). Next, each its own plan: the Passport's year figures (`passageCounts`), fees on the server.
Earlier status: Commits:
`carodo-geodata` `f8d3604` (tunnels), `372306c` (tolls); `carodo-ios` `8663bff` (decode + bundle),
`519e387` (`NearRouteIndex`), `e8c9689` (`PassageAnalysis`), `c8534cb` (tunnel gaps), `332cfc5`
(`trip_passages`, `road_match`), `9b40e8a` (15 m margin, owner), `d88e47e` (Journey Detail: map,
timeline, cards; a tapped line zooms to its point, 5 km, owner). Implementation plan and ledger:
[tunnels-and-tolls-implementation.md](tunnels-and-tolls-implementation.md) (Task 9 and the final
whole-branch review left). Open: TD-91, TD-92, KL-12, PV-47. **Handoff (2026-11-23):** see the end
of this file. Approach 1 chosen,
`trip_gaps.status` value `tunnel` approved, the video plays along a tunnel (Q1), passages stored
for a year's figures (owner, 2026-11-23); `trip_passages` and `road_match` approved (owner, 2026-11-23). No code yet. Narrows
[geodata-osm.md](geodata-osm.md) for tunnels and tolls, as
[province-boundaries.md](province-boundaries.md) did for provinces: bundled in the app, no server.

## 1. Intent (owner, 2026-11-23)

When a drive passes through a tunnel or a toll station, the person sees it:

- **on Journey Detail's map**: the tunnel and the station as points of the drive;
- **in the route timeline**: "Through Hải Vân Tunnel", "Long Phước toll station · 14:14";
- **in the GPS gap**: a gap inside a tunnel is explained and drawn along the tunnel, so Replay and
  the video know where the car was, instead of a straight line or Apple's guess.

What matters now is *which* tunnel (and how the gap was filled) and *which* stations, *at what
time*, and whether the car slowed or stopped there (owner: "tùy theo trạm có bắt giảm tốc hay
không"). **Fees are secondary:** if ever, the server manages them by the published tariffs; not in
this plan.

Vietnam's data first; **global by construction**: a country without a layer shows nothing, so no
other country is ever wrong (owner).

## 2. Goals, non-goals, anti-goals

- **Goals:** two bundled layers (`vn-tunnels`, `vn-tolls`); a "near the route" match on the device;
  tunnel gaps filled from the tunnel's geometry, offline; each passage stored once
  (`trip_passages`) so a year's figures need no GPS; tunnels and stations on the map, the timeline,
  Replay and the video.
- **Non-goals:** fees and tariffs; a server or a download (geodata-osm.md §3 stays for later);
  suggesting a toll expense (a later slice may show a linked toll expense in the station's line,
  as a fill-up shows in its stop's); other countries' data; drawing the layers on the Map tab.
- **Anti-goals (a failure even if it works):**
  - a station the car did not pass (a parallel road, a ramp beside the mainline, an overpass)
    shown as passed: a wrong fact is worse than a missing one ("Unknown is not zero");
  - one passage shown twice (OSM splits a station into several clusters: QL51 below);
  - a toll time or tunnel shown to anyone but the person (share card, Feed, backend: P5, P9);
  - anything sent off the device to find them (P5, P7).

## 3. What was measured (2026-11-23, scratchpad only, nothing committed)

**Tolls**, Overpass, Vietnam: 968 elements (750 `barrier=toll_booth` nodes, 210 booth ways, 8
`highway=toll_gantry`); 416 carry a `name`; **8 carry a `charge`** (fees are not in OSM, so they
stay out). Booths clustered within 150 m: **403 stations**. Against the 38 trips of the latest
pulled database (closest fix within 40 m):

- the stations driven through match: Cầu Phú Mỹ, Long Phước, Quốc lộ 51, Dầu Giây, Xuân Lộc, Phan
  Rang, each 0–39 m from a fix;
- **the speed through a station varies**, as the owner said: Long Phước 3.5–6 m/s (nearly
  stopped), Phú Mỹ and Dầu Giây 8–10 m/s, Xuân Lộc once at 25–30 m/s without slowing and once down
  to 2.6 m/s;
- **Quốc lộ 51 matches twice** per passage (two OSM clusters ~35 s apart): one station, one line;
- **5 unnamed matches**, some at 30 m/s: a ramp booth beside the mainline, an open-road gantry, or
  a parallel road; not checked which.

**The built layer (S1, 2026-11-23, `carodo-geodata` `vn-tolls`):** 1,088 booths (newer data);
**288 named stations, 735 booth points, 92 KB**; 169 nameless left out. Two findings changed the
design: (1) an interchange's toll has booths on both ramps 0.5–2 km apart (12 such stations), so a
station keeps **every booth as a point** and is passed beside a booth, never inside a circle around
its ramps (the mainline between them passes none); (2) one plaza carries two names ("Phú Mỹ" and
"Cầu Phú Mỹ" ~20 m apart; "Quốc Lộ 51" and "Quốc lộ 51"), merged by case and by booths within 60 m,
one name fixed by hand (`rename`: Dầu Giây). Against the owner's drives (closest fix within 40 m
of a booth): each station **once per crossing**: Phú Mỹ, Long Phước, Quốc lộ 51, Dầu Giây, Xuân
Lộc, Phan Rang, Km133+770. **Answered (owner, 2026-11-23):** Quốc lộ 51 (31–36 m on all four
crossings) and Xuân Lộc on 30 Oct and 1 Nov (24–26 m at 30 m/s) were **not** passed: the car
stayed on the expressway, those booths are on the slip road beside it. **In doubt, nothing is
recorded**: a station counts within **15 m** of a booth (every real passage was 0–8 m); a later
confirmation by the person is possible, never a guess.

**`PassageAnalysis` on the pulled drives (S2, 2026-11-23, 40 completed drives, 30 m margin):** 21
passages, each station once per crossing: Long Phước always *slowed* (3.5–6.2 m/s, an ETC lane),
Phú Mỹ, Dầu Giây and Phan Rang *through* or *slowed* at 5–15 m/s, Km133+770 *through*, Xuân Lộc
*slowed* to 2.6–3.8 m/s on 20 Nov and *through* at 28 m/s on 30 Oct and 1 Nov (the question above);
Quốc lộ 51 left out at 31–36 m. Hầm Núi Vung found on 1 Nov (the straight gap's chord runs along the
tube); not on 30 Oct, whose gap began 230 m before the portal: S3's tunnel gap finds it. No passage
read *stopped*: every station here has open or ETC lanes.

**Tunnels**, the owner's two drives through one (north-bound on 30 Oct, south-bound on 1 Nov):
gaps of 127 s and 130 s, **2,047 m and 2,045 m straight**, at about 11.40° N 108.76° E (Khánh Hòa,
the former Ninh Thuận), stored `straight`: Apple Maps did not route them. **That tunnel is Hầm Núi Vung**
(Cam Lâm – Vĩnh Hảo expressway, CT.01): two one-way tubes of 2,229 and 2,227 m (a third,
`highway=construction`, is left out). The 30 Oct gap began ~230 m before the north-bound tube's
portal and ended ~70 m after its exit.

**The whole country's layer (S1, 2026-11-23, `carodo-geodata` `vn-tunnels`):** 2,344 tunnel ways on
motor roads, joined into tubes; **50 tubes kept, 28 tunnel names, 18.6 KB, 251 vertices**; 45 are
one-way. Left out: 1,973 tubes with no name and no ref (every one but a 306 m residential
underpass is shorter than 300 m) and 303 named ones under 300 m. Longest: Hải Vân (6,293 and
6,279 m), Đèo Cả (4,135, 4,134), Bình Đê (3,210, 3,209), Cù Mông (2,593, one tube in OSM), Núi
Vung, Mũi Trâu, Sài Gòn River (four tubes ~1.1 km), Tuy An, Thần Vũ, Dốc Sạn, Đèo Bụt.

## 4. Approaches (chosen: 1)

1. **Bundled layers built automatically from OSM tags (chosen).** `carodo-geodata` builds
   `vn-tunnels` (lines) and `vn-tolls` (points) from tags, its checks merging split stations and
   refusing duplicates; a near-the-route index on the device beside `BoundaryIndex`; tunnels and
   stations derived from the track when read, no schema change except the gap status. Small (tens
   of KB), offline, updated with app releases.
2. **A reviewed catalogue per station**, as the 34 provinces. Most exact, but 403 stations to
   review by hand, again on every OSM update. Rejected for V1; a short allow/deny list in the
   catalogue fixes the few wrong ones S1 finds.
3. **Server packs** (geodata-osm.md §3). The data is small and changes rarely; a download adds a
   network dependency at first use and a contract change. Kept for when fees live on the server;
   format 1 carries over unchanged.

## 5. Design

### 5.1 Data (`carodo-geodata`)

- Two layers beside `vn-provinces`, same build (`node build.mjs vn-tunnels`), same header,
  ODbL as the others. The README documents the two geometries format 1 already declares:
  `{ "type": "line", "lines": [[[lon, lat], …]] }` and `{ "type": "point", "point": [lon, lat] }`.
- **`vn-tunnels`**: ways with `tunnel=yes` on motor roads (`highway` motorway … unclassified and
  their links; not `building_passage`, not `culvert`), joined where consecutive ways share a node,
  one feature per tube (a twin-bore tunnel is two features, its two directions). Each feature: `id`
  (the first way, `way/123`), `name` (vi, en; `tunnel:name` before `name`, the road's `ref` when
  neither), `lengthM`, `oneway`, `bbox`, the line. **Kept from 300 m** (a gap's own minimum
  distance; shorter underpasses would crowd the timeline: our call, §7).
- **`vn-tolls`**: `barrier=toll_booth` nodes and ways (their centre), `highway=toll_gantry`. One
  feature per **station**: booths of one name (any case) within 2 km are one (an interchange's
  ramps, S1), stations whose booths stand within 60 m are one plaza, unnamed within 150 m are one;
  every booth is kept as a point (`points`, never a centre and a radius, S1). **Only named
  stations** in V1 (our call, §7). `id`: the lowest OSM id of its booths.
- **Build checks (write nothing unless all pass):** every feature named, ids unique, all inside
  Vietnam's box; no two stations with one name within 2 km (a split station); every tunnel at
  least 300 m; every coordinate rounded to 1e-5. Plus check points: the two real passages (the
  tunnel at 11.40° N, Long Phước) must match, kept as synthetic coordinates near, not on, the
  real track (P5: fixtures stay synthetic).
- These layers draw no boundary, so the Hoàng Sa / Trường Sa rule does not bind them.

### 5.2 The match on the device (`Core/Geodata/`)

- `GeoLayer.decode` reads `line` and `point` geometries (a `GeoGeometry` enum); `BoundaryIndex`
  keeps taking polygon features only.
- **A near-the-route index**, its own type beside `BoundaryIndex` (name chosen in the plan against
  the codebase's names): features filed in a grid of ~0.01° cells (points, and each line segment
  in every cell it reaches). Query: the features within `d` metres of a segment between two fixes.
  A route is a walk over its segments, each looking only at its cells: linear in the fixes, never
  every feature against every fix. Its row goes in `docs/architecture.md#algorithms--one-per-problem`.
- Loaded once, off the main actor, shared, like `ProvinceBoundaries`; a layer that cannot be read
  shows nothing (never "no tolls").
- **A station passed**: the drive's track (fixes and gap roads; joins and trim applied) comes
  within 15 m of one of its booths (owner, 2026-11-23: in doubt, nothing is recorded; real passages were 0–8 m, a slip road beside the expressway 24–36 m).
  Its **time** is the moment of closest approach, interpolated between the two fixes around it.
  Its **way through** from the speeds within 300 m either side: *stopped* (standing for 3 s or
  more: "stopped 35 s"), *slowed* (to under half the speed before it: "slowed to 15 km/h"), or
  *drove through*. One passage per station until the track has been 1 km away (a return later is
  a second line). Unknown when the fixes around it are worse than 50 m or a gap covers it.
- **A tunnel passed**: either a gap whose two ends lie near the two portals of one tunnel (5.3),
  or the track running within 30 m of the tunnel's line over at least 80 % of its length (a
  tunnel where GPS held, short or with repeaters).
- **Stored once, as derived facts (5.5)**: read by the year's figures ("tunnels and toll
  passages last year") without decoding a year of GPS. Matched with the person's own exact times:
  shown only back to them (P9's exception).

### 5.5 `trip_passages` — what a drive passed (owner, 2026-11-23)

The owner's reason: a year's count of tunnels and toll passages must not scan every track; the
tunnels and stations rarely change, only the passages add up.

- **One table for everything a drive passes along its route**: tunnels and toll stations now; a
  bridge, a pass or a border later is a new `kind`, never a new table. Not one generic
  `trip_metrics` / events table: facts of other shapes keep their own typed tables (one row per
  trip: `trip_weather`; geometry that changes the distance: `trip_gaps`), so columns keep their
  types and units and a year's count is one `COUNT`. What every derived table shares is already in
  one place: the `trip_enrichments` ledger and `DataOwnership` (derived). The rule goes in
  `docs/data-model.md`. Not named `*_events`: `tracking_events` is the tracking log.
- Columns: `trip_id` (cascade), `sequence` (order in the drive), `kind` (`tunnel`, `toll`: stored
  raw values, never renamed), `feature_id` (the layer's stable id), `layer_version`, `at` (UTC,
  exact), `way_through` (`stopped`, `slowed`, `through`; null for a tunnel, or unknown),
  `stopped_s`, `min_speed_mps`, `length_m` (a tunnel's driven length), `rules_version`. Primary key
  `(trip_id, sequence)`; an index on `(kind, at)` for a period's counts. **No coordinate and no
  name**: the name is the layer's, by `feature_id`.
- Written by a new enrichment kind, `road_match` (stored raw value), after a drive is saved and
  after its gaps are checked (a tunnel gap is a passage): offline, no lookup, so it never waits.
  Done again when its rules or the bundled layer's version change, or the track does (trim, merge,
  split), through the ledger as `weather` is.
- Local and derived like `trip_weather`: never synced, never in a backup; another device derives
  its own. Classified in `DataOwnership`; pre-release, added to `v1_initial` (iOS invariant 6).
- Journey Detail, Replay and the year's figures read the rows; only the gap's road comes from
  `trip_gaps`.

### 5.3 Tunnel gaps (`GapHealing`)

- Before asking Apple, each gap is checked against `vn-tunnels`: its start near one portal and its
  end near the other (within 150 m + the fix's accuracy, in the drive's order), the tunnel's length
  no shorter than 0.9 × the straight line and the time drivable (the 250 km/h cap). The road is the
  approach from the last fix to the portal, the tunnel's line, then the portal to the next fix.
- Kept as `trip_gaps.status = 'tunnel'` (approved), with its route and distance: the summary is
  re-derived as for `healed`. A tunnel gap asks Apple nothing, but it is filled in the gap pass,
  which runs as today (on screen, with the router; plan finding 2026-11-23); Apple still routes the
  others.
- `GapHealing.version` goes to 4: stored `straight` gaps of earlier versions are checked again
  against the tunnels (the owner's two drives must turn `tunnel`); `healed` gaps whose ends sit at
  a tunnel's portals are checked again too (the layer is more exact than Apple's route).
- `trip_gaps` is derived and neither synced nor in a backup (checked: no `TripGap` in
  `Core/Sync`, `Core/Backup`), so the new value reaches no other device or file.
- `TripGap.Status` gains `tunnel`; `v1_initial` is edited in place if it constrains the value
  (pre-release, iOS invariant 6); `docs/data-model.md` and `docs/tracking.md` (Gap healing) change.

### 5.4 What the person sees

- **Journey Detail map**: a tunnel's stretch of the route drawn as the tunnel (a distinct stroke,
  design system), with a small marker at its middle; a station as a small marker on the route.
  Both markers are new design-system markers, beside `StopMapMarker`, never drawn by hand; they
  give way to the ends and stops where they collide. A tap opens the same callout as a stop:
  "Long Phước toll station · 14:14 · stopped 35 s", "Hầm … · 2.0 km · 2 min · no GPS inside".
- **Route timeline**: a line per tunnel and per station, in time order with the stops; a stop at a
  station (a queue, the booth) is one line, the station's, not a stop and a station.
- **Replay** (in the app): a tunnel gap plays along the tunnel, drawn lighter as estimated like a
  healed gap, its name shown while the wheel is inside; a station passed shows its name as the
  wheel goes through.
- **Copy**: English and Vietnamese in `Journeys.xcstrings`, names from the layer (`vi` / `en` by
  the app's language), glossary terms added to `docs/copy-and-localization.md`.
- **The exported video** plays a tunnel gap along the tunnel too, with its name (public map
  data, not a guess); a healed gap stays a straight glide (owner, 2026-11-23, Q1).
- **Not shown** on a share card, the Feed, a GPX export, or anything sent.
- Settings → Acknowledgements already credits OpenStreetMap; its line names tunnels and toll
  stations too.

**Mockup approved (owner, 2026-11-23):** `design/mockups/journeys/tunnels-and-tolls.png`: the
tunnel's stretch drawn dashed as every estimated stretch (A), an arch glyph for a tunnel and a
barrier for a station on the stops' Charcoal disc, and the copy on the board.

## 6. Slices

- **S1 data** (`carodo-geodata`): the two layers, checks, README; report counts, sizes, the
  station merges, the unnamed and the real-drive matches (tunnel and stations) before S2.
- **S2 facts**: decode, the index, stations and tunnels passed (pure, `Core/Geodata/`), stored in
  `trip_passages` by the `road_match` enrichment; tests on both sides of each threshold; a replay
  over `drive-data/` (opt-in `DriveData` test) listing every passage, checked against §3. S3's
  tunnel gaps feed it, so S2 stores tolls and tunnels where GPS held; S3 adds the rest.
- **S3 tunnel gaps**: `GapHealing` + `tunnel` status + version 4; the owner's two drives become
  `tunnel` with ~2 km along the tunnel.
- **S4 Journey Detail**: markers, timeline lines, callouts, copy, `docs/specs/journey-detail.md`;
  screenshots Light/Dark, xxxLarge, Vietnamese.
- **S5 Replay and video**: the tunnel gap along the tunnel, names while passing;
  `docs/specs/replay.md`, `docs/specs/share.md`.
- Later, its own plan: the year's figures (Passport) reading `trip_passages`.

## 7. Our calls (the owner may overrule)

- Tunnels from 300 m only; stations named only; the starting thresholds in 5.2 and 5.3.
- Names never stored: `feature_id` only, the name read from the layer.
- A station with a stop in it is one timeline line.
- No suggestion of a toll expense in this plan.

## 8. Questions for the owner

- **Q1 The exported video across a tunnel. Answered (owner, 2026-11-23): as recommended.** Today a video plays the recorded fixes only: a healed
  gap is a straight glide (`ReplayTimeline.Roads.recorded`, docs/specs/share.md). A tunnel's line
  is public map data, not a guess. Recommend: the video plays along the tunnel too, with its name;
  a healed gap stays straight.
- **Q2 Schema:** the `trip_passages` table and the `road_match` enrichment kind (5.5, P6).
  **Approved (owner, 2026-11-23).**

## Handoff (2026-11-23)

- **Next: Task 9** of the implementation plan (Replay and the video): a `tunnel` gap plays along its
  tube under `ReplayTimeline.Roads.recorded` too (a healed gap stays a straight glide), and a chip
  names the tunnel or the station while the wheel passes (`ReplayViewModel.passing`, from
  `TripPassageStore.passages(forJourney:)`); `docs/specs/replay.md`, `docs/specs/share.md`. The
  approved board: `design/mockups/journeys/tunnels-and-tolls.png` section 4 (copy without "no GPS
  inside", owner). Screenshots on one `Carodo <task>` simulator, deleted at handover (AGENTS.md).
- **Then the final whole-branch review** (executing-plans): review package from `82fc487` to HEAD in
  carodo-ios and `fef2b27`..HEAD in carodo-geodata, the plan's Review Focus, the ledger's rulings
  (`carodo-ios/.superpowers/sdd/tunnels-and-tolls-implementation/progress.md`, git-ignored).
- **Later, its own plan:** the year's figures on the Passport, reading
  `TripPassageStore.passageCounts(kind:from:to:)`; fees by the published tariffs on the server.
- **Decisions taken with the owner on the way:** QL51 and Xuân Lộc's slip roads are not passages
  (15 m); no "no GPS inside"; a timeline line zooms to its point (5 km, a tunnel whole); one shared
  simulator for tests, at most one per session for screenshots (carodo-ios `32a4fa3`).
- Nothing is pushed.
