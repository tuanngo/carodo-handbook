# Achievements as criteria over drive facts

Status: **Approved** (2026-11-27). Task 1 done (carodo-ios `f6564aa3`); Task 2 done (carodo-geodata `8a7a59c`, carodo-ios `cdc31157`); Task 3 done (carodo-ios `6860d384`). Task 4 done (carodo-ios `5b235413`): the sheet names the tunnel and the provinces, read back with no schema change.

As built in Task 1: `FactReading` has two cases, `ready` and `pending`. "Unavailable" needs no case
of its own: the leaf decides from the value (weather with both ends unknown is pending). The
`tunnel` leaf takes no parameters until Task 3 adds the setting.

Owner decisions taken (2026-11-27, chat):

1. Refactor Achievements into criteria over per-drive facts **before TestFlight**.
2. `first_tunnel` (Under the Mountain) unlocks on a **mountain** tunnel only; each tunnel's setting
   is classified in `carodo-geodata`, reviewed by hand.
3. `through_the_rain` needs **heavy rain**, from the existing `trip_weather.heavy_rain` only: no
   intensity threshold, no migration.
4. Milestones: no need to move them onto the same mechanism (this plan says why, and what is shared).

## Outcome

Every enabled Achievement is a **criterion**, a small expression over a fixed set of **drive facts**,
evaluated by one engine with one three-valued rule for "pending is not negative". Adding an
Achievement made from facts that already exist then means adding one catalogue entry, not a new
outcome type, a new engine parameter and a new ledger function. A later served catalogue
(Phase 2, below) can only define rules over those facts.

## Audit: what the code does today

Files read: `Carodo/Core/Domain/Passport/Experiences.swift`, `Achievements.swift`,
`Carodo/Core/Achievements/BadgeLedger.swift`, `ProvinceRunCache.swift`,
`Carodo/Core/Domain/Journey/Passage.swift`, `TripWeatherFacts.swift`,
`Carodo/Core/Recording/TripWeather.swift`, `RoadMatch.swift`, `Carodo/Core/Weather/WeatherLookup.swift`,
`WeatherHourReading.swift`, `Carodo/Core/Geodata/GeoLayer.swift`, `DatabaseManager.swift`
(`badge_unlocks`), `docs/specs/achievements.md`, ADR 0013, `docs/api/carodo-api.yaml`
(`/v1/badges/catalogue`), `carodo-geodata/layers/vn-tunnels/catalogue.json`, `lib/osm.mjs`,
`dist/vn-tunnels.json`.

- **One kind = one bespoke path.** `BadgeMetric` holds a case per Achievement
  (`provinceRun`, `firstTunnel`, `throughTheRain`, `vehicleKindsDriven`) and its switches
  (`scope`, `isMilestone`, `isPublishable`). Each has its own outcome enum
  (`ProvinceRunOutcome`, `TunnelPassageOutcome`, `RainDriveOutcome`), its own parameter on
  `ExperienceEngine.crossings/changes`, its own private function in the engine, and its own
  `…Outcomes` reader in `BadgeLedger`. Each outcome enum spells pending / negative its own way.
- **The readers are lazy, and that must stay.** Each `BadgeLedger` reader skips its id once it is
  unlocked, walks drives by end then id, and stops at the first met drive. `province_run` reads the
  track through `JourneyProvinceSource` (`lookUp: false`), with settled outcomes kept in
  `ProvinceRunCache`.
- **Tunnels have no setting.** `Passage.Kind` is `tunnel` or `toll`. `vn-tunnels` is every OSM
  `tunnel=yes` way on a motor road, 300 m or longer ("no feature reviewed by hand"): 50 features,
  28 names, among them urban underpasses (`Hầm Chui HC1-01`, `Hầm chui đầu cầu Trần Thị Lý`,
  `Hầm chui Vành Đai 3`) and a river tunnel (`Hầm vượt Sông Sài Gòn`). They all unlock "Under the
  Mountain" today. A passage stores only `featureID`; its name, and so any setting, is read
  from the layer (`Passage.swift`).
