# Meaningful detected places Implementation Plan

Status: Done (feat/meaningful-detected-places on carodo-ios), 2026-11-21.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create fewer, meaningful car-only detected places (DNF matching rules + GPS merge), and thin the Map place card so empty visits show nothing and Find Nearby / Rename live in Save.

**Architecture:** Pure matching and merge live in `PlaceDetection` (`Configuration` thresholds, clause evaluation, keep-first-centre radius expand). `PlaceDetection.run` becomes car-gated and may ask Apple before creating an S2 stop; `PointMatchStore` exposes the journey’s vehicle class and re-queues `poiMatch` when the vehicle becomes a car. `PlaceCard` drops the empty-visit line, gates Details to large, and keeps only Save/Edit on medium.

**Tech Stack:** Swift 6, SwiftUI, GRDB, XCTest, `task test` / `task lint` (carodo-ios).

**Spec:** [`../drafts/meaningful-detected-places.md`](../drafts/meaningful-detected-places.md) (Approved 2026-11-21). Behaviour ships into `carodo-ios/docs/specs/places.md` + `navigation.md` in the docs task; delete the handbook draft in that same change.

## Global Constraints

- Carodo-ios `AGENTS.md`: P1/P5, pure detection (inject config/`now`), no `!` / `try!`, localization en+vi, format with bundled swift-format, stage only own paths, one finished outcome per commit when proven.
- Matching thresholds start as hypotheses: `longStopS = 900`, `poiStopS = 480`, `mergeDistanceM = 120`, `mergeMarginM = 40`; bump `PlaceDetection.rulesVersion` to `2`.
- Memorable POI allow-list (Apple raw strings): GasStation, EVCharger, Cafe, Restaurant, Bakery, Park, NationalPark, Beach, Hotel, FitnessCenter; Store and FoodMarket allowed; PublicTransport and Parking stay excluded.
- Do not bulk-delete existing detected / Geofency rows.
- Visit definition unchanged (drive **end** only); card shows no filler when visit list is empty.

## Review Focus

1. Motorbike journey with long stops → matched, **zero** new places (cars-only).
2. Two stop estimates ~100 m apart, radii 25 m → **one** place, first centre kept, radius expanded (not two pins).
3. Stop 10 min + memorable cafe online → place; same stop offline-only-S2 → journey stays unmatched (retry).
4. Detected place, zero end-visits → medium card has header + Save only (no “No drive ended…”).
5. Saved place merge: candidate near Home → no resize of saved radius.

---

## File map

| File | Role |
|---|---|
| `Carodo/Core/Domain/Places/PlaceDetection.swift` | Config, candidate kind/duration, clauses, merge, `rulesVersion` |
| `Carodo/Core/Domain/Places/StopPlaceResolver.swift` | Optional: shared memorable-category helper, or keep allow-list only on `PlaceDetection.Configuration` |
| `Carodo/Core/Recording/PlaceDetectionRun.swift` | Car gate, S2 ask-before-create, merge updates to live detected places |
| `Carodo/Core/Repositories/TripStores.swift` | `PointMatchStore.vehicleClass(forJourney:)` |
| `Carodo/Core/Persistence/GRDBJourneyRepository+Places.swift` (and fakes in tests) | Implement vehicle class; apply radius/`poi_id` updates on merge in `savePointMatch` or a sibling write |
| `Carodo/Core/Persistence/GRDBJourneyRepository+Edits.swift` | `forgetEnrichments([.poiMatch])` when `setChosenVehicle` assigns a car (or any vehicle change that can enable detection) |
| `Carodo/Features/Map/Views/PlaceCard.swift` | Thin medium card |
| `Carodo/Features/Places/Views/PlaceEditorPanel.swift` | Find Nearby entry when promoting/editing from Map Save if not already reachable via Name |
| `CarodoTests/Core/Domain/Places/PlaceDetectionTests.swift` | Clause, merge, threshold tests |
| `CarodoTests/…` (run / store fakes as today) | Car gate, S2 unmatched, vehicle re-queue |
| `carodo-ios/docs/specs/places.md`, `navigation.md` | Spec cutover |
| `carodo-handbook/drafts/meaningful-detected-places.md` | Delete on ship |

