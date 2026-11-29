# Save a place from the Map

Status: Approved by the owner as recommended (D1–D4, 2026-11-29). Built: carodo-ios `43db5fe9` (simulator: lint, warnings, 3363 tests pass; screenshots Light, Dark, xxxLarge, Vietnamese). Device check still required: the long press, the location-marker tap, chips at a real place. Built differently from the plan: the new-place editor is made in `MapAtlasViewModel.placeOpening` (it already held the place repository and the search), not `App/AppDestination.swift`; the card is its own `NewPlaceCard` with a shared `PlaceEditingHeader`.

## Outcome

From the Map, the person saves a place of their own before ever driving there: where they stand
now, or a point they pick on the map, named by a nearby point of interest or by their own words.
The place then titles drives and counts its visits like any saved place.

User story: "I'm at a café I like. I open Carodo, tap my location, pick the café from the chips
and save. Next time I drive here the drive ends at *Café X* and its page shows my visits."

## Existing behaviour (files read)

- `Carodo/Features/Map/Views/MapAtlasView.swift`: the Map's controls. Top leading: Layers (or the
  pending-drive chip). Top trailing: one glass capsule with Auto Mode · Style · 2D/3D · Location.
  Bottom leading: the status line; bottom trailing: Recenter while a drive is live. One floating
  place sheet, `private enum PlaceSheet { case group, case card(AtlasPoint) }`. While
  `placeEditor` is set the controls hide, `PlaceEditPin` and `PlaceEditHint` show, the ruler
  (`PlaceRadiusRuler`) floats over the map, and the map's centre is written into the editor on each
  move (line ~503). A drive becoming live clears the editor (`.onChange(of: mode)`).
- `Carodo/Features/Map/Views/PlaceCard.swift`: a place's card. Its Edit Place reads an editor
  through the closure `editor: (UUID) async -> PlaceEditorModel?` and shows `editorPanel` (injected
  from `App/AppDestination.swift`, so the Map never names a Places view) under the pinned header
  `✕ · title · ✓` (`editingHeader`, `PlaceEditorSaveButton`).
- `Carodo/Features/Map/Views/PlaceSheet.swift`: `PlaceSheetScroll`, the Liquid Glass card above
  the floating bar; `isEditing` keeps it compact, unswipeable.
- `Carodo/Features/Map/Views/AtlasMapView.swift`: the `MKMapView`. Apple's POIs are hidden on the
  base map (`pointOfInterestFilter = .excludingAll`). `didSelect` ignores selection while editing;
  the user location is drawn by `AtlasMarkerView`. No long-press gesture today.
- `Carodo/Features/Places/ViewModels/PlaceEditorModel.swift`: a new place (`existing == nil`)
  already works: `role`, `centre`, `followsPerson`, `guess`, the radius rules, `save()` writing
  `source = .added`. Nearby chips (`loadNearbySuggestions`) run **only for a promotion** of a
  detected place without `poi_id`, around that place's fixed centre, first ring only.
- `Carodo/Features/Places/Views/PlaceEditorPanel.swift`, `PlaceEditorView.swift`: the panel
  (Type, Name, chips, Private, Delete) and the Settings → Privacy sheet (private places only).
- `Carodo/Core/Formatting/PlaceLabel.swift`, `PlaceMatch.place(atLatitude:longitude:in:)`: the
  smallest live place holding a point.
- `Carodo/Core/MapLookup/RememberedPOISearch.swift` (30 min memory of answers), `ProviderGate`
  (per-minute budget), `StopSearchRings` (`Core/Domain/Places/POICandidate.swift`).
- Docs: `docs/specs/places.md` (Today, Visits, Editing a place from the Map, Managing places),
  `docs/specs/navigation.md` (Places on the Map), `docs/specs/domain.md` (Nearby POI is never a
  check-in or a visit).

Today a public place cannot be added from the Map at all: Settings → Privacy → Private Places adds
private places only, and the Map's card only edits a place that already exists.

## How visits attach (no check-in)

Nothing new is stored. A visit is already *derived when read*: a drive whose end lies in the place
(`PlaceVisitLog`, the smallest live place holding the end). So a place saved from the Map:

- **counts past drives at once**: every drive that already ended inside its circle is a visit
  the moment it is saved (moving or resizing recounts, as today);
- **counts future drives** that end there, with how long the stay lasted;
- shows "No drive ended here yet" and dashes until the first one.

Being there without a drive is not a visit (domain.md, Nearby POI). That stays: a check-in of its
own is a separate product decision, out of this plan.

Two traps the plan handles:

1. **A place already there.** A named detected place (Carodo made it from a stop) is smaller than
   a new 75–150 m circle, so under "smallest wins" it would keep the arrivals and the new place
   would read 0 visits. → Opening at a point that a live place already holds opens **that place's
   card** instead of a new one (a detected place then saves by promotion, same row, visits kept).
2. **The same point of interest twice.** Picking a chip whose Apple id is already a live place's
   `poi_id` (within 300 m) → Save promotes or updates **that row**, never a second one.

## Proposed

### Entry points (where the "button" is)

Recommended (D1): no new button in the control capsule; two map gestures the system's own maps use,
both opening the same floating place card the Map already has:

1. **Tap the location marker** (your dot): the card opens as **New Place** at your position,
   centred under the edit pin, nearby chips already searching.
2. **Long press anywhere on the map**: a light haptic, the map eases that point under the pin,
   and the same New Place card opens there.

