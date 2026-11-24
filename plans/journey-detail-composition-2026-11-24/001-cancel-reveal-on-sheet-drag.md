# Plan 001: Cancel Journey Reveal when sheet drag starts

> **Executor instructions**: Follow step by step. Run every verification. On STOP conditions, stop and report. Update `plans/README.md` status when done (unless a reviewer maintains the index).
>
> **Drift check (run first)**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/Views/Detail/JourneyStorySheet.swift Carodo/Features/Journeys/Views/Detail/JourneyDetailView.swift Carodo/Features/Journeys/ViewModels/JourneyPresentation.swift CarodoTests/Features/Journeys/JourneyPresentationTests.swift docs/specs/journey-detail.md`
> If in-scope files drifted, re-read live code before proceeding; mismatch of "Current state" excerpts → STOP.

## Status

- **Priority**: P1
- **Effort**: S
- **Risk**: LOW
- **Depends on**: none
- **Category**: bug
- **Planned at**: commit `6c297b8`, 2026-11-24
- **Completed**: implemented in working tree (sheet `onDragBegan` → `flow.cancelReveal`)

## Why this matters

Spec (`docs/specs/journey-detail.md` Journey Reveal): dragging the sheet stops the reveal at once. Today `cancelReveal` / `sheetMoved` run only on finger-up (`onSettle`). During a first-visit drag the Copper line keeps animating under the moving sheet.

## Current state

- `JourneyStorySheet.swift` — `drag.onChanged` only sets `dragTranslation` (~114–116); `onEnded` calls `onSettle`.
- `JourneyDetailView.swift` — `settleSheet` → `flow.sheetMoved` (~822–823); pan/zoom already calls `flow.cancelReveal()` (~518).
- `JourneyRevealFlow.cancelReveal()` (~149–152) sets `run = nil` without changing presentation (correct for drag-start).
- Spec quote: "Dragging the sheet, panning or zooming the map… stops the reveal at once".
- Exemplar tests: `CarodoTests/Features/Journeys/JourneyPresentationTests.swift` (`testMovingTheMapOrLeavingStopsTheRevealWithoutMarkingItSeen`).

## Commands you will need

| Purpose | Command | Expected on success |
|---------|---------|---------------------|
| Format | `xcrun swift-format format -i -p <touched.swift>` | rewritten files |
| Lint | `xcrun swift-format lint --strict -p <touched.swift>` | exit 0 |
| Tests | `task test -- -only-testing:CarodoTests/JourneyPresentationTests` | 0 failures (or full `task test` if filter ignored) |

## Scope

**In scope**:
- `Carodo/Features/Journeys/Views/Detail/JourneyStorySheet.swift`
- `Carodo/Features/Journeys/Views/Detail/JourneyDetailView.swift`
- `CarodoTests/Features/Journeys/JourneyPresentationTests.swift` (only if a pure-flow assertion is added; optional)
- `docs/specs/journey-detail.md` — only if wording must clarify "on drag start" (prefer leave if already clear)

**Out of scope**:
- Drag isolation / map `updateUIView` (plan 006)
- Timeline points (plan 002)
- ViewModel load races (003–005)

## Git workflow

- Stage only in-scope paths (`git add <path>…`). Never `git add -A`.
- Commit message style: `fix(journeys): stop the reveal when the sheet drag starts`
- Do NOT push unless asked.

## Steps

### Step 1: Add `onDragBegan` to the sheet

Add `var onDragBegan: () -> Void = {}` on `JourneyStorySheet`. In `drag.onChanged`, when `dragTranslation == nil` (first tick of this gesture), call `onDragBegan()` then set `dragTranslation`. In `pullDown.onChanged`, when `pullStartedAtTop == nil` and about to set it from `isAtTop == true`, also call `onDragBegan()` (pull-down is a sheet move).

**Verify**: file compiles in isolation mentally; `onDragBegan` referenced from both gestures.

### Step 2: Wire from `JourneyDetailView`

Pass `onDragBegan: { flow.cancelReveal() }` into `JourneyStorySheet` next to `onSettle`.

**Verify**: `rg -n "onDragBegan" Carodo/Features/Journeys/Views/Detail/` shows sheet + call site.

### Step 3: Test / format

Add nothing if `cancelReveal` already covered; optional comment in existing drag test that settle path remains for presentation. Format + lint touched Swift. Run JourneyPresentationTests.

**Verify**: lint exit 0; tests 0 failures.

## Test plan

- Existing `testMovingTheMapOrLeavingStopsTheRevealWithoutMarkingItSeen` and `testDraggingTheSheetStopsTheReveal…` already lock flow semantics.
- Device/sim: first visit reveal, drag sheet mid-reveal → line completes instantly / whole route; sheet does not auto-rise after.

## Done criteria

- [ ] First `onChanged` of sheet drag calls `cancelReveal` (via `onDragBegan`)
- [ ] `sheetMoved` still runs on settle (presentation updates)
- [ ] `swift-format lint --strict` on touched files exits 0
- [ ] JourneyPresentationTests pass
- [ ] Only in-scope files in the commit
- [ ] README status → DONE

## STOP conditions

- Spec no longer says drag stops reveal.
- `JourneyRevealFlow` API changed so cancel also changes presentation unexpectedly.
- Fix seems to require editing `JourneyMapCoordinator` (that is 006).

## Maintenance notes

- Reviewers: ensure `onDragBegan` fires once per gesture (not every tick writing useless equal state is OK if idempotent; prefer once).
- Deferred: map update traffic while dragging (006).