---

### Task 1: Pure matching rules + merge

**Files:**
- Modify: `Carodo/Core/Domain/Places/PlaceDetection.swift`
- Test: `CarodoTests/Core/Domain/Places/PlaceDetectionTests.swift`

**Interfaces:**
- Consumes: existing `Candidate`, `Place.contains`, `Geo.distance`
- Produces:
  - `PlaceDetection.rulesVersion == 2`
  - `Configuration.longStopS`, `poiStopS`, `mergeDistanceM`, `mergeMarginM`, `memorableCategories: Set<String>`
  - `Candidate` carries enough to know endpoint vs stop duration (e.g. `durationS: TimeInterval?` nil for start/end)
  - `static func memorablePOI(_ poi: POICandidate?, configuration: Configuration) -> Bool`
  - `static func shouldCreate(_ candidate: Candidate, memorablePOI: Bool, configuration: Configuration) -> Bool` — implements E1 ∨ S1 ∨ S2 **without** `isCar` (caller gates car)
  - `enum MatchDisposition: Equatable { case create; case merge(into: Place, newRadiusM: Double, adoptPOI: POICandidate?) }`
  - `static func disposition(for candidate: Candidate, among live: [Place], memorablePOI: Bool, configuration: Configuration) -> MatchDisposition?` — `nil` = skip (inside private / covered without merge create); merge keeps **existing** centre; `newRadiusM = min(cap, max(place.radiusM, distance(centre, candidate) + candidate.positionM))`; `adoptPOI` only if place has no `poiID` and POI still resolves against **kept centre** (builder: call resolver evidence for centre or distance-to-centre ≤ accept)

- [ ] **Step 1: Write failing tests** (extend `PlaceDetectionTests`)

  - `testStopBelowPoiStopSIsNotACandidate` — stop duration `poiStopS - 1` → not in `candidates` (or `shouldCreate` false); endpoint still can.
  - `testClauseS1AtLongStopS` — stop exactly `longStopS` → `shouldCreate` true with `memorablePOI: false`; `longStopS - 1` → false without POI.
  - `testClauseS2WithMemorablePOI` — duration `poiStopS`, `memorablePOI: true` → true; non-memorable category → false.
  - `testEndpointCreatesWithoutPOI` — start/end candidate → true with `memorablePOI: false`.
  - `testMergeKeepsFirstCentreAndExpandsRadius` — existing detected at east 0 radius 25; candidate east 100 (`mergeDistanceM` allows) → `.merge`, same place id/centre, larger radius, ≤ cap.
  - `testMergeDoesNotResizeSavedPlace` — saved Home within merge distance → disposition that creates nothing / skip (no radius write).
  - Update `testAStopMakesAPlaceFromFiveMinutes` and `testTwoPointsAtOneSpotMakeOnePlace` to the new thresholds/merge (300 s no longer creates; ~100 m may merge).

- [ ] **Step 2: Run tests — expect FAIL**

```bash
cd /Users/tuanngo/code/carodo/carodo-ios && task test -- -only-testing:CarodoTests/PlaceDetectionTests
```

Expected: FAIL (missing APIs / old assertions).

- [ ] **Step 3: Implement Configuration, candidate duration, `shouldCreate`, `disposition`, bump `rulesVersion` to 2**

Keep `newPlaces` either deprecated in favour of `disposition` loop or reimplemented using it so existing call sites compile.

- [ ] **Step 4: Run tests — expect PASS**

Same command as Step 2. Expected: PASS.

- [ ] **Step 5: Commit** (only if owner asked to commit / execution method says so; otherwise leave uncommitted until the slice is proven)