Both only while the Map is idle (no drive live, none pending): a driving surface invites no
interaction. VoiceOver: the location marker gets the action "Save a place here"; the long press has
an accessibility custom action on the map ("Save a place at the map's centre").

Alternative (D1 b): also a `plus` (`mappin.and.ellipse`) button in the trailing capsule, under
Location. More discoverable, one more control on a map that already has four.

### The New Place card

Same `PlaceCard` editing layout as Edit Place today (`PlaceSheetScroll(isEditing: true)`), so one
look for add and edit:

- header `✕ · New Place · ✓` (✓ Copper glass, disabled until the map has a real centre);
- map above: fixed pin, circle in the type's colour, the ruler on glass, "Move the map to put the
  pin on the place" at the top, the Map's controls hidden (all existing);
- panel: Type (Other first, then Home, Work, School, Family), Name with the **Nearby chips**,
  Private (off for Other; follows the type as today);
- defaults: type **Other**, radius **75 m** (D2), public, `source = added`.

The chips search around the pin, not a fixed centre: once when the card opens, and again when the
pin settles more than 150 m from the last search (the first ring's floor), at most 4 searches per
card (D4). Answers come through `RememberedPOISearch` and `ProviderGate`, so reopening asks Apple
nothing new and the per-minute budget holds. The nearest chip inside the circle fills an empty
name, as for a promotion; a typed name is never replaced.

After ✓: the card reads the place again (its visits, the drives it titles), the marker appears.
After ✕: nothing is written.

### Files to change and why

| File | Change |
|---|---|
| `Features/Places/ViewModels/PlaceEditorModel.swift` | Nearby chips for a new place: search around the draft's current centre; re-search rule and cap (D4). The promotion path stays as it is. A save that meets a live place with the same `poi_id` within 300 m updates that row (trap 2). |
| `Features/Map/Views/MapAtlasView.swift` | `PlaceSheet.newPlace(...)`; open it from the two entry points; idle only. |
| `Features/Map/Views/PlaceCard.swift` | Show the editing layout for a place not saved yet (title "New Place", no Delete). If the file passes ~150 lines of body for the new state, the new-place variant becomes its own view (Files and views rule). |
| `Features/Map/Views/AtlasMapView.swift` | Long-press recogniser (idle, not while editing) → coordinate; selecting `MKUserLocation` → callback; the user marker's accessibility action. |
| `App/AppDestination.swift` | `newPlaceEditor(at:)` closure: `PlaceMatch` on live places first (trap 1: an existing place opens its card), else `PlaceEditorModel(existing: nil, role: .other, centre:)`. |
| `Resources/Localization/Map.xcstrings`, `Places.xcstrings` | "New Place", the accessibility actions, en + vi with comments. |
| `docs/specs/places.md` | Today, Managing places, a new "Saving a place from the Map" section, visits note. |
| `docs/specs/navigation.md` | Places on the Map: the two entry points. |

No schema change, no API change, no new permission, no dependency (P6 untouched). Places already
sync to iCloud with centre, radius and name encrypted.

### Tests

- `CarodoTests/Features/Places/PlacesTests.swift` (where the editor is tested today): a new place loads chips around its centre; moved 149 m → no new search,
  151 m → one; the cap; a typed name is kept; the nearest-inside pick; offline → no chips, no error.
- Same file: save with a `poi_id` a live place already holds within 300 m updates that
  row (same id); 301 m away → a new row.
- `AppDestination` / a small pure helper: opening at a point inside a saved place → that place; in a
  named detected place → promotion of it; in nothing → a new place.
- `PlaceVisitLogTests` regression: a place saved over past drive ends counts them at once.
- `LocalizationTests` for every new line. Synthetic coordinates only.

### Acceptance

- Idle Map: tap the location marker → New Place at your position; long press → New Place there.
  Neither while a drive is live or pending.
- Save with a chip → marker on the map with the POI's symbol, name kept, card shows visits from
  past drives ending inside, or "No drive ended here yet".
- Opening on an existing place opens its card; saving the same POI twice never makes two rows.
- Screenshots (own simulator, `Carodo save-place`): New Place card Light, Dark, xxxLarge, Vietnamese;
  with and without location allowed.
- `task lint`, `task warnings`, `task test` pass after the last change.
- Device check still required: the long press and the location-marker tap on a real iPhone, chips
  at a real place, the haptic.

## Non-goals

- Check-in or visits without a drive; arrival/departure monitoring; a new permission.
- Showing Apple's POIs on the base map (they stay hidden: the Map is the journal's).
- Search by name (a search field) — possible later slice.
- Merging places (`places-merge.md`).

## Owner decisions

- **D1 Entry points.** (a) Tap the location marker + long press, no new button **(recommended)**:
  the system's own map idioms, no extra chrome. (b) (a) plus a `+` in the capsule. (c) Only a `+`.
- **D2 Default radius for a place from the Map.** 75 m **(recommended)**: a shop or café is a
  building; 150 m (today's default) swallows the neighbours and their unnamed stands. The ruler
  still offers 50 m–1 km.
- **D3 A place already there.** Open that place's card **(recommended)**, versus always a new place.
- **D4 Chips when the pin moves.** Re-search on settle beyond 150 m, 4 per card **(recommended)**,
  versus only once at open with a "Search here" chip.

## Assumed, not checked

- `MKUserLocation` selection can be caught in `didSelect` with `AtlasMarkerView` without a callout
  flash (checked on the simulator in the slice).
- A long press does not fight MapKit's own gestures (pan, zoom, the 3D tilt); MapKit's own long-press
  is off since POIs are excluded.
