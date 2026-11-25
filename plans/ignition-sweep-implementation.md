# Ignition Sweep Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After an in-app Manual Start, the first open of Live expanded within ~10 s (while not under way) plays a one-shot Copper arc 0→100→0 on `SpeedDial` (~1 s, always `–`), then returns to quiet/live; no tracking or App Intent changes.

**Architecture:** Pure presentation rules (`IgnitionSweep` + in-memory token on `AppState`) decide mint/consume. `DriveFlow` mints only on successful `.manual` start. `RecordingExpandedPanel` consumes on present and drives a temporary fill override into `SpeedDial`. Session/recorder/GPS stay untouched.

**Tech Stack:** SwiftUI, Swift 6, XCTest, existing `SpeedDial` / `DriveFlow` / `AppState` / `DriveStart`.

**Spec:** `carodo-handbook/plans/ignition-sweep-design.md` (approved 2026-11-25); ships behaviour into `carodo-ios/docs/specs/drive-recording.md`.

## Global Constraints

- Presentation only: never delay or alter GPS, tracking, `speedMps`, journey phase, or App Intent / deep-link contracts.
- Mint allow-list today: `DriveStart.manual` only; never `.auto`, `.connected`, `.shortcut`, `.imported`, recovery/restore.
- Freshness: `10` seconds from token `startedAt`; one consume; memory only.
- No auto-expand; compact keeps spokes-only start.
- During sweep: full dial size, Copper fill from override, centre `–`, no peak, no needle/glow/flash.
- Under way (`phase.showsClock`) or Reduce Motion → no play / early abort to real speed.
- UI taste: leave **uncommitted** until the owner accepts the on-screen effect (carodo-ios AGENTS.md Git); do not push.
- Format touched Swift with `task format` / lint before handoff; stage only this work’s paths.

## Review Focus

- Expand at 9.9 s vs 10.1 s after Manual Start (play vs skip).
- Manual Start → wait until under way → then expand (no sweep; real speed).
- Mid-sweep departure (`showsClock` becomes true) aborts to live speed, not a stuck `–`.
- Undo / finish while token still fresh clears it so a later drive cannot inherit it.
- `.shortcut` / `.connected` / `.auto` attempted start never mints even if expanded opens immediately.

---

## File structure

| File | Responsibility |
|---|---|
| Create `Carodo/DesignSystem/Components/IgnitionSweep.swift` | Pure token + mint/consume + fill mapping (`nonisolated`) |
| Create `CarodoTests/DesignSystem/IgnitionSweepTests.swift` | Threshold and allow-list tests |
| Modify `Carodo/App/AppState.swift` | Optional in-memory `ignitionSweepToken` |
| Modify `Carodo/App/DriveFlow.swift` | Mint on manual attempted start; clear on idle/end paths that already reset UI |
| Modify `CarodoTests/App/DriveFlowTests.swift` | Mint / no-mint integration |
| Modify `Carodo/DesignSystem/Components/SpeedDial.swift` | Optional `ignitionFill` presentation override |
| Modify `Carodo/Features/Drive/Views/RecordingExpandedPanel.swift` | Consume on present; run/abort sweep |
| Modify `docs/specs/drive-recording.md` | Document Ignition Sweep next to expanded dial / Start spokes |

---

### Task 1: Pure IgnitionSweep rules

**Files:**
- Create: `Carodo/DesignSystem/Components/IgnitionSweep.swift`
- Test: `CarodoTests/DesignSystem/IgnitionSweepTests.swift`

**Interfaces:**
- Consumes: `DriveStart` (`Carodo/Core/Domain/Journey/Journey.swift`)
- Produces:
  - `nonisolated struct IgnitionSweepToken: Equatable, Sendable { let startedAt: Date }`
  - `nonisolated enum IgnitionSweep` with:
    - `static let freshness: TimeInterval = 10`
    - `static func shouldMint(trigger: DriveStart) -> Bool` → `true` only for `.manual`
    - `static func consume(token: inout IgnitionSweepToken?, now: Date, isUnderWay: Bool, reduceMotion: Bool) -> Bool` → `true` to play; always clears `token` when it was non-`nil`
- [ ] **Step 1: Write failing tests** in `IgnitionSweepTests.swift`