- **Rain is any rain.** `through_the_rain` is `TripWeatherFacts.rain ∈ {part, all}`: one moment
  (start, a full hour, end) with `DriveSky.isRain` (`rain`, `heavyRain`, `storm`; drizzle maps to
  `rain`). `TripWeatherFacts.heavyRain` already exists: true when a known moment's sky is
  `heavyRain` or `storm` (`storm` covers every thunderstorm condition, hail, tropical storm and
  hurricane). `heavyRain` comes only from Apple's condition: cloudy plus precipitation maps to
  `rain`, never `heavyRain` (`WeatherLookup.precipitationSky`).
- **`badge_unlocks.metric` is a stored string** (iOS invariant 8): the raw values `province_run`,
  `first_tunnel` and `through_the_rain` stay as the unlock's label whatever the engine becomes.
- **The served catalogue is milestones only, and not fetched.** `BadgeCatalogue(json:)` decodes
  the contract's `BadgeCatalogue`, but nothing calls it.

Assumed, not checked: the existing `ExperiencesTests` and `BadgeLedger` tests cover each outcome's
pending and negative branches well enough to prove that Task 1 keeps behaviour unchanged. Task 1
reads them first and adds what is missing *before* refactoring.

## Design

### Drive facts (the vocabulary)

A fixed set this build computes on the device, each read as a `FactReading<Value>`:
`.ready(Value)`, `.pending` (not computed yet, stale rules, failed, a gap: may change), or
`.unavailable` (the data will never be there, e.g. neither weather end asked).

| Fact | Value | Source (local only) | Pending when |
|---|---|---|---|
| `provincesCrossed` | `Bool` (`ProvincesCrossed.isShown`) | `JourneyProvinceSource`, `lookUp: false`, cached | pending / unavailable route, read error |
| `tunnels` | `[TunnelFact]`: `at`, `lengthM`, `setting` | `road_match` + `trip_passages`, setting from the `vn-tunnels` layer by `featureID` | no done row, `version < RoadMatch.rulesVersion`, layer not read |
| `weather` | `rain: RainShare`, `heavyRain: Bool`, `isUnknown` | `trip_weather` | no row, `version < TripWeatherFacts.rulesVersion` |

The facts carry no speed, no time of day and no counts across drives: ADR 0013's exclusions
cannot be expressed, so a later served rule cannot reach them either.

### Criteria

```swift
indirect enum ExperienceCriterion: Hashable, Sendable {
    case provincesCrossed
    case tunnel(settings: Set<TunnelSetting>, minLengthM: Double?)   // met at the earliest matching passage
    case rain                                                         // rain ∈ {part, all}
    case heavyRain
    case all([ExperienceCriterion])
    case any([ExperienceCriterion])
}
enum CriterionVerdict { case met(at: Date?), notMet, pending }
```

- **Three-valued logic, once** (Kleene): `all` is `notMet` if any part is `notMet`, else `pending`
  if any part is `pending`, else `met`; `any` is `met` if any part is `met`, else `pending` if any
  part is `pending`, else `notMet`. A fact that is `.unavailable` gives `pending` for its leaf
  (never negative proof), matching today's "unavailable is never dry".
- **`earned_at`:** the drive's end unless a leaf names a moment (a tunnel passage's `at`); `all`
  takes the latest leaf moment, `any` the earliest met one. That keeps today's `first_tunnel` and
  `through_the_rain` times.
- **Only the facts it needs.** `criterion.requiredFacts` names them. The ledger reads only those,
  drive by drive in end order, stops at the first `met`, and skips an id already unlocked. This
  keeps today's laziness (the province track is read only for `province_run`, and only until it
  unlocks).
- `ExperienceDefinition` = stable `id` + stored `metric` label (unchanged raw value) + `criterion`.
  `ExperienceEngine` loops definitions × ordered drives and evaluates; it loses its three
  parameters and three private functions.
- **`two_ways` stays as it is.** It is a rule across drives (both kinds seen), not over one drive,
  and it is deferred. Its function is kept apart from the criterion engine and is still not in the
  enabled set. A rule across drives would be a new criterion family, designed when one is needed.

### Files

