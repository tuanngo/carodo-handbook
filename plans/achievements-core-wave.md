# Achievements Core Wave Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the first two illustrated Achievements — `two_ways` and `province_run` — into the
device ledger and Passport, offline-first and private by default, without enabling the rest of
the catalogue.

**Architecture:** Keep Milestones (`AchievementEngine` + `BadgeCatalogue.bundled`) unchanged.
Add a parallel pure `ExperienceEngine` + `ExperienceCatalogue` (enabled ids only) that writes the
same immutable `badge_unlocks` rows. `BadgeLedger.reconcile` runs milestones, then experiences.
`province_run` evaluates with cache/boundaries only (`lookUp: false`); pending drives are skipped,
never treated as negative. Presentation is a separate illustrated family — never `CarodoMedal`.

**Tech Stack:** Swift 6, SwiftUI, GRDB `badge_unlocks` / `badge_states`, `ProvincesCrossed` /
`JourneyProvinceSource`, Passport UI, String Catalogs (EN/VI).

**Spec:** [`../drafts/passport-achievements.md`](../drafts/passport-achievements.md) (Catalogue
Accepted). Ship gates and unlock rules there win. Move into `carodo-ios/docs/specs/` in Task 1.

## Global Constraints

- Enable **only** `two_ways` and `province_run`. Do not define unlock paths for
  `another_country`, enrichment ids, Full Circle, First Light, or Golden Hour in this slice.
- Keep the nine stable ids listed in the catalogue; only two are `enabled` in
  `ExperienceCatalogue`.
- `two_ways` requires counted drives of both `VehicleKind.car` and `.twoWheeler` — Garage kinds
  alone never unlock.
- **`two_ways` ordering (owner, 2026-11-26):** determine the completing drive by journey
  **completion** time (`endedAt`), with a stable tie-break (e.g. drive id). Do **not** order
  solely by `startedAt`.
- Enrichment / province sequence **pending or incomplete is not negative proof**.
- **`province_run` re-evaluation (owner, 2026-11-26):** pending/incomplete must remain eligible
  for a later reconcile when data becomes ready. Reconcile must **not** call the network or
  Apple lookup (`lookUp: false` only).
- Restore / import / historical backfill: ledger only; **never** unlock animation or Passport
  new-dot — including when `earned_at` falls inside the usual 24 h window (owner, 2026-11-26:
  treat restore/import/historical reconcile inserts as already seen). Live unlocks from a drive
  that just finished keep the moment.
- `BadgeLedger` must preserve milestone invariants, idempotency, and immutable unlocks.
- Offline-first; private by default; no auto-share; `province_run` is never publishable
  (place-shaped, ADR 0007).
- **No schema migration, API change, or sync-contract change** in this slice without a separate
  owner approval. Reuse `badge_unlocks` (`tier_id = earned`, threshold `1`).
- No Night / Late Night / streak / seven-part checklist UI or copy.
- **Passport art (owner, 2026-11-26):** illustrated **placeholder** is fine for core wave; not
  final artwork. Light/Dark screenshots need owner visual review before locking visuals.
- **Gate:** review Task 4 (ledger) carefully before starting Task 5 (Passport UI).

## Review Focus

- Garage has car + two-wheeler but all counted drives are cars → `two_ways` stays locked.
- Two drives finish in an order that differs from start order → `two_ways` unlocks on the
  drive that completes the pair by `endedAt` (stable id tie-break).
- Drive with incomplete `ProvincesCrossed` (GPS gap) → no unlock; later reconcile with a
  complete sequence may unlock (re-evaluation).
- Restore/import/historical reconcile → unlocks insert, `fresh == 0`, seen raised even if
  `earned_at` is within 24 h.
- `province_run` reconcile never calls Apple; pending stays eligible for later runs.
- Milestone medals and Faithful Car behaviour unchanged after experience wiring.

---

### Task 1: Spec + ADR (docs only)

**Files:**
- Create: `carodo-ios/docs/specs/achievements.md` (from handbook draft; core-wave scope called out)
- Modify: `carodo-ios/docs/decisions/0013-badges-earned-on-the-device.md` (Achievements family:
  enabled ids, ledger reuse, private, non-goals)