```swift
func testShouldMintOnlyManual()
// .manual true; .auto .shortcut .connected .imported false

func testConsumePlaysInsideFreshnessWhenQuiet()
// token now-1s, underWay false, reduceMotion false → true, token nil

func testConsumeSkipsWhenStale()
// startedAt now-10.1, … → false, token nil

func testConsumeSkipsAtExactlyStaleBoundary()
// age == freshness → false (treat freshness as max age exclusive: play only if now - startedAt < freshness)

func testConsumeSkipsWhenUnderWayOrReduceMotion()
// each alone → false, token cleared

func testConsumeNilTokenDoesNotPlay()
// token nil → false

func testFillOutAndBack()
// fill(0)==0, fill(0.5)==1, fill(1)==0; clamp progress outside 0...1
```

- [ ] **Step 2: Run tests — expect FAIL** (types missing)

Run: `task test -- -only-testing:CarodoTests/IgnitionSweepTests`  
(or the repo’s equivalent `xcodebuild test … -only-testing:CarodoTests/IgnitionSweepTests`)

- [ ] **Step 3: Implement `IgnitionSweep` + `IgnitionSweepToken`** in `IgnitionSweep.swift` to match the interfaces and tests (no SwiftUI).

- [ ] **Step 4: Run tests — expect PASS**

- [ ] **Step 5: Checkpoint** — do not commit yet (UI work continues).

---

### Task 2: Mint and clear the token from DriveFlow

**Files:**
- Modify: `Carodo/App/AppState.swift` (add `var ignitionSweepToken: IgnitionSweepToken? = nil` — not persisted; never touch UserDefaults)
- Modify: `Carodo/App/DriveFlow.swift` (`start(…)` and end/idle cleanup)
- Test: `CarodoTests/App/DriveFlowTests.swift`

**Interfaces:**
- Consumes: `IgnitionSweep.shouldMint(trigger:)`, `IgnitionSweepToken(startedAt:)`
- Produces: `AppState.ignitionSweepToken` set/cleared by `DriveFlow`

- [ ] **Step 1: Write failing tests**

```swift
func testManualAttemptedStartMintsIgnitionToken()
// after successful manual start (session active / outcome .attempted as today’s tests do): token non-nil

func testNonManualStartDoesNotMintIgnitionToken()
// start with .auto / .shortcut / .connected (however DriveFlowTests already starts sessions): token stays nil

func testFinishOrUndoClearsIgnitionToken()
// mint, then the same path that returns session to idle / handles discard: token nil
```

Use the existing sample `DependencyContainer` + `DriveFlow` helpers; inject `now` only if the flow already takes a clock — otherwise set `startedAt` via reading `appState.ignitionSweepToken?.startedAt` after mint (freshness tested in Task 1).

- [ ] **Step 2: Run — expect FAIL** (property missing / no mint)

- [ ] **Step 3: Implement**
  - On `start(…)` when `outcome == .attempted` and `IgnitionSweep.shouldMint(trigger)` and `session.isActive`: set `appState.ignitionSweepToken = IgnitionSweepToken(startedAt: .now)` (or the flow’s clock if one exists).
  - Do **not** set `isRecordingExpanded`.
  - Clear `ignitionSweepToken` wherever this flow already clears start UI on idle / short-drive discard / finished (same places that reset recording chrome — audit `handle` / undo; clear explicitly so a leftover token cannot outlive the session).

- [ ] **Step 4: Run DriveFlowTests + IgnitionSweepTests — expect PASS**

- [ ] **Step 5: Checkpoint** — do not commit yet.

---

### Task 3: SpeedDial ignition presentation override

**Files:**
- Modify: `Carodo/DesignSystem/Components/SpeedDial.swift`
- Test: extend `IgnitionSweepTests` **or** add a small pure helper test if fill already covers mapping; View-level: prefer keeping dial logic branch thin and covered by fill + a focused comment. If the project already has View inspection tests for dials, mirror them; otherwise rely on Task 1 fill + Task 4 behaviour description in the spec.