- New `Carodo/Core/Domain/Passport/ExperienceCriterion.swift`: `FactReading`, `DriveFacts`,
  `TunnelFact`, `ExperienceCriterion`, `CriterionVerdict`, `evaluate`, `requiredFacts`. Pure and
  `nonisolated`, no SwiftUI.
- `Experiences.swift`: definitions carry criteria; the engine evaluates them; the three outcome
  enums are removed.
- New `Carodo/Core/Achievements/DriveFactReader.swift`: reads one drive's required facts from
  `provinceSource`, `passageStore`, `weatherStore` and the tunnel layer. It replaces
  `provinceRunOutcomes`, `tunnelOutcomes` and `rainOutcomes` in `BadgeLedger`. `ProvinceRunCache`
  keeps caching the settled `provincesCrossed` reading (renamed only if its name stops fitting).
- `BadgeMetric`: the experience cases stay as stored labels; their switches stay as they are.

## Tasks

Each task is one commit and one finished outcome. Checks for each: `task lint`, `task warnings`,
`task test`.

### Task 1: refactor with no change in behaviour (iOS)

1. Read `CarodoTests/Core/Domain/Passport/ExperiencesTests.swift` and the ledger tests. Add any
   missing case on both sides for today's three rules, and run them green **before** the refactor.
2. Build the criterion types, the evaluator and `DriveFactReader`. Express the three rules
   exactly as today: `.provincesCrossed`, `.tunnel(settings: all, minLengthM: nil)`, `.rain`.
3. Run the same tests unchanged: they must pass.
4. New `ExperienceCriterionTests`: the Kleene truth tables for `all` and `any` (met, notMet,
   pending in every combination), `earned_at` selection, and `requiredFacts`. A ledger test proves
   only the required facts are read, and that reading stops after the first met drive and is
   skipped once the id is stored.

Acceptance: no unlock differs on the sample journal and on a pulled `drive-data/` database replayed
read-only (counts and `earned_at` before and after, given in the report).

### Task 2: tunnel setting in the geodata layer (carodo-geodata, then carodo-ios)

1. `layers/vn-tunnels/catalogue.json` gets a hand-reviewed `settings` table keyed by the OSM way
   id (stable, `GeoFeature.id`): `mountain`, `water` (under a river or the sea) or `urban`
   (an underpass). The build **fails on a tunnel with no setting**, so a rebuild that brings new
   tunnels must classify them by hand. The `reviewed` line is updated with the date.
2. Output: an optional `setting` field per tunnel feature. It is additive, so the layer `format`
   stays 1 and old readers ignore it.
3. Copy `dist/vn-tunnels.json` to `carodo-ios/Carodo/Resources/Geo/`. `GeoLayer` decodes
   `setting` as optional, into a `TunnelSetting` enum (raw values are data, never renamed).
   Damaged-input test: an unknown setting value reads as nil, never a crash.
4. carodo-geodata README: the layer's row says its features carry a reviewed setting.