- Modify: `carodo-ios/docs/specs/passport.md` (Achievements strip / section: illustrated, not metals)
- Modify: `carodo-handbook/drafts/passport-achievements.md` (point at ios spec; keep Accepted)
- Modify: `carodo-handbook/drafts/README.md` (status → Accepted; core wave plan link)
- Modify: `carodo-ios/docs/specs/README.md` if it lists specs

**Interfaces:**
- Produces: written unlock rules for `two_ways` / `province_run` matching the Accepted catalogue

- [ ] **Step 1: Write `docs/specs/achievements.md`**

  Copy Accepted catalogue decisions; state V1 enable set = `{two_ways, province_run}` only;
  ship gates for the other seven; data-readiness table; privacy; non-goals.

- [ ] **Step 2: Amend ADR 0013**

  Replace “Achievements deferred” with: Achievements are a second family, illustrated one-shots,
  stored in `badge_unlocks`, evaluated by `ExperienceEngine`, enabled catalogue starts with
  `two_ways` + `province_run`; place-shaped never publishable; night/streak still forbidden.

- [ ] **Step 3: Passport spec note**

  Achievements appear as illustrated badges under / beside Milestones; no metal; new-dot /
  backfill same rules as milestones.

- [ ] **Step 4: Handbook draft + README**

  Link ios spec; README row: Accepted + core-wave plan.

- [ ] **Step 5: Commit (handbook + ios docs as separate commits per repo)**

```bash
# in carodo-ios
git add docs/specs/achievements.md docs/decisions/0013-badges-earned-on-the-device.md docs/specs/passport.md
git commit -m "$(cat <<'EOF'
docs(achievements): accept core-wave catalogue in ADR and specs

EOF
)"
# in carodo-handbook
git add drafts/passport-achievements.md drafts/README.md plans/achievements-core-wave.md
git commit -m "$(cat <<'EOF'
docs(achievements): accept catalogue; add core-wave plan

EOF
)"
```

---

### Task 2: Domain — Experience catalogue + engine (`two_ways`)

**Files:**
- Create: `carodo-ios/Carodo/Core/Domain/Passport/Experiences.swift`
- Test: `carodo-ios/CarodoTests/Core/Domain/Passport/ExperiencesTests.swift`
- Modify: `carodo-ios/Carodo/Core/Domain/Passport/Achievements.swift` only if
  `BadgeMetric` / publishability helpers need shared cases (prefer keeping experience metrics
  in `Experiences.swift`)

**Interfaces:**
- Consumes: `CountedDrive`, `Vehicle`, `BadgeUnlock`, `BadgeInstance`, `BadgeMetric` (extend or
  add experience metrics as decided in Step 3)
- Produces:
  - `ExperienceCatalogue.bundled` with `enabledIDs: Set = ["two_ways", "province_run"]`
  - `ExperienceCatalogue.twoWaysID` / `provinceRunID` constants
  - `ExperienceEngine.crossings(of:vehicles:provinceOutcomes:catalogue:nowContext) -> [BadgeUnlock]`
  - For this task, province outcomes may be empty; only `two_ways` unlocks

- [ ] **Step 1: Write failing tests for `two_ways`**

```swift
func testTwoWays_requiresCountedDrivesOfBothKinds_notGarageAlone()
func testTwoWays_unlocksOnDriveThatCompletesThePair_earnedAtThatEnd()
func testTwoWays_idempotentWhenAlreadyEarned()
func testTwoWays_ignoresPassengerOrZeroDistanceIfCountedDriveFilterExcludesThem()
```

  Assertions: garage car+bike with only car drives → no unlock; after one bike counted drive →
  one unlock `badgeID == two_ways`, `tierID == "earned"`, `threshold == 1`,
  `earnedAt == bikeDrive.endedAt`.

- [ ] **Step 2: Run tests — expect FAIL**

```bash
cd carodo-ios && xcodebuild test -project Carodo.xcodeproj -scheme Carodo \
  -destination "platform=iOS Simulator,id=$SIM_ID" \
  -only-testing:CarodoTests/ExperiencesTests -quiet
```