**Interfaces:**
- Consumes: `ignitionFill: Double? = nil` on `SpeedDial`
- Produces: when `ignitionFill != nil`: diameter as full (ignore quiet shrink); Copper stroke uses `ignitionFill` (clamped 0...1); centre value forced `–` (no unit); no peak mark; skip normal `arcAnimation` driven by `speedMps` for that stroke (panel owns the ignition animation)

- [ ] **Step 1: Add `var ignitionFill: Double? = nil` and branch presentation as above** (keep `isQuiet` / live behaviour when `ignitionFill == nil`).

- [ ] **Step 2: Build** `task build` — expect success.

- [ ] **Step 3: Checkpoint** — do not commit yet.

---

### Task 4: RecordingExpandedPanel consume + sweep + early abort

**Files:**
- Modify: `Carodo/Features/Drive/Views/RecordingExpandedPanel.swift`
- Modify: `docs/specs/drive-recording.md` (Ignition Sweep paragraph under Start Drive spokes + expanded dial)

**Interfaces:**
- Consumes: `AppState.ignitionSweepToken`, `IgnitionSweep.consume`, `IgnitionSweep.fill(progress:)`, `SpeedDial.ignitionFill`, `isUnderWay` / `session.phase.showsClock`, `accessibilityReduceMotion`
- Produces: one-shot sweep ~1.0 s total; abort when `isUnderWay` becomes true

- [ ] **Step 1: On expanded content appear** (sheet body), call `IgnitionSweep.consume(token: &appState.ignitionSweepToken, now: .now, isUnderWay: isUnderWay, reduceMotion: reduceMotion)`. If `true`, start local `@State` ignition progress 0→1 with a ~1 s animation (e.g. two 0.5 s phases or one progress the `fill` mapper understands); bind `SpeedDial(..., isQuiet: ignitionFill == nil ? !isUnderWay : false, ignitionFill: ignitionFill.map(IgnitionSweep.fill))` — exact binding shape is the implementer’s choice so long as fill is 0→1→0 and size is full during play.

- [ ] **Step 2: Early abort** — `onChange(of: isUnderWay)` (or equivalent): if under way while igniting, nil out `ignitionFill` / cancel the animation task immediately so real `speedMps` shows.

- [ ] **Step 3: After completion** without abort, clear override; dial follows existing quiet/live (`isQuiet: !isUnderWay`).

- [ ] **Step 4: Spec — in `drive-recording.md`, after the spokes sentence (~line 17) and in the expanded dial bullets (~231–242), add: Manual Start mints a one-shot in-memory ignition token; first expand within 10 s while not under way sweeps Copper 0→100→0 (~1 s) with `–`; Reduce Motion / under way / other triggers skip; mid-sweep departure shows real speed; no auto-expand; no persist/replay. Align quiet-dial copy with code if needed (`–` when no speed; ignition always `–`).

- [ ] **Step 5: `task format` on touched Swift; `task lint`; run `IgnitionSweepTests` + `DriveFlowTests`; `task build`.

- [ ] **Step 6: Manual check on simulator** (shared `SIM_ID` via `task device`/`task` shortcuts as usual — do not create an extra simulator): Manual Start → open expanded within 10 s while Ready → see sweep once; reopen → no sweep; Reduce Motion → no sweep; wait >10 s → no sweep. Screenshots Light/Dark if handing off for owner review.

- [ ] **Step 7: Handoff** — report paths and commands; **wait for owner acceptance** before committing (UI effect). When accepted, one commit, e.g. `feat(drive): ignition sweep on manual start expand`, staging only this work’s paths.

---

## Self-review (plan vs design)

| Design requirement | Task |
|---|---|
| Manual mint only; no auto/connected/shortcut/recovery | 1 + 2 |
| Freshness ~10 s; first expand; not under way | 1 + 4 |
| Compact no auto-expand; spokes unchanged | 2 (no expand) + existing button |
| Sweep 0→100→0 ~1 s; always `–`; full size; no needle/glow | 3 + 4 |
| Reduce Motion / expired / under way skip | 1 + 4 |
| Mid-sweep prefer real speed | 4 |
| Memory only; no replay | 2 + 4 consume |
| No tracking / App Intent changes | Global + File structure |

Review Focus rows are pinned in Task 1 (freshness/under way/Reduce Motion) and Task 2 (mint allow-list + clear on end).
