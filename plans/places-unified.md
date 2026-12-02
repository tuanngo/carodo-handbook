# Places, one model: one page, one editor, one list

Status: Proposed (2026-12-01), audit and plan for the owner; no code before approval
(AGENT_WORKFLOW). Follows `place-card.md` (steps 3a `b3027d14`, 3b `748e6d65`),
`save-place-from-map.md`, `places-merge.md` (not built). Audited on carodo-ios `main` at `748e6d65`.

## The problem

A place is one row (`places`: saved, private or detected), but the app reaches it through five
surfaces built at different times, each with its own actions, its own editor and its own rules.

## Audit: where a place shows today

| # | Surface | Code | Shows | Can do |
|---|---|---|---|---|
| 1 | Map → long press / location marker: **New Place** | `NewPlaceCard` + `PlaceEditorPanel(showsRadius: false)`, ruler over the Map | Type, Name (+ nearby chips), Private | Create (Other, public, 75 m); pin moved by the map; same POI within 300 m saves into that row |
| 2 | Map → marker: **place card** | `PlaceSheet`, `PlaceCard`, `PlaceGroupSheet` | Title, `symbol Kind · Area`, Latest · Visits · First, latest visits, Details at large | … → Edit (**name only**, inline), Private switch (circle → 100 m), Delete (saved only, confirmed); All → visits page |
| 3 | **Visits page** (Map card's All, Passport tiles, a journey point's "Visited N times") | `PlaceVisitsView` (Journeys feature) | Still map, address, kind · radius, figures, every arrival by month | **Edit** (top right) → `PlaceEditorView` sheet: everything (map, pin, radius, type, name, private, delete); **Find Nearby Places** → `PlaceNearbySheet` (detected only) |
| 4 | **Passport** → Your regular places, All | `PassportRegularPlaces`, `RegularPlacesView` | Places with visits (saved and detected), searchable | Open the visits page only |
| 5 | **Settings → Privacy → Private Places** | `PlacesView`, `PlaceEditorView(privateOnly)` | Private places only, overview map | Quick add Home/Work/School/Private area, edit (no Other, no nearby chips, 150 m), swipe delete with **Undo**, no confirmation |
| 6 | Detected / Apple POI | `PlaceDetection`, `StopPlaceResolver`, `POICategoryRules` | Copper markers | Radius from **GPS evidence** (25–100 m); Apple gives `poi_id` (name, category) only, **never a size** |

## What disagrees

1. **Three editors, three field sets.** Card: name only. New Place: type, name, chips, private,
   ruler on the Map. Sheet editor: all of it plus pin and delete. The same place has different
   powers depending on where it was opened.
2. **Two detail views of one place.** The card and the visits page read the same `PlaceVisitsPage`
   but lay it out apart and offer different actions (… menu vs an Edit button; Find Nearby only
   on the page).
3. **Two ways to take Apple's name:** nearby chips (editors) and `PlaceNearbySheet` (page).
4. **Five starting radii, none by what the place is:** 150 m (Settings), 75 m (Map), ≥ 50 m
   (promotion), 100 m (Private from the card, forced), 25–100 m (detected). A mall and a café get
   the same circle.
5. **Delete:** Settings has no confirmation and an Undo bar; the card and the page confirm and
   have no undo.
6. **No list of my places.** Settings lists private ones, the Passport lists ones with visits, the
   Map shows all. A public place just saved on the Map (no visit yet) is listed nowhere.
7. **Type list differs:** Settings hides Other; the Map hides nothing; the card's edit has no type.
8. **Ownership:** the visits page lives in Journeys, the editor in Places, the card in Map, glued by
   closures in `AppDestination`.
9. **Words:** the Passport's "Places Visited" counts wards, not places.
10. **Doc drift** (`docs/specs/places.md`, `settings.md`): "Nothing calls the detector yet",
    "Passport → Settings → Places (list by role)", "long-pressing a drive's start or end on its
    detail map" (not built), Settings "every place, each with its own Private switch" (private only).

## Proposal

One place, one **page**, one **editor**, one **list**; each surface is an entry, not a variant.