```bash
git add Carodo/Core/Domain/Places/PlaceDetection.swift CarodoTests/Core/Domain/Places/PlaceDetectionTests.swift
git commit -m "$(cat <<'EOF'
feat(places): meaningful detection rules and gps merge

EOF
)"
```

---

### Task 2: Run path — car gate, S2 ask-before-create, persist merges

**Files:**
- Modify: `Carodo/Core/Recording/PlaceDetectionRun.swift`
- Modify: `Carodo/Core/Repositories/TripStores.swift` (`PointMatchStore`)
- Modify: `Carodo/Core/Persistence/GRDBJourneyRepository+Places.swift` (+ any in-memory/fake store used by tests)
- Modify: `CarodoTests/Core/Domain/Places/PlaceDetectionTests.swift` (run-level cases already in file)

**Interfaces:**
- Consumes: Task 1 APIs
- Produces:
  - `PointMatchStore.vehicleClass(forJourney id: UUID) async throws -> VehicleClass?`
  - `savePointMatch` (or new `savePointMatch(journey:created:updated:version:at:)`) persists **new** places and **updates** merged detected rows (`radius_m`, optional `poi_id` / `poi_checked_at`) in one transaction
  - `PlaceDetection.run`: if `vehicleClass != .car` → `savePointMatch` with empty creates/updates, mark matched, continue
  - Per candidate: compute disposition; for `.create` needing S2 only, ask Apple first; if ask fails and no E1/S1 path → **do not** mark journey matched (existing failure/backoff); if E1/S1 already creating other candidates, still match those — for a **single** candidate that is S2-only and offline, leave unmatched
  - Prefer E1/S1 creates before spending budget on S2 asks when `requests + remainingAsks` would exceed budget (first journey of a run still always proceeds)

- [ ] **Step 1: Write failing run/store tests**

  - Motorbike track with long stop → `made == 0`, journey in `matched`.
  - Car + S2-only stop, search throws offline → `matched` does not include journey, `retryLater` / failure set.
  - Car + merge into existing detected → `made` counts creates only; store shows expanded radius on existing id.

- [ ] **Step 2: Run — expect FAIL**

```bash
cd /Users/tuanngo/code/carodo/carodo-ios && task test -- -only-testing:CarodoTests/PlaceDetectionTests
```

- [ ] **Step 3: Implement `vehicleClass(forJourney:)`, save updates, and `run` control flow**

Fail closed: `nil` class → treat as non-car (matched, no places).

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit** (when committing)

```bash
git commit -m "$(cat <<'EOF'
feat(places): car-only place detection run with merge writes

EOF
)"
```

---

### Task 3: Re-queue point match when vehicle becomes a car

**Files:**
- Modify: `Carodo/Core/Persistence/GRDBJourneyRepository+Edits.swift` (`setChosenVehicle`)
- Test: add/extend a persistence or places test that asserts `poiMatch` enrichment is forgotten after assigning a car (pattern: `forgetEnrichments` usage in joins/edits)

**Interfaces:**
- Consumes: `Self.forgetEnrichments([.poiMatch], …)`
- Produces: after `setChosenVehicle` sets a vehicle whose class is `.car` (look up body style / class in the same write), forget `poiMatch` for that trip so `rulesVersion` queue picks it up. If clearing vehicle or setting non-car, still forget `poiMatch` so a later car assignment is clean (builder call: always forget on vehicle change is OK and simpler).

- [ ] **Step 1: Failing test** — journey matched under v2 as non-car / empty; `setChosenVehicle(car)`; `journeysAwaitingPointMatch(below: rulesVersion)` contains it again.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement forget in `setChosenVehicle` write**

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit** (when committing)

```bash
git commit -m "$(cat <<'EOF'
fix(places): re-queue point match when the vehicle changes

EOF
)"
```

---

### Task 4: Thin Map place card + Save-flow naming