- [ ] **Step 3: Implement `ExperienceCatalogue` + `ExperienceEngine` for `two_ways`**

  Walk counted drives ordered by `endedAt` ascending, then drive id (stable tie-break). Resolve
  `vehicleID` → `Vehicle.kind` (archived included). Track seen kinds. When both `.car` and
  `.twoWheeler` have appeared, emit one unlock on that completing drive (`earnedAt` =
  its `endedAt`). Never emit for disabled catalogue ids.

- [ ] **Step 4: Run tests — expect PASS**

- [ ] **Step 5: Commit**

```bash
git add Carodo/Core/Domain/Passport/Experiences.swift \
  CarodoTests/Core/Domain/Passport/ExperiencesTests.swift \
  Carodo/Core/Domain/Passport/Achievements.swift  # only if metric helper changed
git commit -m "$(cat <<'EOF'
feat(achievements): add ExperienceEngine unlock for two_ways

EOF
)"
```

---

### Task 3: Domain — `province_run` evaluation

**Files:**
- Modify: `Carodo/Core/Domain/Passport/Experiences.swift`
- Modify: `CarodoTests/Core/Domain/Passport/ExperiencesTests.swift`

**Interfaces:**
- Consumes: `ProvinceBisection.Outcome` per drive id (caller supplies; engine stays pure)
- Produces: at most one `province_run` unlock from the earliest drive with
  `.resolved(let crossed)` where `crossed.isShown`

- [ ] **Step 1: Write failing tests**

```swift
func testProvinceRun_unlocksFirstCompleteCrossOfTwoProvinces()
func testProvinceRun_skipsPendingAndIncomplete_notNegative()
func testProvinceRun_skipsUnavailable()
func testProvinceRun_disabledWhenNotInEnabledCatalogue()
```

  Pending / incomplete / unavailable → no unlock from that drive; later complete drive unlocks;
  `earnedAt` = that drive’s end.

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement `province_run` branch in `ExperienceEngine.crossings`**

  Only when id is enabled. Ignore outcomes that are not `.resolved` with `isShown`.

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git commit -m "$(cat <<'EOF'
feat(achievements): evaluate province_run from ProvincesCrossed.isShown

EOF
)"
```

---

### Task 4: Ledger wiring (`BadgeLedger`)

**Files:**
- Modify: `Carodo/Core/Achievements/BadgeLedger.swift`
- Modify: `Carodo/App/DependencyContainer+*.swift` (wherever `BadgeLedger` is built) if a
  `JourneyProvinceSource` must be injected
- Test: `CarodoTests/Core/Achievements/BadgeLedgerTests.swift` (extend) or
  `ExperienceLedgerTests.swift`

**Interfaces:**
- Consumes: `ExperienceEngine.crossings`, `AchievementEngine.changes(computed:stored:)` (reuse
  insert / moveEarlier merge), `JourneyProvinceSource.provinces(forJourney:lookUp: false)`
- Produces: `BadgeLedger.reconcile` also records experience unlocks; preserves milestone
  invariants; once `province_run` already stored, **do not** walk tracks for it again; pending
  drives stay eligible on later reconciles

- [ ] **Step 1: Write failing ledger tests**

```swift
func testReconcile_insertsTwoWaysWhenKindsAppearOnDrives()
func testReconcile_provinceRun_usesLookUpFalse_andSkipsPending()
func testReconcile_provinceRun_reevaluatesPendingOnLaterReconcile()
func testReconcile_historicalOrRestore_raisesSeenEvenInsideMomentWindow()
func testReconcile_milestonesStillInsertUnchanged()
```

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Wire reconcile**

  After milestone changes: if `province_run` not yet unlocked, for counted drives ordered by
  `endedAt` then id call `provinces(forJourney:lookUp: false)` until one `.resolved` with
  `isShown` or drives exhausted (stop after first unlock candidate; leave pending for later).
  Merge experience computed unlocks through `AchievementEngine.changes(computed:stored:)`.
  For restore/import/historical experience inserts: raise `seen_threshold` so there is **no**
  moment/new-dot even when `earned_at` is within 24 h (distinguish from a live just-finished
  drive). Never loosen milestone insert/idempotency/immutability rules.

- [ ] **Step 4: Run focused BadgeLedger + Experiences tests — expect PASS**

- [ ] **Step 5: Commit**

```bash
git commit -m "$(cat <<'EOF'
feat(achievements): reconcile two_ways and province_run in BadgeLedger

