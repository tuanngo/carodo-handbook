# Place card: names on the Map, the card, its visits

Status: Approved (2026-11-19). Steps 1–3 done on `feat/map-look` (carodo-ios `d213e19` names, `70ee211` card, `0a21202` naming from the card; simulator only). The card's figures come from the visits page already read (no `firstAt` was needed). After the owner's first look (2026-11-19): the card fits its content on the sheet's own glass ground, says "A place you stopped" and where the place is when Apple named nothing, and one sheet serves the group list and the card. Step 3 gives the card Find Nearby Places and Rename. Open: Save place (a detected place made a saved one) and Edit place, which touch how two places on one spot are kept; the owner decides.
[`design/mockups/journeys/place-card.png`](../design/mockups/journeys/place-card.png) (source
`design/mockups/source/place-card.html`). Follows `map-layers-legibility.md` step 4 (the Places
switch, carodo-ios `55edceb` on `feat/map-look`); built on that branch or on main once merged.

## Problem

Places will be used to find a stop again, and the Map shows them badly for that:

- A place says nothing until tapped: the marker is a symbol, the name only in the callout.
- The callout is MapKit's, with SwiftUI lines hosted inside (`PlaceCalloutAccessories`,
  `CalloutHost`). It opens oversized: reproduced on the simulator 2026-11-19, a blank band above
  the title row, the callout three times its height. The lines are measured (`sizeThatFits`) before
  the view is in a window, and MapKit lays the callout out from that. Two earlier sizing fixes are
  in the code's comments (a blank screen-tall callout; accessories lost on reopening).
- The drives at a place are two steps away: the callout's button, then the visits page.
- A detected place cannot be given the person's own name: only an Apple point of interest can be
  picked (Find Nearby Places), and that name is Apple's, cached 7 days.

## Today (audited 2026-11-19)

- Markers: `AtlasPlaceView` (`Features/Map/Views/AtlasPointMarkers.swift`), an image per kind from
  `MarkerImageCache`; detected places cluster (`AtlasPlaceClusterView`), saved ones never;
  `displayPriority` by visits (step 4).
- Names: `Place.shownName` (`Core/Formatting/PlaceLabel.swift`) already prefers `name` (the
  person's) over `poi.name` (Apple's, from `POINameCache`); the marker's label falls back to the
  cached area, then the category, then "A place you stopped" (`MapAtlasViewModel.placeMarker`).
- Category: `place.poi?.category`, Apple's `MKPointOfInterestCategory` raw value, when Apple matched
  a point of interest; `POICategoryStyle` maps 13 of them to a symbol and a name, the others draw a
  pin with no kind. Never stored (data-model.md, Place names).
- Offline: the same callout, never MapKit's default; only Apple's name and the address may be
  missing. Visits and figures are the device's own.
- Visits: `PlaceVisitSummary` (count, latest, its zone) per place, computed off the main actor
  (`MapAtlasViewModel.visitSummaries`); the visits page (`PlaceVisitsPage`, `AppRoute.placeVisits`)
  lists every arrival, a row opens `AppRoute.journey`.
- `places.name` is documented as the person's own only (places.md, Naming); a detected place's
  is NULL today. No schema change is needed to store one.

## Decided (owner, 2026-11-19)

- **C**: names under the markers on the Map, and a tap opens a place card (a sheet) in place of
  MapKit's callout.
- Figures: **Visits · Last · First**.
- The card lists the **three** latest visits, then "All N visits".
- **Rename (a)**: a detected place stays detected with the person's own name in `places.name`.
  Only the name is edited there (type, radius, privacy stay in the place editor).
- Open in Maps: later (nice to have), not in this plan.

## Proposal

### 1. Names under the markers

- At street level (the map under about 3 km across) each place's marker carries its name under it,
  in the marker's image (one image per name and look, `MarkerImageCache`), the same text VoiceOver
  reads. A group carries its first member's name (by `displayPriority`, then visits) and
  "+N more". Wider out, markers only, as today.
- The label shares the marker's `displayPriority` and collision frame, so MapKit drops a once-visited
  place's name and marker together rather than letting labels overlap.