**Files:**
- Modify: `Carodo/Features/Map/Views/PlaceCard.swift`
- Modify: `Carodo/Features/Places/Views/PlaceEditorPanel.swift` (and/or `PlaceEditorModel`) if Find Nearby must appear during Save/promote
- Catalog: only if new strings are required (prefer removing `.Common.placeNoVisits` use on this card; keep string if used elsewhere)
- Previews: `Carodo/Previews/Map/PlaceCard+Previews.swift` if states change
- Test: UI logic covered by existing presentation tests if any; otherwise manual simulator evidence (Light/Dark/xxxLarge/VI) per AGENTS — no production QA hooks

**Interfaces:**
- Consumes: existing `PlaceVisitsPage`, `isExpanded` / detent from `PlaceSheetScroll`
- Produces: medium card = header + (visits block **iff** `!page.visits.isEmpty`) + single Save/Edit action; **no** empty-visit Label; `details(page)` only when `isExpanded`; remove `namingButtons` from medium actions; Find Nearby available from Save editor path (reuse `PlaceNearbySheet` / card’s existing nearby closure wired into editor, or Name field only + Find Nearby button on panel for detected promotion)

- [ ] **Step 1: Adjust card structure** (no unit test required if behaviour is structural; add a small ViewInspector-free test only if the repo already tests PlaceCard — it does not; skip)

- [ ] **Step 2: Build**

```bash
cd /Users/tuanngo/code/carodo/carodo-ios && task build
```

Expected: success, no warnings in touched files.

- [ ] **Step 3: Simulator evidence** — detected with visits; detected with zero visits (no empty line); Save opens editor; Details visible only at large. Light + Dark; xxxLarge; Vietnamese if copy remains.

- [ ] **Step 4: `task format` on touched Swift; `task lint`**

- [ ] **Step 5: Commit** (when committing)

```bash
git commit -m "$(cat <<'EOF'
fix(map): thin detected place card; naming in save flow

EOF
)"
```

---

### Task 5: Specs and draft cutover

**Files:**
- Modify: `carodo-ios/docs/specs/places.md` (Detected places, thresholds table, Map card / naming)
- Modify: `carodo-ios/docs/specs/navigation.md` (place card contents)
- Delete: `carodo-handbook/drafts/meaningful-detected-places.md`
- Modify: `carodo-handbook/drafts/README.md` (remove row)
- Modify: `carodo-handbook/plans/meaningful-detected-places.md` status → Done when shipped

- [ ] **Step 1: Update places.md / navigation.md** to match Approved design (cars only, clauses, merge keep-centre, card layout, hypotheses table). Code and ADRs win if anything still disagrees — say so in the PR/report.

- [ ] **Step 2: Delete handbook draft; update drafts README**

- [ ] **Step 3: Commit docs with the code change that ships, or one docs commit if code already landed**

```bash
git commit -m "$(cat <<'EOF'
docs(places): meaningful detected places rules and thin map card

EOF
)"
```

---

## Self-review (plan author)

| Spec section | Task |
|---|---|
| DNF clauses E1/S1/S2 + thresholds | 1 |
| Cars only + fail closed | 2 |
| S2 offline unmatched | 2 |
| Merge keep centre / expand / no saved resize | 1–2 |
| POI adopt on merge vs kept centre | 1 |
| Vehicle re-queue | 3 |
| Card: no empty line; Save only; Details large; Find Nearby in Save | 4 |
| No bulk delete Geofency | Global / non-goal |
| Spec cutover | 5 |

Review Focus items each have a named test or simulator check in Tasks 1–4.

---

## Execution

Plan complete and saved to `carodo-handbook/plans/meaningful-detected-places.md`.

Please review the plan. Which execution approach would you prefer?

- **Subagent-driven** — A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** — I implement every task myself in this session, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end.

**For this plan I recommend Native**, because the five tasks share one type (`PlaceDetection` / `run` / card) and a mid-session implementer keeps the interfaces consistent with less handoff loss. A shipped mistake here is noisy Map pins or wrong merge — covered by unit tests in Tasks 1–2 before UI.

Does the plan capture what you want, and which approach should we use?
