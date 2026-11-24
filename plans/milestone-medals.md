# Milestone medals (Passport): from the v3 baseline to SwiftUI

Status: S1–S4 done (owner, 2026-11-23); S4 `5c78924` (Provinces, a private medal, global).
S1 `ebd1914` (the medal view, checked on the owner's iPhone), S2 `f9f1ed0` (Road Miles in six
tiers, ADR 0013 rewritten), S3a `b62810a` (the Milestones page, the medal's sheet, the records'
emblem), S3b `eba1655` (the Passport's strip, Next line and records card, the records' page), S3
closed by `626ae82` (the latest medal's entrance), S3c `7f62b9c` (the Passport before the first
drive: Road Miles' six medals locked, "100 km to go", the records' card waiting), all carodo-ios.
History: `design/medals/medals.html` (v3) was the first baseline; the owner then chose Concept A
(`design/medals/Carodo Milestones Badge System-1.png`) with v3's metal ring, settled through
simulator renders.

## Outcome

The Passport's Milestones show Carodo medals instead of `AchievementEmblem`: one SwiftUI view that
draws every kind, tier and state the baseline draws, the same in Light and Dark, legible at the
smallest size it is used at, and checked on an iPhone. Then the catalogue, the Passport row and the
Milestones page follow the baseline, and Provinces becomes a medal.

## Today (audited)