- A name is at most one line, cut short at about 18 characters (the card shows it whole).
- Light and Dark (Discovery's dark map included): the label has a halo of the map's ground, as
  Apple's labels do.

### 2. The place card

- A tap on a place (or a row of `PlaceGroupSheet`) opens the card: a sheet with a medium and a large
  detent over the Map, in place of MapKit's callout. The tapped marker grows (selected look) and the
  map slides so it stays above the card. Closing the card deselects it.
- Medium: symbol, name, what it is · area (a Private area badge for a private saved place); the
  three figures; the three latest visits (date · time, "From <origin> · km · duration"), each opening
  that journey's Journey Detail (`AppRoute.journey`); "All N visits"; Rename and Save place for a
  detected place, Edit place for a saved one.
- Large: every visit, newest first (the visits page's content), so the card and the page are one
  surface on the Map. The visits page stays for the places reached from elsewhere (Journeys).
- Figures: `PlaceVisitSummary` gains the first arrival (`firstAt`), computed in the same pass.
  Home and Work say "Arrivals" instead of "Visits".
- Unknown is not zero: the journal unreadable hides the figures and the list (no "0 visits").
- Removed from the Map tab: `PlaceCalloutAccessories` and `MapCalloutFit` usage there. Journey
  Detail's map keeps its callouts for now (its oversize bug is recorded as debt, below).

### 3. Rename a detected place

- Rename on the card opens one text field on the card. It starts **empty**; Apple's name, or the
  area, is only its placeholder. Save writes `places.name` through `PlaceRepository.save` (sets
  `ck_pending`, syncs to iCloud as every place edit). The name then wins everywhere `shownName` is
  read: the marker, the card, journey titles, the visits page, offline.
- Saving text equal to the Apple name shown stores nothing: Apple Map Data is cached only
  (ADPLA Attachment 6 §2.5, data-model.md); the person's own typing is theirs. Clearing a name
  returns to Apple's, the area, or "A place you stopped".
- The place stays `source = detected`: its marker, clustering and Discovery rule are unchanged.

## Non-goals

- Open in Maps (Apple Maps directions to the place).
- Journey Detail's point callouts (same MapKit callout; a later pass).
- A place search on the Map.
- Changing how places are detected or named by Apple.

## Files

`Features/Map/Views/AtlasPointMarkers.swift` (label in the image, cluster label),
`Features/Map/Views/AtlasMapView.swift` (selection → card, no callout),
`Features/Map/Views/MapAtlasView.swift` (the sheet), a new `Features/Map/Views/PlaceCard.swift`,
`Features/Map/ViewModels/MapAtlasViewModel.swift` (the card's model, rename),
`Core/Domain/Places/PlaceVisitLog.swift` (`firstAt`), `Resources/Localization/Map.xcstrings`,
`Previews/Map/PlaceCard+Previews.swift`. Docs: `docs/specs/navigation.md` (Places on the Map),
`docs/specs/places.md` (Naming a detected place), `docs/design-system.md` (Map markers, the place
callout row becomes the card).

No schema, API, permission or dependency change.

## Acceptance

- Street level: every shown place has its name under it; colliding ones give way by priority with
  their marker; nothing overlaps. Wider out: markers only.
- A tap opens the card at the right size on the first tap, Light and Dark, xxxLarge, Vietnamese.
- A visit row opens that journey's Journey Detail; back returns to the Map with the card.
- Rename: a typed name shows on the marker, the card and journey titles, survives a relaunch and
  offline; an untouched Apple name is not stored (test: `places.name` stays NULL).
- Tests: `firstAt`; the label and cluster label; rename stores the typed name, not Apple's
  unchanged, and clearing returns to the fallback; the card's unknown state.
- Device: the Map at rest under 1 % CPU with labels on (Instruments), panning not slower than before.

## Steps (one commit each, proven)

1. Names under the markers.
2. The place card (callout removed on the Map tab), with `firstAt`.
3. Rename on the card.

## Debt to record

- Journey Detail's callouts share the oversize-on-first-open bug (`CalloutHost` measured before the
  view is in a window); fixed when that map gets the card or a measured host.

## Polish v2 (2026-11-19, accepted; carodo-ios `92db6ef`, `c8e1f7d` on `feat/map-look`)

Mockup [`design/mockups/journeys/place-card-v2.png`](../design/mockups/journeys/place-card-v2.png)
(source `design/mockups/source/place-card-v2.html`). Approved by the owner:

- Nothing boxed inside the sheet: figures flat between hairlines, visits as rows with hairlines,
  Details (address, coordinates, radius) as label and value rows.
- The card and the group list open at medium however short, drag to large; one presentation for
  both (an item sheet closed and opened again between them, and the card came up at full height).
- Visit row: day and time on one line, "From … · km" under it; "All N visits" beside the title.
- A selection tick when a place or a group is chosen (owner, on the iPhone: the tap felt dead).
- A group splits in one tap: the map zooms straight to its members (1 km floor), and lists them
  without leaving its zoom when no zoom would split them (owner: two places took several taps).
- Later: the route glyph in a visit row (the owner: the row needs only the drive's facts for now);
  the visits page's map header is its own step.

## Handoff: Save place and Edit place (2026-11-19, not built)

Left for a new session. Analysis and a recommendation, for the owner to decide.

**What exists.** `places.source` is `suggested`, `added` or `detected`; `name` is the person's own
only. Rename (step 3) already gives a detected place a lasting name without making it saved. The
place editor (`PlaceEditorView`, Places feature) edits radius, type (role or Private area), name and
Private, and is opened only from Settings → Places. Every saved place's circle is an Auto Mode
geofence: iOS watches 20 regions per app, one is the parking spot, so the **oldest 19** saved places
are watched (carodo-ios `docs/tracking.md`, Place geofences).

**Should a detected place be saveable from its card? Yes, but as a promotion, not a copy.**
- Saving makes sense when the place has a role (Home, Work, School, Family) or must be private:
  roles name drives ("Home → Work"), privacy hides route ends. A name alone no longer needs it
  (Rename).
- A copy (a new `added` row on the same spot) is the wrong shape: two circles on one spot, visits
  go to the smaller one (`PlaceMatch`), the detected marker sits under the saved one, and the group
  lists both. The duplicates seen in real data (three "X. Hàm Thuận Bắc") show the cost already.
- **Recommended: promote in place.** The same row (same id, so its visits, journey titles and Apple
  `poi_id` stay) changes `source` from `detected` to `added`, with the role, name, radius and
  privacy chosen in the editor. Its marker becomes a saved marker on every layer, never grouped.
- Cost to name to the owner: a promoted place takes a geofence slot. With the oldest 19 watched,
  promoting many stops leaves new ones unwatched, never Home or Work if those were saved first. The
  editor could say so past 19 (a line, not a block).
- Detection must not re-detect a promoted spot: it already skips cells inside an existing place
  (`docs/specs/places.md`, Finding frequent places); check that holds for a promoted row.

**Edit place for a saved place:** the same editor on the existing row. No open question.

**How to open the editor from the card** (a feature never shows another's views): a route the App
layer resolves, e.g. `AppRoute.placeEditor(Place.ID)` pushed on the Map tab's stack, or the
`AnyView` builder pattern already used for Find Nearby (`AppDestination.Models.placeNearbySheet`).
The editor needs a "promote" entry: `PlaceEditorModel(existing:)` with a detected place, saving it
as `added` with the same id. Persistence: a change of `source` on one row, no schema change; iCloud
syncs it as any place edit (check the conflict rule for a row whose `source` changed on one device).

**Decisions for the owner:**
1. Promote in place (recommended) or copy.
2. Which entry: the card's "Save place" for a detected place only, "Edit" for a saved one.
3. Whether the editor warns past 19 watched places.

**Also seen, separate from the card:** several detected places on one spot, all but one with no
visits (each end goes to the smallest circle holding it). Worth a look at merging detected places
that overlap, in the detection code, not the Map.

## Step 5 plan: Save place and Edit place (2026-11-19, accepted; carodo-ios `7230737` on `feat/save-place`)

**Changed at approval (owner):** the editor works on the Map itself, not in a sheet over the card:
the card becomes the Places editor's panel (`PlaceEditorPanel`, shared with Settings), and the Map's
own map is moved under a fixed pin (as in the Places editor, chosen over dragging the marker), the
circle drawn in points from the map's scale, the map's controls hidden. Points 2 and 4 below are
replaced by this; the rest stands.

The owner chose the recommendation above: promote in place. Audited on `main` at `2a46cf0`.

**Audit.**
- `docs/specs/places.md` already says it: a detected place "is the same row as any place: keeping
  it, or giving it a role, makes it a saved place". Nothing builds it yet.
- `PlaceEditorModel(existing:)` keeps `existing.source`, its hidden-circle offset and its radius.
  A detected place's offset is **0** (`PlaceDetection.place`): promoted as private with it, the
  hidden circle would sit on the real centre. A detected radius is 25–100 m; a saved one is 50 m
  to 1 km.
- `GRDBPlaceRepository.save` keeps `created_at`; `places()` orders by it and `PlaceRegion.watched`
  takes the first 19. A place detected months ago and saved today would outrank Home saved last week.
- `regionChanges()` reads `source`, so Auto Mode watches a promoted place at once. Marker ids are
  the place id (`footprint.place:<uuid>`), the same before and after.
- iCloud: a place is last-write-wins as any edit; `source` is a field like the others.

**Proposal.**
1. *Card, detected place:* **Save Place** (full width, `bookmark`) above Find Nearby and Rename.
   *Card, saved place:* **Edit Place** (`pencil`) where those buttons are.
2. Both open the Places editor in a sheet over the card, through an App-layer builder
   (`AppDestination.Models.placeEditorSheet`, like `placeNearbySheet`): Map never names Places' views.
3. *Promotion* (`PlaceEditorModel(promoting:)`): title "Save Place"; role starts at Other (the
   person picks Home, Work…; their privacy defaults follow); the name is what the card shows;
   radius `max(its own, 50 m)` (100 m once private); a hidden-circle offset drawn as for a new
   place; Save writes `source = added`, same id. The editor's Delete is not offered.
4. *Edit* from the card: the same editor as Settings, Delete included; after a delete the card closes.
5. *Repository:* a save that turns `detected` into a saved place sets `created_at` to that moment,
   so the watched 19 are the 19 saved first.
6. *The 20th:* the editor says in its footer, when this place would be past the 19 watched: "Auto
   Mode watches your first 19 places; leaving this one won't start a drive."
7. After a save or a delete: the card reads its page again, the markers reload, the journal
   re-titles (`appState.journalDidChange()`).

**Not in this step.** Merging overlapping detected places; a saved place back to detected ("Remove
from Saved" deletes it, as in Settings); choosing which 19 are watched.

**Tests.** The promoted place: id, source, offset non-zero, radius floor, private floor; the
repository's `created_at` on promotion and not on an edit; `PlaceRegion.watched` order; the 20th
footer on both sides of 19; LocalizationTests for the new strings.

**Evidence.** Simulator: a detected card → Save → saved card and marker, the editor at xxxLarge,
Vietnamese, Dark; Settings → Places lists it. Device: leaving a promoted place wakes Auto Mode.

**Where.** A worktree `feat/save-place` (`main` holds another session's uncommitted changes).
One commit: `feat(places): save a detected place from its card, edit a saved one`.

**Also at review (owner):** Other is Copper with its point of interest's symbol, as its detected
marker was: a solid Copper disc for a place kept, the neutral disc for one found. Saved places read
Apple's name and category from the cache where shown (`PlaceRepository.named`), never asking for
them. Audit before merge: right failure lines (open, delete), a drive going live ends the edit, the tilt
and heading put back, the card's actions as small bordered capsules like the fuel log's Add. Debt
left: TD-77 (journal and timeline symbols), TD-78 (keyboard over the pin);
device check PV-41.

## Step 3a plan: edit a place inline in the full sheet (2026-11-30, approved and built: carodo-ios `b3027d14`; device check pending)

Mockups: the "Editing a place from its card" row of the Map place canvas (D1–D5, private
artifact). Follows carodo-ios `93509b03` (the card's rename sheet removed: it changed the card's
height on the way in and out) and `6b22afb9` (the card's kind follows Apple's category).

**Owner decisions (2026-11-30).**
- The header is the same at every height: **…** leading, **✕** trailing, the name centred under
  them in large type, `symbol Kind · Area` under it. One action a side; a glass group only when one
  side holds two actions. ✕ stays trailing: the card is a non-modal sheet over a usable map.
- No Edit button on the header, compact or full: **…** holds **Edit** (first), **Make Private**,
  **Delete Place**. Make Private and Delete are step 3b; in 3a the menu holds Edit only.
- Edit raises the sheet to full and turns it into a task: **✕ leading cancels, ✓ trailing saves**,
  the title "Edit Place". While editing, the visits and Details are hidden and the sheet cannot be
  dragged down or closed by a tap on the map.
- No "Sight" type.

**Correction to the chat (2026-11-30).** Saving any change to a detected place, a name alone
included, saves it as the person's own (`source = added`, role Other, same id and visits): this is
what `PlaceEditorModel(existing:)` does today (`isPromotion`). It costs nothing in Auto Mode: a
public Other is never watched (`PlaceRegion.isWatchable`). The plan keeps that rule; "a renamed
detected place stays detected" was wrong.

**The form (D4).**
- **Name**: `PlaceNameRows` (a small label over a large value, focused when editing opens), the
  shown name in the field (`Place.shownName`), empty shows it as the placeholder.
- **Type**: a menu row, Home · Work · School · Family · Other; Other reads with Apple's category
  when known ("Other · Café"). A role defaults Private as in the editor today (`role.didSet`); the
  Private switch itself is not in this form (3b).
- **Nearby**: the editor's nearby chips/rows (`loadNearbySuggestions`, its rules unchanged: one
  search when editing opens, only while the type is Other, a typed name never replaced).
- Not in the form: radius, centre (no pin: a start, a stop or an end is where the GPS put it),
  Private, Delete.
- ✓ saves through `PlaceEditorModel.save()`; then, as before, the card reads its page again, the
  markers reload, the journal re-titles. A failed save keeps the form open with the failure line.
  ✕ drops the draft. A drive going live ends the edit without saving.

**Files.**
- `Features/Map/Views/PlaceCard.swift`: the new header (… / ✕ / centred title), the editing state
  (`PlaceEditorModel?`), hides visits and Details while editing.
- `Features/Map/Views/PlaceSheet.swift` (`PlaceSheetScroll`): a full-height editing mode beside
  the New Place card's compact one (`isEditing` today collapses the sheet): locked at full, no drag
  to dismiss.
- `Features/Map/Views/PlaceEditingHeader.swift`: reused for ✕ / "Edit Place" / ✓.
- `Features/Places/Views/PlaceNameRows.swift` + a small Type row (Places feature), handed to the
  Map through `App/AppDestination.swift` as today (the Map never names a Places view).
- `Resources/Localization/Map.xcstrings`, `Places.xcstrings`: "More", "Edit", "Edit Place",
  "Type", English and Vietnamese.
- `docs/specs/navigation.md` and `docs/specs/places.md` (A place's card on the Map): the header,
  the … menu, editing in the full sheet.

**Tests.** `PlaceEditorModel`: a detected place renamed saves as added/Other with its id; a role
picked saves that role and its private default; the Other category label. LocalizationTests for
the new strings.

**Evidence.** Simulator screenshots: compact and full headers, the … menu, the form (Light, Dark,
xxxLarge, Vietnamese), the keyboard up over the form. Device: the sheet does not jump entering or
leaving the edit (the reason the rename sheet was removed).

**One commit:** `feat(map): edit a place inline from its card`.

**Revised after the owner's first look (2026-11-30), as built.** One card, two modes, not a form
replacing the card: Edit turns the same card (held full) into its editing mode, ✕ where … was, ✓
where ✕ was, and the name becomes its field where the title stood (a small label over the value in
the title's size, tap to edit, no pencil, no field ground, a placeholder while empty). **Only the
name** is edited on the card: no Type row, no nearby chips (they stay in the place editor). The
visits stay, dimmed; Details hide. Back from an edit, the card keeps the height it had (it came back
full) and no longer rides up on the leaving keyboard before dropping (a bounce the owner saw).
Commit: `feat(map): edit a place's name in place on its card`.

## Step 3b: Private and Delete in the card's … (2026-11-30, approved and built: carodo-ios `748e6d65` on `feat/place-card-3b`; device check pending)

**Owner decisions (2026-11-30).** Delete Place for a saved place only (a detected one deleted is
detected again on the next drive there). Private from the card sets the circle to 100 m. There is
only Private (the cut on shares): never "Make Public"; the menu holds one Private switch, on or off,
with the line "Hide route starts and ends near this place."

**As built.** … holds Edit, the Private switch (absent for a private area with no role) and Delete
Place (saved places). Private saves at once through `PlaceEditorModel.savePrivate` (a detected place
is promoted, private, its offset drawn); a lock follows the card's kind line. Delete asks first
(existing strings), then the card closes, the markers reload, the journal re-titles. No new strings,
no schema change. Simulator: Light English, Dark Vietnamese xxxLarge (menu, lock, delete). Not seen
on the simulator: a detected place made private (the sample data has none; unit-tested).
