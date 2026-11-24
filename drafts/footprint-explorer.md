# Footprint Explorer

Status: Draft (2026-11-24); D1–D29 approved as recommended, glow B (owner, 2026-11-24). Decisions: ADR 0015 (to be edited in place when the first code lands).
Plan: `plans/passport-footprint-explorer.md` (S0). Mockup: `design/mockups/passport/footprint-explorer.png`.

Every rule below is an approved decision (numbers in brackets, owner 2026-11-24); the spec is
Ready when "To decide" is empty.

## Purpose

The person's whole driving history as one dark, quiet map they can explore: opened from the
Passport's "Your Footprint", with its own period, layer and map style, and a three-figure summary.
The Map tab stays the person's own live map; the Passport no longer switches tabs to show history.

## Today

Nothing of the Explorer exists. The Passport's Footprint card (`PassportExplorationCard`) has an
All time / This year / This month picker, a cached MapKit still image and two figures (explored
area, new road / road driven); a tap on any of the three opens the Map tab focused through a
`MapIntent` with a "From your Passport" chip (`carodo-ios/docs/specs/passport.md`, section 2).

## Behaviour

### Passport section (replaces the card)

- A plain heading "Your Footprint" ("Những cung đường đã qua", today's string), no card ground,
  no period picker: the section is always All time [D4, S5].
- Under it, the all-time map as a **still image** (`JourneyMapSnapshotService`), in the page
  gutters, 4:3, corner radius as the page's other images [D10]. Always on the dark map, in Light
  and Dark alike [D13], drawn with the history glow (below) [D14, D27]; the veil fades into the
  map's own dark ground, not the page [D26]. One image serves both appearances.
- The redaction, framing and situations (no drive, no GPS route, everything private, failure with
  Retry) are today's (`passport.md` section 2, Map).
- Under the image: the explored area ("137 km²" over "Explored", with its (i)) and the road figure
  ("1,240 km" over "Road driven", Copper number), as today, All time only. They stack at xxxLarge.
- An expand symbol in a glass circle, bottom trailing (Apple's mark stays bottom leading); no text.
- The image is one button: it opens the Explorer on Routes with a zoom transition from the image.
  The explored area opens it on Footprint, the road figure on Discovery [D6]. VoiceOver: today's
  label, hint "Open the explorer" ("Mở bản đồ khám phá").

### The Explorer

- **Presentation:** a full-screen cover over the Passport with a zoom transition from the image,
  dismissed by Close (top leading) or a swipe down. It owns its own `MKMapView` (the third map
  screen of ADR 0015) and its own atlas; it never reads or writes the Map tab's state [D9].
- **Opens** on All time, Routes, the dark Standard map, Places off, framed on every drive [D7,
  D28]. Nothing is remembered between opens (no new UserDefaults key).
- **Map:** always dark (the map and its chrome, set in the environment of the cover only, never
  window-wide) [D13]. Map style cycles Dark Standard → Hybrid → Satellite. No location dot [D11].
- **Layers** (one popover, as the Map tab's): Routes, Discovery, Footprint, the same names and
  looks as the Map tab [D1]; under them the Places switch (Visited Places, below) [D15].
- **Routes look, the history glow** [D27]: a thin translucent Copper core over a faint wide Copper
  halo, no casing; tokens in `DesignSystem/Map`, glow B (halo 18 % at 8 pt, core 62 % at 2.2 pt;
  owner, 2026-11-24), confirmed on the iPhone with real history.
  Under the lines, one Charcoal dimming polygon (about 40 %) over MapKit's roads, on Routes only
  [D29]. Overlaps do not brighten with frequency (one stroke per style); frequency is Discovery's.
- **Discovery and Footprint** keep the Map tab's looks (Discovery solid, no glow: owner,
  2026-11-15; Footprint under its fog) [D3].
- **Controls column** (top trailing, glass): Layers, Map style, Fit. Fit frames every line of the
  current period, across the 180th meridian by leaving out the widest empty longitude gap; a
  framing at least 2 km across.
- **Periods** (the bar at the foot): All time, This year, This month, and a calendar segment for a
  custom range [D4]. A drive belongs to the period it started in (local calendar, half-open, as
  `PassportScope`). The custom range opens a sheet: From and To with a graphical month, Close and
  Done; the chosen range is written under the bar ("1 Sep – 24 Nov 2026"). A change refits the
  camera on the period's lines.
- **Summary** (above the bar, glass): GPS distance, Explored, the road figure: "Road driven" over
  All time, "New road" over any other period [D2, D5]. The drive count is in the VoiceOver label
  only. The road figure is hidden while any drive of the period waits for its count, and when it
  cannot be read; never a short sum. At xxxLarge the summary stacks into rows.
- **Switching period:** the old figures dim under a progress mark until the new ones are ready;
  never the old period's figures under the new label. An empty period shows one line, today's
  `footprint.empty.month` / `.year` copy, no figures, the camera stays.
- **Discoveries** (provinces reached, toll stations, tunnels): a collapsed row under the summary,
  expandable; driver only, by drive start, hidden while a count is pending [D18–D25]. May ship
  after S4.
- **A drive starts** (Auto Mode) while the Explorer is open: the Explorer closes so the recording
  panel shows [D8].

### Visited Places (off by default) [D15–D17]

On, the map shows a place only when every condition holds: a named saved place or a named
detected place; not private; not Home, Work, School or Family whatever its private setting; its
centre more than 500 m outside every private circle; at least one visit in the period by a drive
the person drove. Markers come from the design system (`PlaceMapMarker`), clustered as on the Map
tab. Unnamed detected places are left out.

## Data and privacy

- Reads only: the journal's display routes (`PassportGeometry.segments`, redacted around every
  private place: the pieces are never rejoined), the Footprint cells, `trip_new_roads`, places.
  No new table, column, key or setting; nothing syncs; nothing leaves the device.
- If the private places cannot be read, nothing is drawn and the Explorer says so; it never draws
  unredacted lines in their place.
- The snapshot cache is today's (Caches, never synced), keyed without the appearance.
- The Explorer is never on the Feed, a share card or a link (ADR 0007).

## To decide before implementation

- The dimming opacity (D29, about 40 %) and glow B's values: confirmed on the iPhone.
- Copy for the owner: "Custom" / "Tùy chọn", "Choose dates" / "Chọn khoảng ngày", "Fit to my
  drives" / "Xem toàn bộ các chuyến", "Open the explorer" / "Mở bản đồ khám phá".
- Whether the Discoveries row ships with S4 or later.

## Acceptance

- Simulator screenshots (Light and Dark system appearance, xxxLarge, Vietnamese) of the Passport
  section and the Explorer on all three layers, a custom range, a loading switch and an empty month.
- Tests: period edges (start inclusive, end exclusive, DST, New Year); figures equal the Passport's
  for All time; road figure hidden while pending; redaction failure draws nothing; a superseded
  load never fills the atlas; Visited Places filter on each condition, both sides of 500 m.
- Map tab unchanged (its screenshots before and after S2).
- Device: the glow intensities on the owner's real history; under 1 % CPU at rest with the
  Explorer open; memory over a long journal; first frame of the cover; period switching speed.
