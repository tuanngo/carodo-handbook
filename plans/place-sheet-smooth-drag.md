# The Map's place sheet: a smooth drag (step A)

Status: approved 2026-12-02 (D1 (a), D2 as recommended, D3 the owner's iPhone 17 Pro Max);
D1 changed to (b) by the owner the same day, after A5 showed MapKit still drawing on every frame of
a drag. A0 measured. A1, A2 (b) and A3 built in carodo-ios, measured before and after (A5 below);
A4 dropped: the trace showed 4 of 344 hitches with offscreen passes, and moving the shadow onto the
glass ground has no cost the trace could confirm. Hitch time down about a third (65 → 42 ms/s),
the 5 ms/s target not met: what is left is MapKit's own display link and SwiftUI's render, the
open question of step B (TD-113).

Outcome: the Map's place sheet (a group's list, a place's card) follows the finger and comes to
rest without dropped frames, keeping the custom sheet (the floating bar stays visible) and every
behaviour it has today. Step B (a UIKit container with a pan that hands off to the scroll) is
proposed only if step A's measurement says it is not enough.

## What the code does today (files read)

- `Carodo/Features/Map/Views/PlaceSheet.swift`, `PlaceSheetScroll`: a SwiftUI view in an overlay
  over the map, pure SwiftUI, three rests (`PlaceSheetRest`: card, middle, full), released by
  `SheetDrag.settle` with `carodoSheet` (`DesignSystem/CarodoMotion.swift`). Used by
  `PlaceGroupSheet`, `PlaceCard` and `NewPlaceCard` (locked, editing).
- **Drag drives the layout height.** `followCard` writes `dragHeight` each frame; it reaches
  `.frame(height: shownDragHeight ?? …)` (around line 203). Every frame the proposal to the whole
  subtree changes: grabber, pinned header, `ScrollView`, the place's content and its
  `onGeometryChange` readers are laid out again, and the glass (`glassEffect`), the mask and the
  `.shadow` are drawn again at the new size.
- **The shadow is on the composed content** (`.shadow` after `.mask`): the shadow of everything the
  sheet draws, not of a shape.
- **Card ↔ full changes the chrome inside the animation**: `.padding(.horizontal, isFullSheet ? 0 : 12)`,
  top and bottom padding, `maxHeight: .infinity`, glass ↔ solid ground, all under
  `.animation(.carodoSheet, value: isFullSheet)`. The content's width changes with them, and
  `PlaceCard` switches `showsMap` (the snapshot header, `PlaceMapHeader`) in the same transaction.
- **The map follows the sheet's edge each frame between card and middle.**
  `Features/Map/Views/MapAtlasView.swift` (around line 165): `WindowTopReader` (its
  `layoutSubviews`, `DesignSystem/Map/WindowTopReader.swift`) writes `@State sheetTop` on every
  whole-point change; `MapAtlasView`'s body runs again, then `AtlasMapView.updateUIView` →
  `Coordinator.setInsets` (`AtlasMapView.swift:309`) sets the map's layout margins, animated. The
  2026-12-01 fix (`PlaceSheetCoversMap`) stops this only while the sheet is full. `sheetTop` also
  feeds `liftTarget` (`AtlasMapView.swift:762`, a selected place lifted above the card).
- **Spec**: `docs/specs/navigation.md` lines 29 and 208, the Apple Maps logo sits just above the
  card and rides up with it (MapKit's terms); `docs/specs/places.md`, A place's sheet.

## Assumed, not checked

Which of these costs the frames is a hypothesis until step A0 measures it:

1. The layout of the content on every drag frame (certain to happen; its cost is not measured).
2. `MapAtlasView` re-evaluated and the map's margins set on every frame between card and middle.
3. The card → full release: the width and paddings animating with the content inside, and the map
   header inserted in the same spring.
4. The shadow of the composed content (an offscreen pass per frame).

A change whose cost the trace does not show is dropped from the slice, not kept "just in case".

## Proposal

### A0. Baseline on the iPhone (before any code)

`docs/operations/device-testing.md`, Measuring performance: a **Release** build, unplugged,
launched through Instruments (`xctrace record --launch`), template **Animation Hitches** alone.
Not the SwiftUI instrument beside it (2026-12-02, first try: 150 s made a 15 GB trace, the iPhone
itself slowed while recording, so its hitches were the instrument's, and the Mac took over ten
minutes processing it; stopped and deleted). The owner's hands, one fixed script:

- a place with visits: card → middle → full by slow drags, then full → card; ×5
- the same by flicks; ×5
- a tap on the card (steps up), a tap on the grabber (steps down from full); ×3
- a group's list: card → full → dismiss; ×3

Read: hitch time ratio (ms/s) and the longest hitch while a finger moves and while a release
settles, separately; which views lay out per frame. The device model and iOS version are written
down, never the UDID; traces stay outside Git.

#### A0 result (2026-12-02)

iPhone 17 Pro Max (120 Hz), iOS 27.2.1, a **Release** build of `main` at `9d9bdf15` (plus another
session's uncommitted visit-list edits, nothing in the sheet), the owner's journal, Animation
Hitches launched through Instruments, 150 s, the owner's hands on the script above. **Plugged in
by USB**: an unplugged run over Wi-Fi saved a trace with every table empty; hitches are frame
timing, so charging does not move them, and A5 is recorded the same way.

| A0, the script (s 10–80 of the trace) | Value |
|---|---|
| Hitches | 344, all in Carodo |
| Hitch time | 4,855 ms over ~70 s: **~69 ms/s** (5 s windows from 29 to 178 ms/s) |
| Longest | 300 ms at 43 s (an app update, during a camera move: `regionDidChange` and `mapView(_:viewFor:)` peak in that window) |
| Kind (Instruments' note) | expensive app update 220, GPU 40, both 19, offscreen render 4 (36–51 passes) |

Main thread, 23,233 one-ms samples over the same window (Time Profiler in the template):

| Where | Share |
|---|---|
| SwiftUI render of the display list (`ViewGraphRootValueUpdater.render`) | 34.6 % |
| **MapKit drawing its scene on the main thread** (`md::MapEngine::renderSceneSync`, from its display link) | **24.0 %** |
| Core Animation commit | 18.1 % |
| SwiftUI graph update | 15.2 % |
| SwiftUI layout (`sizeThatFits`, the sheet's stacks and paddings) | 6.3 % |
| `AtlasMapView.updateUIView` + `MapAtlasView.body` (the edge written as state) | 1.9 % + 1.7 % |
| `PlaceDetailVisits.body` → `usualStayLine` → `PlaceVisitFormat.stay` (figures worked out in a body) | 1.0 % |

Read: all four hypotheses are present. The largest single cost is the map redrawing its scene while
the sheet moves over it; A2 has to stop the per-frame edge to make a difference there, which D1 (a)
does only for SwiftUI (the margins still move each frame). A5 tells whether (a) is enough; if the
map still draws per frame during a drag, D1 (b) is the fix and goes back to the owner. The 300 ms
hitch is the Map's camera move and marker views, outside this plan. The visits figures computed in
`PlaceDetailVisits`' body are another session's file (uncommitted edits); noted, not touched here.
Trace and exports in the session's scratchpad, deleted after A5.

### A1. The content laid out once, a window over it

`PlaceSheetScroll` keeps its rests, gestures and heights; only what a height change touches moves:

- The stack (grabber, header, `ScrollView`) gets a **fixed frame**: the sheet's full height and the
  width of the current chrome. It no longer depends on `dragHeight` or the rest.
- The **outer frame** (today's height expression) becomes a window over it: its height still
  follows the finger and the springs, the stack inside is top-aligned and overflows downward,
  cut by the existing mask. A change of the window's height lays out a frame, a mask shape and the
  glass shape; the stack's proposal is unchanged, so SwiftUI keeps its layout.
- **Hit testing is clipped too**: a mask does not stop touches, so the window gets a
  `.contentShape` of the sheet's shape. Content cut off under a card must never take a tap meant
  for the floating bar or the map.
- **Not while editing** (`isEditing`, `NewPlaceCard`): it does not drag, and the keyboard scrolls a
  focused field inside the `ScrollView`'s own frame; it keeps today's fitted layout.

Why a window and not an offset (the 2026-12-02 audit said "offset"): the card and the middle show
their rounded bottom above the floating bar; sliding a tall sheet down would hide it under the bar.

### A2. The map's edge: not through SwiftUI state on every frame

Two ways, owner's decision D1:

- **(a) recommended: the edge goes straight to the map.** The reader hands the top to the map's
  coordinator through a small main-actor object the Map owns (one weak reference, no SwiftUI
  state), which sets the margins without animation while a finger moves. `MapAtlasView`'s body no
  longer runs per frame; `@State sheetTop` is written only when the sheet comes to rest (for
  `liftTarget`). The logo still rides with the card: the spec does not change.
- **(b) the edge at rest only.** The reader sits in a view the size of the rest, not of the drag;
  the margin moves once per rest, animated by UIKit. Fewer lines, but the card passes over the logo
  during a drag; `navigation.md` line 208 changes.

### A3. Card ↔ full: the content's width does not animate

The chrome (glass ↔ solid ground, corners, horizontal inset, mask) keeps its spring; the stack's
width takes its new value in one step at the start of the transaction (no animation on that
frame), so text never reflows across 33 frames. The map header (`showsMap`) keeps appearing with
the full rest. Owner's decision D2 if the step is visible.

### A4. The shadow of a shape

The shadow moves from the composed sheet to the ground's shape (`.background`), the same colour,
radius and offset. Checked side by side in screenshots, Light and Dark.

### A5. Measure again

The same script, build type, iPhone and power as A0. Kept: each change whose numbers moved;
reported as a before/after table, added to `docs/operations/device-testing.md`, Results.

## Acceptance criteria

- Unchanged: the three rests, tap steps (card, grabber), flick carry (`carriesFlick`), dismiss by a
  drag down, edit lock (`holdsFull`, `isEditing`), keyboard with `NewPlaceCard`, VoiceOver
  (escape, adjustable grabber), Reduce Motion (no springs), the `PlaceSheetCoversMap` map teardown,
  the group list's own release.
- The logo is never under the sheet at rest; with D1 (a), not during a drag either.
- A tap on the floating bar or the map beside or under a card reaches them.
- A0 vs A5 on the same iPhone (Animation Hitches): the hitch time ratio falls, with a target under
  5 ms/s while dragging. That the content's layout and `MapAtlasView` no longer run per frame is
  shown by the code (the stack's proposal no longer depends on the drag; `sheetTop` is written at
  rest only), not by the SwiftUI instrument, too heavy on this iPhone. If it does not, step B is proposed with the
  trace as its reason.
- `task lint`, `task warnings`, `task test` pass; screenshots of card, middle, full in Light,
  Dark, xxxLarge and Vietnamese (no visual change expected beyond A3's single step).

## Files to change

- `Carodo/Features/Map/Views/PlaceSheet.swift`: A1, A3, A4.
- `Carodo/Features/Map/Views/MapAtlasView.swift`, `AtlasMapView.swift` (Coordinator) and possibly
  `DesignSystem/Map/WindowTopReader.swift`: A2.
- `docs/specs/navigation.md` only with D1 (b); `docs/operations/device-testing.md`: A5's results.

## Tests

No pure logic changes in A1, A3, A4 (`SheetDrag`, `PlaceSheetRest` keep their tests). A2 (a):
the margin channel tested on its own (it forwards the top; it is quiet once the sheet covers the
map). The rest is proven on the device (A0/A5) and by the acceptance checks above.

## Non-goals

- Journey Detail's sheet (`JourneyPresentation`, same pattern): after step A pays off, as its own slice.
- Step B: the drag handing off to the scroll in one gesture; a UIKit container; FloatingPanel or any
  package (P6).
- A system sheet for the Map (it would cover the floating bar).
- Any change of look, height or rest.

## Owner decisions

- **D1** The logo during a drag: (a) follows the card, recommended (spec unchanged, MapKit's terms
  kept the whole time) or (b) moves once at rest (simpler, covered while dragging).
- **D2** Card → full: the content takes its full width in one step while the ground animates,
  recommended; or the full sheet keeps the card's 12 pt inset (no width change at all, the full
  sheet's margins grow by 12 pt).
- **D3** The iPhone and a few minutes of the owner's hands for A0 and A5 (the script above), Release,
  unplugged.

## Risks

- A clipped stack still holds its VoiceOver elements below the window; checked with VoiceOver on
  the card (today's `ScrollView` with scroll disabled behaves the same way: to confirm, not assume).
- Files shared with other sessions: `MapAtlasView.swift` (Map work), `PlaceSheet.swift`; checked
  with `git status`/`git log` before editing, only these hunks staged.

## A5 result (2026-12-02)

A first run on the A2 (a) build (584 hitches, 301 flagged GPU work, MapKit 26 % of the main thread)
came from an iPhone warm from an hour of charging and tracing, and still showed the margins set on
every frame keeping MapKit drawing: the owner chose D1 (b). A2 (b): `MapSheetEdge` hands the edge to
the map once it has not moved for 100 ms (a sheet appearing or closing at once), and the logo
moves there in one step (a glide on a spring redrew the map for 0.4 s as the sheet landed, and
the owner felt it as a stutter; without it the stutter was gone, 2026-12-02); `docs/specs/navigation.md` says so.
Then, so a drag down reads as the logo appearing rather than jumping, a resting sheet that starts
to move signals once (`onLift`) and the logo drops under the lowest card in one step until the
sheet rests: one more margin change per drag, which the owner did not feel (2026-12-02, carodo-ios
`caf3e244`; the path that held the logo for a sheet coming down from full went with it, as it no
longer ran).

Then, cooled and unplugged between runs, back to back, Release, wired (Wi-Fi off on the iPhone:
plugged in, it had connected over the network, and those traces saved nothing), 60 s each with one
short script:

| | Before (`f93d8e7b`) | After (A1, A2 (b), A3) |
|---|---|---|
| Hitches | 331 | 184 |
| Hitch time | 3,888 ms (65 ms/s) | 2,542 ms (42 ms/s) |
| Flagged GPU work | 42 | 10 |
| Longest | 138 ms | 292 ms, once, main thread idle |
| MapKit drawing (main thread) | 36 % | 32 % |
| `AtlasMapView.updateUIView` | throughout the drags | at launch only |

The owner felt the after build as clearly smoother. Recorded in carodo-ios
`docs/operations/device-testing.md` (Results, 2026-12-02).
