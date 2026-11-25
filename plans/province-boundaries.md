# Province boundaries on the device — Vietnam's 34 provinces from OpenStreetMap

Status: **Approved (owner, 2026-11-23): D1–D7 as recommended, S6 added. S1 done 2026-11-23**
(`carodo-geodata` `d4d81c1`, public at github.com/tuanngo/carodo-geodata: 34 features, 43,462
vertices, 909 KB; every administrative centre and inner point in its own province only; 45/45
Apple cache cells and 76/76 real trip ends match; KL-11). **S2 done 2026-11-23** (carodo-ios
`0314106`: `Core/Geodata/` `GeoLayer` + `BoundaryIndex`, latitude strips of 0.01°; a 230 km line
of 2,097 points matched in 163 ms in Debug on the Simulator, 4.1 s before the strips; decode
130 ms, index 35 ms; 2,863 tests pass). Next: S3. **Owner, 2026-11-23:** whatever draws a layer
on a map shows Hoàng Sa and Trường Sa as Vietnam's. **S3 done 2026-11-23** (carodo-ios `3be2dce`: `RouteProvinceSource`
matches every cell against `ProvinceBoundaries` first, a cell within 100 m of two provinces closed,
Apple only outside the boundaries; share card ends take Provinces Crossed's province first; replay
of 33 real drives: all resolved offline, 6 shown, no lookup; 2,868 tests pass; TD-90, PV-46).
**S4 data done 2026-11-23** (carodo-ios `78dd5ba`: `PassportAnalysis.namingEndProvinces`
names each drive's end on the boundaries, `Province.match` shared with Provinces Crossed; "New
province" shows again, on the owner's data TP. Hồ Chí Minh, 1 Nov, after Đồng Nai, Lâm Đồng and
Khánh Hòa on 30 Oct; 2,874 tests pass; `task warnings` not run, the disk was full: an incremental
build of the files touched showed no warning). **Next (owner, 2026-11-23): polish the Passport's
province presentation, waiting until the milestones work in the Passport is committed** (a lifetime list of provinces, the stamp row's order). **S5 done
2026-11-23, before the polish (owner)**: the web's privacy policy names OpenStreetMap
(carodo-app `bb69561`, section 4, dated 23 November 2026; not deployed); Settings → About →
Acknowledgements credits it with "© OpenStreetMap contributors" and links the copyright page and
`carodo-geodata` (carodo-ios `82fc487`; 2,874 tests, `task warnings` clean, which also covers S4). Narrows
[geodata-osm.md](geodata-osm.md) for provinces: the boundaries ship **inside the app**, so no server
and no download are needed (owner question, 2026-11-23). Tunnels and tolls stay in that plan.

## 1. Why

Carodo names provinces only from Apple's reverse geocoding, and Apple's answers may be kept
**7 days at most** (TD-2; `carodo-ios/docs/data-model.md#place-names-not-in-the-database`). So:

- the Passport cannot keep a lifetime list of provinces, and its "newest province" highlight is
  hidden (`carodo-ios/docs/specs/passport.md`, owner 2026-11-16: "a name kept for good comes with
  boundary data, not Apple's");
- Provinces Crossed needs the network and up to 40 lookups a drive, waits when offline or
  throttled, and can never look up a cell inside a private place;
- a province's identity is Apple's text (`Province.==` compares the name lower-cased), so a change
  in how Apple writes it ("Thành Phố" / "Thành phố") makes it another province.

Province boundaries we own answer all three: matched on the device, offline, nothing sent, and a
province code may be kept for good because it is our data, not Apple's.

The choices: a catalogue with a stable id per province, and bundled polygons; never keeping Apple's
answers for good (TD-2) nor matching its text against a hard-coded list.

## 2. What was checked (2026-11-23)

- **Apple already returns the new provinces.** The Simulator's place-name cache (`names-v3.json`,
  45 cells of the owner's drives) holds 4 provinces: "Thành Phố Hồ Chí Minh", "Khánh Hòa",
  "Thành Phố Đồng Nai", "Lâm Đồng". A cell at 11.47° N 108.82° E (the former Ninh Thuận) reads
  "Khánh Hòa" with ward "X. Phước Hà": the 2025 merger, as the owner said. Wards are commune-level
  ("X.", "P."), no district.
- **OSM has the 34 provinces.** Overpass, `admin_level=4` relations inside Vietnam: exactly 34,
  each with `name`, `name:en`, `ISO3166-2` and `wikidata` (data as of 2026-11-23 04:43 UTC).
  Nine are named "Thành phố …": Hà Nội, Hải Phòng, Huế, Đà Nẵng, Hồ Chí Minh, Cần Thơ, Đồng
  Nai, Bắc Ninh, Quảng Ninh; 25 "Tỉnh …". **Correct:** the July 2025 reform made six
  centrally-run cities, then the National Assembly made Đồng Nai one (from 30 April 2026), Quảng
  Ninh (from 1 September 2026, one press source) and Bắc Ninh (Resolution 39/2026/QH16, from
  20 September 2026): nine cities and 25 provinces (baochinhphu.vn, vietnamplus.vn, read
  2026-11-23). Apple agrees on Đồng Nai.

### 2a. Measured (local, scratchpad only; nothing committed)

Geometry of the 34 relations from polygons.openstreetmap.fr (OSM-derived, ODbL), simplified per
ring with Douglas–Peucker (not yet border-sharing), coordinates rounded to 1e-5°:

| Tolerance | Vertices | JSON | JSON zlib | Delta varint binary | Binary zlib |
|---|---|---|---|---|---|
| raw | 367,720 | 9.1 MB (GeoJSON) | | | |
| 25 m | 66,822 | 1.39 MB | 425 KB | 233 KB | 192 KB |
| 50 m | 43,377 | 900 KB | 284 KB | 161 KB | 132 KB |
| 100 m | 27,094 | 562 KB | 181 KB | 104 KB | 86 KB |

- **Agreement with Apple (50 m):** all 45 cells of the Simulator's place-name cache fall in the
  province Apple named; 0 disagree, 0 outside every polygon.
- **The owner's real drives (50 m):** the 76 ends of the 38 trips in the latest pulled database
  each fall in exactly one province (0 outside, 0 in two): Hồ Chí Minh 63, Đồng Nai 6, Khánh Hòa
  5, Lâm Đồng 2.
- **Cost:** 2.4 ms a point in plain Python without a bounding-box filter; Swift with the box filter
  is expected far below that (to measure in S2, not claimed).
- Not checked: how far the per-ring simplification opens slivers along shared borders (the
  near-border rule covers it; a border-sharing simplifier removes it, D7).

## 3. Proposal

### 3.1 The data

- A build script in the public `carodo-geodata` repository (D6; run by hand when boundaries
  change, never by the app or CI on a request path) fetches the 34 relations' geometry,
  simplifies them with shared borders kept (tolerance per D4), rounds coordinates and writes
  **one file**, `dist/vn-provinces.json`; S2 copies it into the app bundle as
  `Carodo/Resources/Geo/vn-provinces.json`. The build fails unless every province's
  administrative centre (its OSM `admin_centre` member) falls in it and in no other.
- Each province carries its **ISO 3166-2 code** (`VN-SG`, `VN-34`, …) as its identity, its
  Vietnamese and English names, its bounding box and its rings. The code is a name that is data
  (iOS invariant 8): once kept in the database or a backup it never changes.
- **Updates come with app releases.** Boundaries change rarely (the last reform: July 2025); a
  server and a download (geodata-osm.md §3) pay off only for many countries or for tunnels and
  tolls, and would make the first launch depend on the network. Recommend: bundle (D1).

### 3.2 The match (`carodo-ios`)

- `ProvinceBoundaries` (pure, `nonisolated`, in `Core/Domain/Places/`): loads the resource once,
  answers `province(at:)` by bounding box first, then ray casting
  (`docs/architecture.md#algorithms--one-per-problem`, "A point inside a shape": that row moves
  from "Reference" to built). Answers a code, or nil outside every polygon (sea, another country).
- **Near a border is unknown, never a guess:** a point within the simplification tolerance plus
  the fix's accuracy of an edge answers "near a border", so the chain takes the next fix.
- **Provinces Crossed for a route in Vietnam** tests the chain's cells directly (a 300 km drive is
  about 2,700 cells, each a box test against 34 boxes): no bisection, no lookup budget, no private
  place rule needed (nothing leaves the device). `ProvinceBisection` with Apple stays for a route
  outside the polygons (D2). The gap rule (`afterGap`, `isComplete`) is kept as it is.
- **Journey Detail's start and end province** come from the polygons too, so the page never shows
  Apple's spelling next to ours. The ward ("P. Tân Mỹ") stays Apple's, 7 days, as today.
- **The Passport** computes each drive's end province from `trips.end_latitude/end_longitude`,
  already in the database: the lifetime list and the "newest province" highlight come back with
  **no schema change** (D5). The highlight's spec line changes in `passport.md`.
- **Display names** come from the catalogue through `ProvinceName.display` ("TP. Hồ Chí Minh"),
  in Vietnamese and English by the app's language.

### 3.3 Shared with the layers to come (tunnels, tolls, countries)

Provinces are the first **geodata layer**; countries (S6), tunnels and toll stations
([geodata-osm.md](geodata-osm.md)) follow, and must not each bring their own pipeline (owner,
2026-11-23). What is shared, built once here:

- **One build pipeline** in `carodo-geodata`: one catalogue and one build step per layer, the same
  fetch, simplify, validate and write; a layer is a folder (`layers/vn-provinces/`), not a new script.
- **One file format** for every layer: a header (`format`, `layer`, `version`, `source`, `licence`,
  `builtAt`, `toleranceM`) and features, each with an `id` that is data (invariant 8), its names,
  its bounding box and a geometry typed `polygon`, `line` or `point`. Provinces use polygons;
  tunnels will be lines (with `lengthM`), tolls points.
- **One loader and one index on the device** (S2): a layer is decoded once off the main actor and
  indexed by bounding box; features are found near a point or along a stretch through that index.
- **Two queries, kept apart** (they answer different questions, AGENT_WORKFLOW "Reuse by
  meaning"): *which polygon contains this point* (provinces, countries) and *which line or point
  lies within this distance of the route* (tunnels at a GPS gap's ends, tolls passed). Both read
  the same index; each is named in `docs/architecture.md#algorithms--one-per-problem`.
- **Bundled or downloaded is a detail of where the file comes from:** a layer that grows too big
  for the bundle (many countries' tunnels) can later come from the server packs of geodata-osm.md
  in the same format, read by the same loader.

### 3.4 Licence (ODbL)

- "© OpenStreetMap contributors" with the ODbL link in Settings → About → Acknowledgements
  (`AboutView.AcknowledgementsView`, beside GRDB), English and Vietnamese.
- The bundled file is a derived database used publicly: it is offered under ODbL in the public
  `carodo-geodata` repository with the script that makes it (D6).
- No other data in the app is affected.

## 4. Decisions for the owner

- **D1 Bundle or server?** Recommend: **bundle**, updated with app releases. Server packs only when
  more countries or layers (tunnels, tolls) are taken on.
- **D2 Outside Vietnam:** keep Apple's bisection (7 days) as today, or show nothing. Recommend:
  keep Apple.
- **D3 Names:** a reviewed catalogue in the script (code, OSM relation, Vietnamese and English
  names); OSM gives only the geometry. Checked 2026-11-23: OSM's 34 names match the official
  nine cities and 25 provinces (§2).
- **D4 Simplification tolerance and format:** recommend **50 m, plain JSON** (900 KB in the
  bundle, about 280 KB in the download since the IPA is compressed): readable, diffable, decoded
  once off the main actor. A compact binary (161 KB) only if loading is measured too slow.
- **D5 Schema:** none in this plan (end province computed from end coordinates). Storing a
  derived `end_province` column or a `trip_provinces` table only if the Passport's computation is
  measured too slow on the iPhone (P6, later).
- **D6 Where the ODbL file is published:** a public GitHub repository, `carodo-geodata` (owner,
  2026-11-23), holding the build script, the catalogue and the built file; carodo-ios copies the
  built file in. No backend or web change.
- **D7 The script's tooling** (P6): a Python script with no package (what the measurement used;
  simplifies each ring alone) or mapshaper (npm; keeps shared borders, no slivers). Recommend:
  mapshaper, for the build script only; nothing at the app's runtime.

## 5. Slices

- **S1 Data** (`carodo-geodata`): the script, the reviewed catalogue, the built file committed
  (public OSM data, not a trace); the build checks that every catalogue code has a polygon and
  that each administrative centre falls in its own province and no other. Published under ODbL.
- **S2 Match:** `ProvinceBoundaries` with synthetic-polygon tests on both sides of an edge, the
  near-border rule, a point at sea and one abroad; a performance test (a long drive's chain).
- **S3 Provinces Crossed and Journey Detail:** the polygon source in front of the Apple one;
  replayed locally on `drive-data/` against Apple's cached answers (figures in the report, nothing
  committed); `docs/specs/journey-detail.md`, `docs/privacy.md` (fewer Apple requests),
  `docs/architecture.md` rows.
- **S4 Passport:** lifetime provinces and "newest province" back; `docs/specs/passport.md`;
  screenshots (Light, Dark, xxxLarge, Vietnamese).
- **S5 Acknowledgement** in Settings → About (the publication itself is S1).
- **S6 Countries** (added 2026-11-23, at the owner's question): country
  borders bundled the same way, matched by `ProvinceBoundaries`' point-in-polygon, so the countries
  a drive crossed ("VN → KH → VN" in Provinces Crossed) come from our data, not Apple's 7-day
  answers, and are kept for good. Source: **Natural Earth** admin 0 at 1:50m (public domain, no
  share-alike), the **Vietnam point-of-view** edition (Hoàng Sa and Trường Sa as Vietnam's), as a
  map shown in Vietnam must. The Passport gains "Countries driven" with a stamp per country, shown
  only from two countries. Not in S6: a World screen of its own, worth it only once
  people drive in many countries. Before building: confirm the point-of-view file's licence and
  size, and whether the OSM province polygons include the two archipelagos before any of them is
  drawn on a map (matching a drive does not depend on it).

Device checks: none for location behaviour (no tracking change); the Passport's computation on a
full journal timed on the iPhone (Release).

**PV-46 closed (2026-11-25, owner).** The 2026-11-20 car drives, replayed from the bundled boundaries
with no lookup: 85 km TP. Hồ Chí Minh → TP. Đồng Nai entered at minute 29, 94 km back entered TP. Hồ
Chí Minh at minute 78, both complete; the owner matched both moments and the names against the road.
The first detail page's time in Release was not taken for the provinces on their own: the Detail
open measured on the iPhone (independent review §9–§11) ran without a province source.