As built: `RoadMatch.rulesVersion` went 3 → 4 anyway. Copying in a layer build requires it
(`RoadMatchTests` pins each version's builds), so every drive is matched again once. Until then,
`first_tunnel` reads as pending. The setting itself is read from the layer at evaluation time.

### Task 3: the two rules change (iOS)

1. `first_tunnel` → `.tunnel(settings: [.mountain], minLengthM: nil)`. A passage whose feature is
   missing from the layer, or has no setting, reads as `pending` for that passage, never as "not a
   mountain". The drive is `met` as soon as one passage is a known mountain tunnel.
2. `through_the_rain` → `.heavyRain`. `heavyRain == false` with `isUnknown` is `pending`
   (unavailable), never negative. Facts below `TripWeatherFacts.rulesVersion` are pending, as now.
3. Tests on both sides: urban, water and mountain tunnels on one drive, a missing feature, a
   missing layer; light rain only, heavy rain at one hour only, storm only, both ends unknown,
   stale version.
4. Copy (Passport catalog, English and Vietnamese, owner to approve; drafts below) and symbol:
   `cloud.heavyrain.fill` for rain.
5. Docs in the same commit: `docs/specs/achievements.md` (catalogue table, acceptance, surface),
   ADR 0013 amended in place (criteria over facts; the two rule definitions),
   `docs/architecture.md#algorithms--one-per-problem` if it lists experience evaluation.

Draft copy:

| Key | English | Vietnamese |
|---|---|---|
| `achievements.firstTunnel.title` | Under the Mountain | Xuyên lòng núi |
| `achievements.firstTunnel.detail` | Drive through a mountain tunnel. | Lái xe xuyên qua một hầm núi. |
| `achievements.throughTheRain.title` | Through the Rain | Vượt mưa to |
| `achievements.throughTheRain.detail` | Drive through heavy rain. | Lái xe qua một cơn mưa to. |

## Milestones: not on the same engine

The two families ask different questions:

- **Milestone:** a running **aggregate over the whole journal** (sum of distance, count of distinct
  end regions, per vehicle or for a lifetime) crossing **tiers** of a ladder. The drive that
  earns it is the one that pushes the total past a threshold. Its tunable part is the thresholds,
  which the served `BadgeCatalogue` already covers.
- **Achievement:** a **predicate on one drive's facts**, once. The earning drive is the first that
  meets it.

Writing milestones as criteria would need an aggregation layer (sum, distinct, per scope, tiers)
for three metrics that do not change. That is more code, and nothing gets easier. What they
genuinely share, they already share or will share:

- `BadgeUnlock`, `badge_unlocks`, `AchievementEngine.changes(computed:stored:)` (insert and move
  earlier), the quiet-backfill rules;
- one served catalogue document later (Phase 2): milestone thresholds and experience criteria in
  one response, each section validated against its own whitelist.

Recommendation: keep `AchievementEngine` as it is.

## Phase 2 (not in this plan's build): a served catalogue for Achievements

Outline only. It needs its own approval because it changes a contract (P6).

- `GET /v1/badges/catalogue` gains an `experiences` section: id, criterion as JSON
  (`{"all":[{"fact":"tunnels","setting":["mountain"],"minLengthM":1000},{"fact":"heavyRain"}]}`),
  names in English and Vietnamese, a symbol from the app's allow-list, enabled.
- The app decodes against the fact vocabulary. It drops an entry with an unknown fact, operator or
  symbol, and drops an id whose criterion differs from the one this build knows for it (an id
  never changes its rule). The bundled copy is the fallback; the newer version wins; ETag.
- Fetched through `BackendService`, on a schedule when online. Recording and reconcile never wait
  for it (P1, P7).
- Backend: the catalogue is served from configuration in `carodo-app`, with the same validation in
  its tests.

## Non-goals

- No schema, sync or API change in Tasks 1–3. No migration.
- No intensity threshold for rain, and no new weather field.
- No change to milestones, Faithful Car, records or `two_ways`.
- No automatic tunnel classification from water or land-use data (50 features are reviewed by
  hand instead).

## Owner decisions still needed

1. **Copy** (table above): approve or change the titles and details. Recommendation: the drafts.
2. **`storm` counts as heavy rain** (today's `heavyRain`, every thunderstorm condition included).
   Recommendation: keep it, as decided ("only the existing `heavyRain`").
3. **Unlocks already on the owner's iPhone** under the old rules (an urban tunnel, light rain)
   stay: ADR 0013 makes an unlock an immutable fact. Recommendation: leave them (pre-release,
   owner's device only; testers start fresh).
4. **Plan order:** Task 1 → 2 → 3, one commit each, Task 3 after the copy is approved.

## Validation

- `task lint`, `task warnings`, `task test` after the last change of each task.
- Task 1: before/after unlock list on a pulled database (read-only).
- Task 3: screenshots of the Passport strip and sheet (Light, Dark, xxxLarge, Vietnamese).
- Device: none beyond Task 3's screenshots (no tracking or background change).

---

# Wave 2: moments lived and loops (Tasks 5–8)

Status: **Approved** (2026-11-27). Task 5 done (spike, no code); Task 6 done (carodo-ios `325e123a`); Task 7 done (carodo-ios `6d893c2e`, with the Passport showing earned Achievements only); Task 8 done (carodo-ios `86e984b6`; a real 50 km loop pending, PV-53); Task 9 done (carodo-ios `91d17d03`). Wave 2 complete.

Owner decisions taken (2026-11-27, chat):

1. **First Light** (`first_light`, a stable id already in the catalogue): a drive under way as the
   sun came up, never "started between 4 and 7" (that would be a target to get up for).
2. **Midnight Cruise** (new stable id `midnight_cruise`): one-shot, around midnight (23:00–04:00 in
   the drive's own zone). Not encouraged: a memorable moment recognised once, never a tier, a
   count, a streak or a reminder. ADR 0013 is amended for it.
3. **Full Circle** (`full_circle`, a stable id already in the catalogue): a spike on real drives
   first (figures only, no unlock), then the loop rule and its tiers.
4. Full Circle tiers **50 / 150 / 300 km** for now, more to be added later (owner, 2026-11-27,
   after the spike; this replaces the earlier "below 200 km"). A loop counts from 50 km.
5. Midnight Cruise needs at least **15 minutes** inside 23:00–04:00.
6. Titles: **First Light / Đón bình minh**, **Midnight Cruise / Chuyến xe nửa đêm**.
7. **Times earned**, a neutral figure in the earned sheet ("7 drives through a mountain tunnel"),
   never a target, a tier or "N more to go". It is counted when the sheet opens, from the drives
   (nothing stored), for: Under the Mountain, Through the Rain, Across the Line (only the drives
   whose provinces are already known), Full Circle (per tier) and First Light. **Not shown for
   Midnight Cruise.** Its figure can be counted from the drives at any time, so nothing is lost
   by not showing it.

## Audit: what exists

- **Part of day:** `PartOfDay` (`Core/Domain/Journey/PartOfDay.swift`): `late_night` 00–04,
  `early_morning` 04–07, read in the drive's zone (`trips.time_zone`, `Journey.localCalendar`).
  `PassportFacts.DriveFact` carries `startedAt`, `endedAt` and `timeZone`.
- **Daylight:** `trip_weather` stores no per-moment day/night flag: only `startSunlit` /
  `endSunlit` (daylight **and** UV ≥ 3), which is not sunrise. Apple's `isDaylight` lives in the
  hour cache for a week only. **No solar calculation exists in the codebase.**
- **Positions:** `trips.start_latitude/longitude` and `end_latitude/longitude` (derived, on the
  device).
- **Distance:** `trips.distance_m` (GPS).
- **Loops:** only `RouteGlyphMaker`'s `isLoop` (ends within max(50 m, 4 % of the frame)), a
  drawing test. The draft says that ends meeting alone is not a loop (an out-and-back meets too).
  No loop algorithm exists.
- **Tiers:** experiences are one-shot (`tier_id = earned`); `badge_unlocks.tier_id` already holds
  any tier id, so tiers need no schema change.

## Design

- **New facts** (still local, still no speed and no count across drives):
  - `localWindow`: the drive's start and end as clock times in its own zone.
  - `sunAtEnds`: the sun's elevation at the drive's start (start position, `startedAt`) and end
    (end position, `endedAt`), from a pure solar-position function (`SunPosition`, the NOAA
    approximation, about ±1 minute at the latitudes driven). No network, so it holds for every
    past drive. A drive with no start or end position is pending.
- **New leaves:**
  - `sunrise`: the sun below the horizon at the start (elevation < −0.833°, the standard
    sunrise) and above it at the end; met at the drive's end.
  - `underWay(from: 23:00, to: 04:00, atLeastS:)`: the drive spends at least `atLeastS` inside that
    clock window in its own zone, across midnight; met at the drive's end. Recommendation:
    `atLeastS` = 15 min, so a drive that only brushes 23:00 does not count.
- **Tiered experiences:** an `ExperienceDefinition` may carry tiers, each the same criterion with a
  threshold (Full Circle: a loop of at least N km). Each tier is its own unlock (`tier_id` such as
  `km_50`), one-shot, earned on the first drive that meets it. No progress bar.
- **ADR 0013 amendment:** time of day may be an Achievement **only** as one moment lived, earned
  once: never a tier, a count, a streak, a progress bar or a nudge. The vocabulary statement
  changes from "no time of day" to that rule.

## Tasks

### Task 5: Full Circle spike (no product code)

An opt-in `DriveData` test (skipped without `CARODO_DRIVE_DATA`) over every drive in
`drive-data/`. For each drive it prints:

- the distance between its ends;
- the retrace share by grid cell, and the length-weighted corridor overlap;
- the direction of the overlap (the same way, or back the way it came);
- the distance.

The report proposes a rule that separates loops from out-and-backs and errands, with each drive's
verdict and the drives the rule finds ambiguous (which then unlock nothing). It also checks the
tiers (50 / 150 km) against what the journal holds. The results stay in the scratchpad: no
coordinates in a commit, nothing sent out. The owner approves the rule and the tiers before Task 8.

### Spike result (Task 5, done 2026-11-27)

The spike looked at 50 pulled drives:

- **None of 50 km or more closes a loop.** All 8 such drives are one-way.
- **19 drives end near their start (≤ 500 m).** They fall into three groups:
  - 13 out-and-back: retrace 0.21–0.44, roundness (isoperimetric ratio) 0.01–0.12;
  - 4 short true loops: retrace 0.00–0.07, roundness 0.30–0.66;
  - 2 ambiguous.

Approved rule (owner, 2026-11-27):

- the ends are within max(500 m, 1 % of the distance);
- **roundness ≥ 0.10** is the main condition;
- **retrace ≤ 0.15** (75 m cells and their neighbours, reached again ≥ 500 m later);
- going out on one road and back on another, parallel one counts as a loop;
- anything between the thresholds is ambiguous and unlocks nothing.

A real loop of 50 km or more is still to be checked once one is driven (an entry in technical
debt with Task 8).

### Task 6: tiers in the experience engine (refactor, no behaviour change)

`ExperienceDefinition` gains optional tiers. The engine emits one unlock per tier met. The three
enabled experiences keep their single `earned` tier. Same parity check as Task 1 on the pulled
databases.

### Task 7: First Light and Midnight Cruise

- `SunPosition` with tests against published sunrise times (several latitudes, dates and zones,
  both sides of the horizon).
- The `localWindow` and `sunAtEnds` facts and the `sunrise` and `underWay` leaves, each tested on
  both sides:
  - First Light: a drive ending one minute before sunrise does not count; one ending one minute
    after does.
  - Midnight Cruise: 14 and 15 minutes inside the window; the window crossing midnight; a drive in
    another zone.
- Catalogue: `first_light` and `midnight_cruise` enabled.
- Art: `sunrise.fill`, `moon.stars.fill`.
- Copy (owner approves):

  | Id | English | Vietnamese |
  |---|---|---|
  | `first_light` | First Light: "Drive as the sun comes up." | Đón bình minh: "Lái xe khi mặt trời vừa lên." |
  | `midnight_cruise` | Midnight Cruise: "A drive under way around midnight." | Chuyến xe nửa đêm: "Một chuyến xe quanh nửa đêm." |

  The copy states a moment and never invites ("drive at night" is never said).
- The ADR 0013 amendment and `docs/specs/achievements.md` change in the same commit. Screenshots
  are taken for both.

### Task 8: Full Circle with tiers (after the spike is approved)

- The loop algorithm from Task 5, in `Core/Domain` with its `Configuration`, and its row in
  `docs/architecture.md#algorithms--one-per-problem`.
- A `loop` fact, read from the track once per drive, cached like the province fact.
- Tiers as approved.
- Copy: Full Circle / Trọn vòng, one line per tier.
- The sheet names the tier reached.
- Screenshots are taken for the sheet.

### Task 9: times earned in the sheet

The neutral count of decision 7, read when the sheet opens, for every Achievement except Midnight
Cruise. Tests cover each count. Screenshots are taken.

## Order

Task 5 (the spike), then 6, 7, 8 and 9.

## Non-goals

- No schema, API or sync change.
- No sunrise from Apple Weather.
- No night tiers.
- No reminder or suggestion to drive at a time of day.
- No Golden Hour (it stays in research).