EOF
)"
```

---

### Task 5: Presentation + copy (Passport)

**Files:**
- Create or modify: Passport Achievements presentation types under
  `Carodo/Features/Passport/` (e.g. `AchievementPresentation.swift`)
- Modify: `PassportView` / `PassportViewModel` / milestones strip host to show an **Achievements**
  illustrated row (earned + locked for the two enabled ids only)
- Modify: String Catalog `Resources/Localization/Passport.xcstrings` (or `Achievements.xcstrings`
  if a new table is cleaner — one table per feature)
- Test: presentation tests for names, locked vs earned, never uses `CarodoMedal`
- Modify: `docs/specs/passport.md` only if UI detail tightened during build

**Interfaces:**
- Consumes: unlocks filtered to `ExperienceCatalogue.enabledIDs`
- Produces: EN/VI titles/descriptions for `two_ways` and `province_run` via generated symbols

- [ ] **Step 1: Write failing presentation / localization tests**

  Known ids have EN+VI; unknown experience id not shown; medal type not used.

- [ ] **Step 2: Implement UI + catalog strings** (English for the screen, Vietnamese native)

  Locked → muted illustrated **placeholder** (not final art); earned → placeholder + optional
  earned day. No progress bar. Screenshots are for owner visual review, not a locked visual.

- [ ] **Step 3: `task format` / lint on touched Swift; focused UI tests PASS**

- [ ] **Step 4: Simulator evidence** (session’s own `Carodo achievements-core` sim if screenshots
  needed): Passport with both locked; after sample/journal with both kinds and a province-cross
  drive, both earned; Light + Dark — hand to owner for visual review before treating art as
  final. Delete that sim when handing over.

- [ ] **Step 5: Commit**

```bash
git commit -m "$(cat <<'EOF'
feat(passport): show Two Ways and Across the Line achievements

EOF
)"
```

---

### Task 6: Verify + handoff

**Files:** none new unless tests/docs gaps found

- [ ] **Step 1: Run**

```bash
cd carodo-ios && task format && task lint && task warnings
# then
task test
```

  Expected: lint clean; warnings zero (or named pre-existing); tests green.

- [ ] **Step 2: Confirm non-goals**

  Grep: no unlock code paths for `another_country`, `full_circle`, `first_light`, `golden_hour`,
  `first_tunnel`, weather/hill/fresh_stretch in `ExperienceCatalogue.enabledIDs` or engine
  branches.

- [ ] **Step 3: Report**

  What shipped, files, commands, device checks still required (province_run on a real
  cross-province drive; two_ways after a real bike+car journal), risks
  (`province_run` pending until boundaries/cache enough).

- [ ] **Step 4: Final commit only if Step 1 left doc/test fixes**

---

## Out of scope (explicit)

- `another_country`, enrichment achievements, Full Circle spike, First Light / Golden Hour
- Night / Late Night / streaks / PartOfDay checklist
- Publishing achievements to Feed
- Illustrated art production beyond SF Symbol / placeholder if art not ready (use design-system
  placeholder; swap art later without changing ids)
- Fresh Stretch threshold lock

## Self-review

| Spec requirement | Task |
|---|---|
| Enable only `two_ways` + `province_run` | 1–5; Task 6 grep |
| Counted drives for both vehicle kinds | 2 |
| `ProvincesCrossed.isShown`; pending ≠ negative | 3–4 |
| Ledger backfill / no mass new-dot | 4 |
| ADR + passport docs | 1, 5 |
| Offline / private / no auto-share | 1, 4, 5 (`province_run` non-publishable) |
| No full catalogue | Out of scope + Task 6 |