### A. One place page (the card is the page)
- Extract the card's content (header, `symbol Kind · Area`, figures, visits, Details) into one view
  in `Features/Places`, hosted twice: as the Map's sheet over the live map, and as a pushed page
  with the still map (today's visits page). Same header, same **…** menu everywhere: Edit, Private,
  Delete (saved only).
- The visits page's Edit button and Find Nearby go; naming by Apple is the editor's chips only
  (`PlaceNearbySheet`, `PlaceNearbyModel` removed).
- Code moves: `PlaceVisitsView`, `PlaceVisitsPage` from Journeys to Places; the Map keeps hosting
  through `AppDestination` (a feature never names another's views).

### B. One editor, the same fields everywhere
- Fields: Name (+ nearby chips while Other), Type (Home · Work · School · Family · Other · Private
  area), Radius ruler, Private. Delete stays in …, not in the form.
- On the Map, Edit becomes the New Place mode on an existing place: the Map under the pin with the
  ruler, the panel in the card. Off the Map (Settings, the page): `PlaceEditorView`, same panel.
- **Centre:** movable only for a place the person dropped (`source = added`, not promoted);
  a detected or promoted place keeps where the GPS put it, its radius still editable.
- Private: one rule everywhere: on grows the circle to at least 100 m (the editor's rule today);
  the card's "set to 100 m" becomes the same "at least 100 m".

### C. One list: Your places
- The Passport's All page becomes **Your places**: every saved place plus detected ones with a
  visit, search, filter chips **All · Saved · Private · Found**. Rows open the place page.
- Settings → Privacy → **Private Places** opens the same list filtered to Private, with its
  overview map and quick adds (Home, Work, School, Private area) on top.
- Delete: one rule everywhere (decision D3).

### D. Radius by what the place is (Apple POI)
- A row per category in `POICategoryRules` gets a starting radius (e.g. café, bakery, ATM 50 m;
  restaurant, store, fuel, EV 75 m; mall, hotel, hospital, park, school 150 m; stadium, airport,
  national park 300 m+). Used when a **new** place takes a POI (a chip picked on New Place, a
  promotion) and the person has not touched the ruler; never resizes a saved place, never a
  detected place's evidence radius. Apple gives no footprint size, so the table is the source.
- One table of starting radii in `Place` (+ the spec): role defaults, Map default, private floor,
  POI categories.

### E. Later, not in this plan
- Merge (`places-merge.md`), the suggestion card (Places 2), journey-detail long press to add a
  place (remove from the spec until built).

## Steps (one commit each, owner review between)

0. `docs: places spec matches the app` (the drift in 10; no code).
1. **A** One place page (shared content, … on the page, nearby sheet removed, files moved).
2. **B** One editor (Map edit = New Place mode; same fields; centre rule; private rule).
3. **C** Your places list + Settings as its Private filter; one delete rule.
4. **D** POI category radius.

Each step: tests for the model rules on both sides (centre movable or not, private floor, POI
radius only when untouched, list filters), LocalizationTests, simulator evidence (Light, Dark,
xxxLarge, Vietnamese), device check of the sheet motion where the Map changes.

## Decisions for the owner

- D1 Card Edit: the full field set on the Map (recommended) or keep name-only inline (3a as built).
- D2 Centre: movable only for dropped places (recommended) or for every saved place.
- D3 Delete everywhere: confirm (recommended for a sheet over the Map) or Undo bar.
- D4 Your places list in the Passport with Settings as its Private filter (recommended), or keep
  Settings' own list.
- D5 POI category radius: yes (recommended), values to tune on real places.
- D6 "Places Visited" (wards) renamed, e.g. "Areas visited" / "Khu vực đã qua" (copy, later).

## Revised by the owner (2026-12-01): one place sheet

Replaces A and B above; C and D stand. Mockups: the "One place sheet" row (U1–U7) of the Map
place canvas (private artifact).

- **One sheet** for a place wherever it opens (the Map, the Passport, Settings → Private Places, a
  journey point's "Visited N times"); it replaces the visits page.
- **Map header**: a still map of the place (circle, marker) under the grabber, full bleed as on a
  vehicle's sheet, the full address on a band of material at its foot. On the Map tab only at
  large (compact has none: the live map is behind); elsewhere always. A private place shows its
  map here (the sheet is the person's own); the Passport's tiles still hide it.
- **Header**: ✕ leading; Edit + … trailing in one glass group. Editing: ✕ cancels, ✓ saves.
- **Edit changes the name only**; the title becomes its field. Apple's nearby places show as chips
  under it, only for a place without Apple's name and of type Other (rules as
  `loadNearbySuggestions` today). The summary stays, dimmed.
- **…** holds Type (submenu), Private (one switch), Delete Place (saved places only).
- **Summary** as the Map card today; All visits pushes inside the sheet.
- **Radius and centre are fixed once the place is made** (its kind, or Apple's category when made
  from a nearby place: D); shown in Details, never edited afterwards. The full editor with the
  ruler remains only for creating (New Place on the Map, quick adds in Settings).
- Delete confirms in a dialog everywhere.

## Implementation plan (2026-12-01, for approval)

Audited on carodo-ios `main` at `748e6d65`. One commit per step, the owner reviews each before the
next. Every step: `task format`, `task lint`, `task warnings`, `task test`; simulator screenshots
(Light, Dark, xxxLarge, Vietnamese) of the states it touches; the matching spec in the same commit.

**Shape.** `Features/Places` owns a place's detail: `PlaceDetailModel` (ViewModels) and
`PlaceDetailView` + `PlaceMapHeader` (Views). Two hosts: the Map's own `PlaceSheetScroll` overlay
(through an `AppDestination` builder, as `placeEditorPanel` today: the Map never names a Places
view) and a system sheet (large) everywhere else. All visits: the sheet at large lists every visit
by month (the visits page's list), so nothing is pushed inside the sheet; a visit's drive closes
the sheet and pushes on the tab that opened it (the Map's `leaveCard` today).

### Step 1 — `refactor(places): one model for a place's detail`
- `PlaceDetailModel` (@Observable): reads the page (`PlaceVisitsPage.load`), edit name
  (`PlaceEditorModel` inside, name + nearby only), Private, Type, Delete, failure lines, "a drive
  going live ends the edit". The logic now in `PlaceCard`'s @State (read, saves, privacy, delete,
  savedName) and `PlaceVisitsEditing` moves here.
- `PlaceCard` uses it; nothing changes on screen.
- Tests: `PlaceDetailModelTests` (rename a detected place promotes it; Private on/off; Type sets
  the role and its private default; Delete only for saved; a failed read is `.failed`, never "no
  visits"; an answer after the card changed place is dropped).

### Step 2 — `feat(places): one place sheet on the Map` (U1–U4, U7)
- `PlaceDetailView`: header ✕ leading, **Edit + …** in one glass group trailing; editing: ✕ / ✓.
  The name becomes its field (`PlaceNameRows`); **nearby chips under it** only for a place without
  Apple's id and of type Other. … : Type (submenu), Private, Delete Place (saved only).
- `PlaceMapHeader` (from `PlaceVisitsMap`): still map, circle, marker, the address band; on the Map
  only at large, so compact keeps today's height. Full bleed under the grabber, as a vehicle's sheet.
- Summary as today; at large every visit by month, Details (radius, coordinates).
- Map: `PlaceCard` becomes the host only; `openAll` goes (large lists them all).
- Strings `Map.xcstrings` / `Places.xcstrings` (en, vi); `docs/specs/places.md` (A place's card),
  `navigation.md`.
- Device check: the sheet motion compact ↔ large with the header appearing; CPU at rest with the
  still map at large (resource rule: the atlas behind is covered, the still map has no interaction).

### Step 3 — `feat(places): the place sheet everywhere` (U5, U6)
- Passport (regular places tiles, its All list), a journey point's "Visited N times", Settings →
  Private Places rows: open the sheet (system, large, header always).
- Removed with what only they used: `PlaceVisitsView`, `PlaceVisitsByIDView`, `PlaceNearbySheet`,
  `PlaceNearbyModel`, `AppRoute.placeVisits` / `.placeVisitsID`, their strings and spec rows.
- Settings: swipe-to-delete and the Undo bar go; Delete confirms in the sheet as elsewhere.
  Quick adds (Home, Work, School, Private area) and + still open the editor, now **create only**.
- `PlaceEditorView`/`PlaceEditorModel`: the edit and delete paths go (create only, with the ruler);
  radius and centre are never changed after creation.
- Tests: the removed routes leave no reference (`ArchitectureTests`, LocalizationTests).

### Step 4 — `feat(places): a place's radius from what it is` (D)
- A table of starting radii by Apple category beside the place rules (its own type in
  `Core/Domain/Places`, not in `POICategoryRules`, whose change bumps `PlaceDetection.rulesVersion`),
  named in the spec. New Place: picking a chip (or the auto-pick) sets the radius while the ruler
  is untouched; a pick never resizes after the person moved the ruler; private floor 100 m.
- Detected places keep their evidence radius (25–100 m).
- Tests both sides: untouched vs touched ruler, a category without a row, private floor.

### Step 5 — `feat(places): your places, one list` (C)
- The Passport's All page becomes Your places: every saved place + detected with a visit, search,
  filter chips All · Saved · Private · Found, rows open the sheet.
- Settings → Private Places = the same list filtered to Private, its overview map and quick adds
  on top. Spec `places.md`, `passport.md`, `settings.md`.

### Open points (small, decided at the step)
- Private on: the card sets 100 m today (owner, 2026-11-30). With radii fixed, a 300 m public
  place made private would shrink; proposed: "at least 100 m" (grows a smaller one, keeps a larger).
- "Places Visited" (wards) rename (D6): not in this plan.

## Progress

- **Owner, 2026-12-01:** Private from a place's detail widens a circle under 100 m to 100 m and
  keeps a wider one. Once every step has shipped, revisit the radius of a place made by hand and
  of a private place.
- **Step 1 done** (branch `feat/places-sheet` in worktree `carodo-ios-places`, commit `10435090`):
  `PlaceDetailModel` drives the Map's place card. Nothing changes on screen except two things:
  the … menu waits while a change is being saved, and Private is now "at least 100 m".
- **Step 2 built, waiting for the owner's review** (uncommitted on `feat/places-sheet`):
  `PlaceDetailView` (in `Features/Places`, reached by the Map through `AppDestination.placeDetail`).
  It has: ✕ | Edit + … as one glass group; the still map at large only, with the grabber floating
  over it; every visit by month at large; "All N ›" grows the sheet. The … menu holds Type,
  Private and Delete. Nearby chips show when renaming a saved Other place with no Apple id; they
  are offered, never auto-picked. `PlaceMapHeader` (DesignSystem) is shared with the old visits
  page until step 3. The place sheet's strings moved from the Map catalog to Places
  (`detail.*`); `place.detected` moved to Common.
  Device check still required: the sheet's motion compact ↔ large, and CPU at rest at large.
- **Step 2 committed** (`a1369927`). Owner review changes folded in: month headings use `MonthTitle`
  (year in Copper); the address band falls back to the area, then the position; the map fades into
  the sheet; the figures sit in a row that scrolls sideways, with Usual stay as the fourth; compact
  shows ✕ and … only, with Edit as the menu's first item; Private is the bare switch. The owner
  declined a floating … at the foot of the sheet.
- **Step 3 built, waiting for the owner's review** (uncommitted):
  - Passport tiles and list, a drive's point card and Settings → Private Places rows now open the
    place sheet as a system sheet: `PlaceSheetMaker` in the environment, `.placeSheet($request)`,
    `PlaceDetailSheet`. A visit closes the sheet and pushes the drive; Delete closes it.
  - Removed: `PlaceVisitsView`, `PlaceVisitsByIDView`, `PlaceNearbySheet`, `PlaceNearbyModel`, the
    two `AppRoute` visits cases, Settings' swipe-to-delete and Undo, the editor's edit and delete
    paths (it now only creates), the wider search rings, and the strings only these used.
  - `PlaceVisitsPage` moved to `Features/Places`.
- **Step 3 committed** (`939b1da0`).
- **Step 4 built, waiting for the owner to review the size table** (uncommitted):
  - `PlaceStartRadius` (Core/Domain/Places, its own `Configuration`, apart from
    `POICategoryRules`) sizes a place being made from the category of the nearby place picked.
  - It applies only while the ruler is untouched; un-picking restores the size; Private keeps its
    100 m floor; a place already made keeps its radius.
  - Tests: `PlaceStartRadiusTests`.
- **Step 4 committed** (`cd583b57`).
- **Step 5 scope (owner, 2026-12-01):** Passport only. Settings → Private Places stays a separate
  screen, to be revisited in its own pass (reuse it, or a different UI that fits). A place made
  private must not disappear from Your places.
- **Step 5 built, waiting for the owner's review** (uncommitted):
  - Your places lists every visited place, then the saved places with no visit yet (by name),
    with a lock on private places and filter chips All · Saved · Found.
  - The route `.regularPlaces` carries no page. The view reads `PassportViewModel.regularPlaces`
    live and reloads it on `journalRevision`, so a change made on a sheet shows when it closes
    (checked on the simulator: turning Private off removes the lock, and the row stays).
- **Step 5 committed** (`97be46fc`). Owner review folded in: the filter moved into a header menu
  (All places · Saved places · Places you stopped); the empty states are logged as TD-110.
- **Review and cleanup pass** (2026-12-01; swiftui-pro and swift-concurrency-pro skills):
  - The large sheet lists visits lazily, and the months are grouped once in the model.
  - Settings' list reads through the view's task, not a loose `Task`.
  - Removed the unused `DependencyContainer.journeyPointServices`.
  - Stale names in comments, translator notes and docs fixed: Find Nearby, the visits page, the
    swipe and Undo; `places.md` Managing places rewritten.
  - Device checks: the new PV row in `technical-debt.md`.

## Handoff: the polish session (2026-12-01)

**State.** Steps 1–5 and the review are on carodo-ios `main` (`10435090` … `41e64d14`; worktree
rule `49d8a4e1`), not pushed. Lint, warnings, `release-check` and 3382 tests pass. Nothing has been
tried on an iPhone yet.

**Work to take on, in this order (owner to confirm the order):**
1. **Device pass, PV-59** (`technical-debt.md`): run `task device` from `main`, then:
   - the Map's sheet going compact ↔ large while its still map appears;
   - CPU at rest with a large sheet open (must stay under 1 %);
   - scrolling a Home that has years of visits;
   - a drive point's "Visited N times" opening the sheet;
   - the nearby chips, and the radius they set, at a real café and a real school;
   - the gap at the foot of the Map's large sheet, which the owner saw once in the Light
     screenshot (likely in `PlaceSheetScroll`, older than this work).
   Fix what the device shows first.
2. **Nearby chips polish** (owner: "polish later"): the row under the name field on the sheet and
   on New Place, which shows the chips and the "finding" line (`PlaceNearbyChips`).
3. **Your places empty states, TD-110** (`RegularPlacesView`).
4. **Radius when a place is made by hand, and when it is made private** (owner: after every step;
   open question): the 75 m start on the Map, 150 m in Settings, the 100 m private floor, and
   whether the ruler should offer smaller sizes.
5. **Settings → Private Places** (owner: its own pass, either reuse or a UI that fits): it still has
   its overview map, private rows by role (radius on each row) and the quick adds; its rows open
   the place sheet.

**Where things are (carodo-ios):**

| Area | Files |
|---|---|
| The sheet's content | `Features/Places/Views/PlaceDetail{View,Buttons,Title,Visits}.swift` |
| The sheet's state | `Features/Places/ViewModels/PlaceDetailModel.swift` |
| How the sheet is hosted | on the Map, `Features/Map/Views/PlaceCard.swift` with `PlaceSheet.swift` (`PlaceSheetScroll`); elsewhere, `Features/Places/Views/PlaceDetailSheet.swift` with `App/PlaceSheetMaker.swift` (`.placeSheet($request)`) |
| Shared components | `DesignSystem/Components/PlaceMapHeader.swift`, `PlaceVisitFigures.swift`, `MonthTitle.swift` |
| Your places | `Features/Passport/Views/RegularPlacesView.swift`, `ViewModels/RegularPlacesPage.swift` |
| Create-only editor | `Features/Places/Views/PlaceEditor{View,Panel}.swift`, `PlaceNearbyChips.swift`; `ViewModels/PlaceEditorModel.swift` |
| Starting radius by category | `Core/Domain/Places/PlaceStartRadius.swift` |
| Specs | `docs/specs/places.md` (A place's sheet; A place's radius), `passport.md` (Your places) |

**Simulator recipes** (one simulator of the session's own, named `Carodo <task>`, deleted at
handover):
- **Launch flags:**
  - `-carodo.sampleData YES -carodo.debugFootprint allPrivate` gives one private Home with 72
    visits, which is enough for the Map's sheet, Passport and Settings.
  - Add `-carodo.debugSamplePlaces YES` for made-up nearby places (`SamplePOISearch`); the chips
    need it, because the sample data holds no point of interest.
  - Add `-AppleLanguages "(vi)" -AppleLocale vi_VN` for Vietnamese.
- **Map:** `axe tap --label "Home"` (Vietnamese: "Nhà") opens the sheet. Its "All 72 visits" (in
  Vietnamese "Cả 72 lần ghé") grows it to large. Edit and … are labelled "Edit"/"Sửa" and
  "More"/"Thêm".
- **Passport:** the tile is labelled "Home, 72 visits · …". Two buttons are labelled "All"; tap the
  one whose hint is "Shows every place…" (by its frame from `axe describe-ui`, about x 350,
  y 603).
- **Settings:** Passport → "Settings"/"Cài đặt" → "Private Places"/"Địa điểm riêng tư". A row
  label repeats the name ("Nhà, Nhà"), so tap it by position.

**Rules learned this session:**
- Worktrees go under `carodo-ws/`.
- String catalogs: keep each file's key order and its `" : "` JSON style when editing them by
  script, otherwise the diff rewrites the whole file.
- A feature never names the Places view: it reaches it through `PlaceSheetMaker` or an
  `AppDestination` builder.

## New Place, a name only (owner, 2026-12-02; for approval)

**Decision.** New Place on the Map is a pin dropped where the person is, or wants to come back
to: it asks for a **name only**. No Type, no Private, no radius on screen; the place is saved as
Other, public, at the default size, and everything else is changed afterwards on its sheet (… →
Type, Private). Then the radius pass (handoff item 4): only a place Auto Mode watches
(`PlaceRegion.isWatchable`: a role other than Other, or private) shows and edits a radius.

**Audit** (carodo-ios `main` at `146d6de4`): `NewPlaceCard` hosts `PlaceEditorPanel(showsRadius:
false)` under `PlaceEditingHeader` (✕ · New Place · ✓, title centred); the panel has Type (menu),
Name + nearby chips (`PlaceNameRows`), Private (switch + note) and the 19-places note; the Map
draws `PlaceEditPin` with its circle, `PlaceRadiusRuler` (`MapAtlasView`) and `PlaceEditHint`.
The model starts the Map's place at `Place.mapRadiusM` (75 m), `PlaceStartRadius` sizes it from a
picked chip's category.

**Step N1 — `feat(places): a new place on the Map asks for its name only`**
- Card: the place sheet's editing state. ✕ leading, ✓ trailing (as the sheet when editing); under
  them the title (`PlaceDetailTitle` style: the name as typed, "New Place" dimmed while empty;
  the area under it), then `PlaceDetailNameEditor` (Name, field, hairline, nearby chips), reused
  as is. `PlaceEditingHeader` and the Map's use of `PlaceEditorPanel` go.
- Map: the pin alone (no circle), no ruler; the hint "Move the map to put the pin on the place"
  stays.
- Saved as: role Other, public; radius `PlaceStartRadius` from a picked chip, else 75 m; same
  POI within 300 m still saves into that row; after ✓ the place's sheet opens (as today).
- Unchanged: Settings → Private Places' editor (type, ruler, quick adds), its own pass (item 5).
- Removed only if nothing else uses them: `PlaceEditingHeader`, `showsRadius`, the Map's ruler
  overlay and its scale state, strings only New Place used.
- Spec: `docs/specs/places.md` (Saving a place from the Map; A place's radius).
- Tests: the Map's editor saves Other, public, 75 m; a picked chip's size; a picked chip that is a
  live place's POI saves into it. Simulator evidence: Light, Dark, xxxLarge, Vietnamese, with chips
  (`-carodo.debugSamplePlaces YES`). Device: the keyboard over the card, the pin while panning.
- **"Other" is never shown** (owner, 2026-12-02): it is the stored value of a place with no
  role. A place shows Apple's category when it has one, else no kind (the line under its name is
  its area only); an unnamed place falls back to its address, then its area, never "Other". In
  … → Type, the last item reads Apple's category with its symbol ("☕ Café"), else "None"
  ("Không").
- **The name field is the title** (owner, 2026-12-02): New Place has no separate title and no
  "Name" label; the field, at the title's size, heads the card ("New Place" as its prompt).
- **Apple's place card for a nearby place** (owner, 2026-12-02): a tap on a chip still picks
  it; once one is picked, "Info ⓘ" beside its category opens Apple's own place card
  (`mapItemDetailSheet`), asked by its id through an adapter in `Core/MapLookup`, only on the
  tap. The saved place's sheet may offer it later (not in this change).
- **New Place committed** (carodo-ios `3fbe4879`, owner approved 2026-12-02). Device check still
  required: the keyboard over the card, the pin while panning, Apple's card over the floating
  card. Left open: an unnamed Other saved before still reads "Other" in a drive's title
  (`Place.label`).

## The Map's place sheet: a tap steps up (owner, 2026-12-02; for approval)

**Why.** `PlaceSheetScroll` (Map tab only; the system sheet elsewhere) is custom on purpose: a glass
card floating over the live map and above the floating bar, which a system sheet cannot be. What is
hard is the drag sharing a touch with what can be tapped; the fix so far was the drag winning on
the compact card (2026-11-30, a drag down opened a visit). The owner's direction: keep the custom
sheet and the drag, add taps, and take touches that compete out of the sheet.

**Audit** (carodo-ios `main` at `3fbe4879`): three hosts, `PlaceCard` (rests: card, middle with
visits, full), `PlaceGroupSheet` (card, full), `NewPlaceCard` (locked while editing).

| Rest | What a finger can do there today | Competes with the drag |
|---|---|---|
| Card | … (menu), the figures row scrolls sideways, the grabber (36×5, its row 19 pt) | the figures' sideways scroll; anything else is text |
| Middle | …, figures (sideways), "All N ›", 3 visit rows (each **leaves the Map** for the drive) | figures; a row under a finger that meant to drag |
| Full | ✕, Edit, …, figures (sideways), every visit (rows leave the Map), the content scrolls | figures; a drag down at the top vs the scroll |
| Group card | ✕, rows (pick a place: stays on the Map) | none that leaves the Map |
| New Place | ✕, ✓, name field, chips scroll sideways, Info | locked: no drag |

The full rest does not follow the finger through the rests (it slides and springs back,
`dragOffset`), unlike the card and the middle (`SheetDrag`).

**Rules.**
1. **A tap steps up.** On the card, a tap anywhere that is not a button opens one rest higher:
   the middle when the place has visits, else full. On the middle, a tap on the head (title,
   figures; not the list) opens full. "All N ›" opens full directly. A button always wins over the
   sheet's tap (it is the inner control).
2. **The grabber's tap**: one rest up; at full, down to the middle (or the card). Its hit area is
   the whole top strip (44 pt), not the capsule's 19 pt row.
3. **One drag for every rest**: from full the sheet follows the finger down through the middle as
   it does up from the card; a light tick (`sensoryFeedback`) when it settles at another rest.
   Swipe down on the card still closes it.
4. **Nothing in the sheet scrolls sideways except where choosing is the point**: the figures row
   no longer scrolls (all four fit in one row; at large text sizes two by two, `ViewThatFits`).
   New Place's chips keep scrolling (the card is locked: no drag to compete).
5. **What leaves the Map is only ever a row with a chevron** (a visit), never the sheet's own
   tap area: the middle's list sits under its "Latest" heading, apart from the head a tap expands.
   The card (no rows) leaves the Map by nothing but … actions.
6. VoiceOver: the card and the middle's head get the action "Show more" (`accessibilityAction`),
   as the grabber's adjustable action does today.

**Step S1 — `feat(map): the place sheet steps up on a tap`** (one commit: rules 1–6)
- `PlaceSheetScroll`: an `onTapGesture` on the content while not full (`stepUp()`), the grabber's
  tap and 44 pt strip, full following the finger (`dragHeight` through `restHeights` from the
  top, `dragOffset` kept only for the card sliding away), the settle tick.
- `PlaceDetailVisits`: the head's tap area at the middle; `PlaceVisitFigures` without the
  sideways scroll (`scrollsWithMargin` removed if nothing else uses it).
- Spec: `docs/specs/places.md` (A place's sheet), `navigation.md` (Places on the Map).
- Tests: `SheetDrag` settle from full (down one rest, down past it, back up), the step-up order
  (card → middle → full; card → full without visits), the grabber's tap at full.
- Evidence: simulator screenshots of each rest (Light, Dark, xxxLarge, Vietnamese). **Device check
  required**: tap vs drag on the card, a drag from full to the middle, CPU at rest at each height.
- **Sheet taps committed** (carodo-ios `d2f33af5`): a tap steps the Map's place sheet up, the
  grabber's tap, full follows the finger, figures without the sideways scroll. Owner checked on
  the iPhone: taps, drag and tab switch right. **Back to the place committed** (`62b16cff`): the
  system sheet comes back every time; on the Map it comes back only sometimes (TD-112, later).
  Open: the figures fall to two by two at the default text size in Vietnamese ("4 ngày, 13 giờ").

## Handoff: polish the place sheet's summary (2026-12-02)

**State.** carodo-ios `main` at `a3a0dfa4`, not pushed: New Place name only (`3fbe4879`), sheet
taps (`d2f33af5`), back to the place (`62b16cff`, Map side flaky: TD-112, later), drive map taken
down under the place sheet (`a3a0dfa4`). Lint, warnings and 3393 tests pass. Owner checked taps,
drag and tab switch on the iPhone.

**The summary** is what the place sheet shows under its title at the card and the middle: the
`symbol Kind · Area` line, the visit figures (`PlaceVisitFigures`: Latest · Visits · First · Usual
stay) and the latest stay's line or the latest visits.

**Open, for the owner to choose first:**
1. **Figures at the default text size in Vietnamese** fall to two by two ("4 ngày, 13 giờ" is too
   wide for one row), so the card grows a line and the grid's columns read unaligned. Options:
   (a) three figures in the row, Usual stay as a line of text under it; (b) a shorter stay format
   ("4 ng 13 g") so one row fits; (c) keep two by two, aligned (Grid columns, dividers).
2. What the card needs at a glance vs what the middle adds (the card today: title, figures, the
   latest stay's line; the middle: + the three latest visits and "All N ›").
3. The empty place (no visit): figures as dashes and "No drive ended here yet": one line instead?

**Where:** `DesignSystem/Components/PlaceVisitFigures.swift`, `Features/Places/Views/PlaceDetailVisits.swift`,
`PlaceDetailTitle.swift`, `Core/Formatting` (`PlaceVisitFormat.stay`); spec `docs/specs/places.md`
(A place's sheet: Visits). Simulator: `-carodo.sampleData YES -carodo.debugFootprint allPrivate`
(Home, 72 visits), `axe tap --label "Nhà"`, a tap on the card steps it up.