- `Carodo/DesignSystem/Components/AchievementEmblem.swift`: a copper rim and a symbol, states
  `earned(rank:)`, `progress`, `locked`, `record`. An unfinished change (a tyre tread, the mark as
  Road Miles' glyph) sits uncommitted in the working tree; the medal replaces it, so it is dropped.
- Used at four sizes: `PassportStampRow` (46 pt, also for records with `.record`),
  `PassportStampsView` (the All page's cards), `MilestoneDetailView` (the hero),
  `JourneyMilestoneSection` (40 pt, a drive that reached a tier).
- `MilestonePresentation` maps a `MilestoneProgress` to the emblem (rank 1…3 pips) and names tiers
  by stable id, Road Miles `km_100 … km_50000` (7), Faithful Car `km_1000 … km_50000` (4).
- `BadgeCatalogue` (`Core/Domain/Passport/Achievements.swift`): two badges, metrics
  `total_distance_m`, `vehicle_distance_m`; `BadgeLedger` inserts immutable unlocks (ADR 0013).
- Provinces: `PassportAnalysis.provinceFirsts` (each province where a drive first ended), shown
  today as the "new province" highlight; not a badge.
- ADR 0013 says "stamps, not medals", copper and stone only, a 3D stamp in SceneKit when tapped.

## Slices

### S1 · `CarodoMedal`, the view (DesignSystem) — the slice that must look right

- One view, `CarodoMedal(kind:tier:state:size:)`: `kind` road / car(paint) / provinces, `tier`
  0…5 → metal (Bronze, Copper, Pewter, Graphite, Brass, Pearl) and scene light, `state` earned /
  next(share) / locked, `isNew`. Drawn in SwiftUI `Canvas` + `Shape`s on a 120-unit grid scaled to
  the size (one drawing at every size, as the emblem does today); no image asset, no SceneKit.
- Two renderings by size, as the baseline: **compact** (< 64 pt: the number alone on the banner,
  larger; thinner details dropped where they would blur) and **regular**.
- Colours as design tokens: the six metals (hi, mid, lo, ink, gloss), the six skies, the three kind
  colours (`#BD8053`, `#CB5255`, `#219B86`), each checked in Light and Dark; Next and Locked
  opacities per scheme (Dark fades them further so they never glow). The car is drawn in the
  vehicle's own paint; the kind colour stays `#CB5255` for its progress and chip.
- Replaces `AchievementEmblem` at the four call sites. Records keep their own quiet mark (a flat
  copper ring), moved out of the medal into its own small view, so a record never looks like a medal.
- Previews: one matrix per kind × tier × state, Light and Dark, at 40, 46, 72 and 170 pt.
- Evidence before commit: simulator screenshots of the matrix (Light, Dark), then **a device check
  on an iPhone at the smallest size in use (40 pt in Journey Detail, 46 pt on the Passport)**:
  the metal ring's edge, the number on the banner, and Next against Locked.

### S2 · The catalogue and ADR 0013

- Road Miles to six tiers: `km_100`, `km_500`, `km_1000`, `km_5000`, `km_10000`, `km_40075`
  ("Once around the Earth"); `km_25000` and `km_50000` removed outright with their names (owner,
  2026-11-23: no unlock exists outside the owner's tests, so no retired handling for them).
  Faithful Car keeps its four.
- ADR 0013 rewritten in place: medals, not stamps; the metal ladder; the kinds; the motion (once,
  SwiftUI first, SceneKit only if SwiftUI's effects fall short); Provinces as a private-only medal (a place is never published, ADR 0007).
- Strings (English, Vietnamese) for the new tier names; `docs/specs/passport.md` updated.

### S3 · The Passport row, the Milestones page, the sheet

- The Passport: the medals as a row on the page's background like Your regular places
  (`CarodoSectionHeader` + `CarodoTileRow`), "Next" with its bar under it; records stay a card.
- The Milestones page (All): the latest medal as the hero with a faint glow, the tally with one dot
  per medal in its kind's colour, one section per kind (one per car for Faithful Car), a grid of
  medals with the day reached or what is left.
- Records (First drive, Longest drive, …): the emblem's form comes back as their mark (owner,
  2026-11-23): a copper rim, a recessed ivory face, the record's symbol. One metal, no tier, no
  progress, no scene, so a record has the medals' depth yet never reads as one (it can move to a
  newer drive). Replaces the flat `RecordMark`; the shape is `AchievementEmblem` before `ebd1914`.
- The sheet: the medal large, drag to tilt (`rotation3DEffect`, spring back), one turn and a light
  across the metal when an earned medal opens, a success haptic; Reduce Motion rests.

### S4 · Provinces, a medal (plan approved by the owner, 2026-11-23)

**Decided (owner, 2026-11-23):** (1) a province counts once a drive **ended** in it, matched
against the bundled boundaries as the "new province" record is, never a guess; (2) tiers
`prov_5`, `prov_10`, `prov_20`, `prov_34`; (3) deleting drives never takes a medal back (the count
may fall below a tier reached, as Road Miles' distance may); (4) a new boundary layer never
changes an unlock already recorded; only later crossings follow it; (5) **global**: one badge
counting first-level regions (provinces, states) in any country, keyed `<country>-<region>` as
the layers' ids are (`VN-01`); 5/10/20/34 are the base tiers, more may be added later. Only
regions with a bundled boundary layer count (Vietnam today); a country's layer added later counts
its past drives then (inserted as a backfill, never removing one). No Apple geocoding for it:
not the same on two devices, and needs the network.

**Audit (carodo-ios at `7f62b9c`).**
- The offline geodata is reused as it is: `Resources/Geo/vn-provinces.json` (34 features, stable
  ids `VN-01` …), read by `ProvinceBoundaries` into a `BoundaryIndex`; `Province.match` (margin =
  the layer's tolerance + the fix accuracy) is what Provinces Crossed and
  `PassportAnalysis.namingEndProvinces` already call. There is no district layer: Vietnam has had
  no district level since 1 July 2025, and the layer the app bundles is provinces only. A finer
  layer (communes) would be built in carodo-geodata first; not part of S4.
- `PassportAnalysis.provinceFirsts` keys a province by its **display name**; the engine needs the
  feature **id** (a name may be re-spelled by a layer rebuild).
- `AchievementEngine.crossings` sums `CountedDrive.distanceM` per instance; `CountedDrive` has no
  end province. `BadgeLedger` has no `BoundaryIndex`; it runs from `JournalUpkeep.recordMilestones`
  (every journal change) and `PassportViewModel.readLedger`.
- `badge_unlocks.metric` / `threshold` are free text / REAL: **no schema change**. New persisted
  raw values only: metric `provinces_count`, badge id `provinces`, tier ids `prov_*` (invariant 8).
- `BadgeCatalogue.init(json:)` ties `total_distance_m` to `lifetime`; the contract
  (`docs/api/carodo-api.yaml`, `BadgeCatalogue`) lists the metrics and says thresholds are meters.
  The backend does not handle badges yet (no code reads the catalogue).
- Publishing a badge is not wired yet (`BadgeState.publishing`, "slice 4 sends it"): the guard
  that keeps Provinces private goes in now, before anything can send it.
- Presentation assumes distance everywhere: `MilestonePresentation.medal` (figure = threshold /
  1,000), `title` (fallback a distance), `NextMilestone`, the sheet's progress card, the page's
  "so far". `orderedMilestones` sorts lifetime badges by `value`, which would compare meters with
  a count. `CarodoMedal` already draws `.provinces` (`MedalPalette.provinces`, mountains).

**Steps (one commit when proven).**
1. *Domain.* `BadgeMetric.provincesCount = "provinces_count"` (unit: provinces);
   `BadgeCatalogue.provincesID = "provinces"`, tiers `prov_5/10/20/34` with thresholds 5/10/20/34,
   catalogue version 4. A definition knows its unit and whether it may be published (Provinces
   never). `CountedDrive.endProvinceID: String?` (the feature id, nil abroad, near a border or
   with no end).
2. *Engine.* `crossings` takes each drive's increment from the metric: distance as today; for
   `provinces_count`, 1 when the drive's end is a province not counted before (start order, then
   id, so two devices agree), 0 otherwise. `progress(of:)` gives the count as `value`.
   `provinceFirsts` becomes the one function both read: keyed by id, the name kept for display.
3. *Ledger.* `BadgeLedger` takes an optional `BoundaryIndex`; `countedDrives` names each end with
   `Province.match` (inside the `@concurrent` entry: it walks the journal). Without the index (layer
   not read) the Provinces badge is left out of that run: no unlock, and its medal hidden, never
   shown as 0. `JournalUpkeep` and `PassportViewModel` pass `ProvinceBoundaries.index()`
   (`DependencyContainer`).
4. *Privacy.* `BadgeState.publishing` refuses a definition that is not publishable; the served
   catalogue cannot make Provinces publishable; tracking logs gain no province field.
5. *Catalogue and contract.* `init(json:)` accepts `provinces_count` with `lifetime` only;
   `carodo-api.yaml`: the metric added to the examples, "threshold in the metric's unit (meters,
   or a count of provinces)". A contract text change, approved with this plan.
6. *Presentation.* One metric-aware amount (`MilestonePresentation.amount`): distance in the
   person's unit, or "12 provinces" / "12 tỉnh thành" (a plural string); used by the strip's
   spoken line, `NextMilestone`, the sheet, the page's section ("7 provinces so far"). The banner
   shows the tier's own count. Order: Road Miles, Provinces, then the cars (an explicit order, not
   `value`). Kind `.provinces` in `medal(unlock:)` (Journey Detail) and `kindColor`. Tier names
   in the catalog (drafts below).
7. *Docs.* ADR 0013 (Provinces built: its metric, tiers, private only, what counts),
   `docs/specs/passport.md` (Milestones, the sheet, the page), `docs/data-model.md` (the new raw
   values), `docs/sync.md` if its Badges section names the metrics, `docs/design-system.md` only if
   a size or colour changes.

**Tests.** The engine on both sides of each tier (4 and 5 provinces, 33 and 34); the same province
twice counts once; an end abroad, near a border or missing counts none; drive order and ties give
the same crossings on two devices; deleting the drive that reached a tier keeps the unlock; a
backfill over an existing journal inserts without the new dot; no index → no Provinces unlock and
no progress; a layer whose ids differ leaves stored unlocks as they are; sync with two in-memory
databases, unlocks in any order; `init(json:)` keeps and drops the right definitions;
`publishing` refused for Provinces; the amount's strings in both languages; `LocalizationTests`.

**Evidence.** `task lint`, `task warnings`, `task test`; screenshots of the Passport strip, the
Milestones page's Provinces section and its sheet (Light, Dark, xxxLarge, Vietnamese) on sample
data whose ends fall in several provinces (synthetic coordinates, never real ones); a device check
of the Provinces medal at 40 and 72 pt.

**Tier names (approved, 2026-11-23):** `prov_5` New Horizons · Chân trời mới; `prov_10`
Many Lands · Qua nhiều miền đất; `prov_20` Across the Country · Dọc ngang đất nước; `prov_34`
Far and Wide · Khắp muôn nơi (not "34": the badge is global).

The "new province" record stays on the records page (owner, 2026-11-23): it names the latest,
the medal counts them.

## Handoff (2026-11-23, for the next session)

S1–S4 are done; the presentation's cleanup after S4 (`a07833a`: one `MilestoneKind`, medal sizes in `CarodoMedal.Size`; an unknown badge id is TD-93). Next: polish the owner asks for; a country's boundary layer (carodo-geodata)
widens Provinces with no code change beyond bundling it in `ProvinceBoundaries`. Read this
plan, then carodo-ios `docs/specs/passport.md` (sections 4 and All), `docs/design-system.md#milestone-medals`
and `docs/decisions/0013-*`. Carodo's own style decides; no other app is a reference, and none is
named in code, comments, docs or this handbook (owner, 2026-11-23).

- **Where the code is.** `Carodo/DesignSystem/Medal/` (`CarodoMedal`, `MedalScene`,
  `MedalPalette`); `DesignSystem/Components/RecordMark.swift` (the records' emblem: Copper rim,
  ivory face, symbol), `MilestoneProgressBar` (takes a kind's `tint`). In `Features/Passport/Views/`:
  `MilestonePresentation` (pure: `medals`, `featured`, `strip`, `closestNext`, `owner`, `title`,
  `kindColor`; `MilestoneTierMedal` is one tier as a medal), `PassportStampsView` (the Milestones
  page: hero with `HeroRays` and its one-time entrance, tally, a section per milestone),
  `MilestoneMedalSheet` (the fitted glass sheet, `MedalShine`, and the `milestoneMedalSheet(...)`
  modifier both pages use), `PassportMilestones` (the Passport's strip, Next line, count),
  `PassportRecordsCard` + `PassportRecordsView` (`AppRoute.passportRecords`),
  `PassportFirstDriveNote` (the empty Passport: `PassportMedalStrip` locked, `NextMilestone`,
  `PassportRecordsWaiting`).
  `PassportStampsPage.isNew` decides a medal's new dot; `App/PushRoute.swift` lets a sheet's button
  push on the tab's stack.
- **Sizes in use:** 40 (Journey Detail), 72 (the Passport's strip, before the first drive too),
  92 (the page's grid), 150 (hero), 180 (sheet).
- **Decided in S3** (owner, 2026-11-23): no tally dots; the sheet is as tall as its content, never
  full height, on the system's glass, its reached pill wears the Milestones' seal, the next tier
  shows a progress card ("2,610 km / 5,000 km", bar, km to go); the hero's rays are still, its
  entrance runs once per page; records open their own page (not a sheet) and stay quiet: no
  effect on the longest drive, since a record may move and must never read as a medal. Text is
  Copper or neutral, never a kind's colour (2.9 to 4.2 to 1).
- **S3c, the Passport before the first drive** (`PassportFirstDriveNote`): today one card
  "Milestones and records" mixing four tiles. In the new style: the Milestones section with Road
  Miles' six medals locked in the strip and one line for the first medal at 100 km (never a zero),
  then the Personal records card waiting (its mark pending, no value). Check it with the real empty
  database: launch without `-carodo.sampleData`.
- **How it was checked:** `task test` on the shared simulator (`.env` `SIM_ID`); screenshots on one
  simulator of the session's own named `Carodo <task>`, shut down after and deleted at handover
  (carodo-ios `AGENTS.md`, Simulators). Screens reached with AXe; `-carodo.hasCompletedOnboarding YES
  -carodo.sampleData YES`. Motion was checked by recording (`simctl io … recordVideo`) and
  `ffmpeg` frames, since a still is too slow for it. A simulator that refuses input or cannot read
  its displays is usually a full disk.
- **Working tree:** other sessions commit here in parallel. Stage only your paths; never `git rm`
  before your own commit (a staged deletion was once swept into another session's commit); for a
  shared file write `HEAD` plus your hunk and `git update-index --cacheinfo`; for
  `project.pbxproj` run `xcodegen generate` in a clean worktree of `HEAD` plus your files.

## Non-goals

No change to how distance is earned or counted; no SceneKit unless SwiftUI falls short on a
device (owner, 2026-11-23); no Feed publishing of medals; no Cities
(researched separately); no Days recorded (ADR 0013 keeps frequency out).

## Decided (owner, 2026-11-23)

1. The banner always shows the tier's own kilometres (or provinces); only the title, description
   and progress outside the medal follow the person's unit.
2. S1: quality on screen over drawing everything in `Canvas`: `Canvas`, `Shape` and live `Text`
   together, sharp at 40 pt. Checked: Light and Dark, 3 kinds × 6 tiers × 3 states, the ring, the
   figure and Next against Locked at 40 and 46 pt; done with simulator screenshots and an iPhone.
3. S4 waits for its own approval: before any schema or stored value, present the metric's
   definition, its source, what confirms a province was driven, GPS noise, recompute, and
   boundary changes.

4. S1's visual (owner, 2026-11-23, the Hybrid Solid Illustrated Medal): Concept A's solid artwork
   with v3's cast metal ring; the figure on an ivory label inside the bottom of the face, no ribbon
   or tails, no tier stars; the mark's wheel alone as the sun, about 15 % of the face; Faithful Car
   in the vehicle's own paint (`#CB5255` only for its progress and chip); Road Miles keeps the
   Earth at 40,075 km; Next's progress is a fine track inside the ring, which is never cut.
5. No other app is a reference for this work, and none is named anywhere (owner, 2026-11-23).
6. S2 (owner, 2026-11-23): `km_25000`/`km_50000` deleted, not retired; the sheet's motion is
   SwiftUI first, improved with SceneKit only if its effects are not enough.

## Open

- A Faithful Car medal for a motorbike or bicycle still draws a car (the medal has only a car):
  a two-wheeler picture is new artwork, the owner's call.

## Device checks (still required)

The Provinces medal at 40 and 72 pt (Light, Dark); a real drive ending in a new province adds to
the count after it ends.

On an iPhone, Light and Dark: the medal at 40 and 46 pt (ring edge, banner number, Next vs Locked);
the Passport's strip scrolling, then at rest under 1 % CPU; the sheet's tilt, turn, light and
haptic; the hero's entrance and its haptic for a new medal; Reduce Motion on all of them.
