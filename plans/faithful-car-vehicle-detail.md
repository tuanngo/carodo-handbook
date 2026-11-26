# Plan: Faithful Car on Vehicle Detail (cars only)

Status: **Accepted** (owner, 2026-11-26) — eligibility **B**: `VehicleKind.car` only in
engine and UI. **Implemented** in carodo-ios (same day): engine `carIDs`, Vehicle Detail
section, Passport / Journey Detail filters, ledger seen for hidden two-wheeler unlocks.
Specs: ADR 0013, `docs/specs/passport.md`, `garage.md`, `docs/sync.md`.

Does **not** include one-shot Achievements
([`../drafts/passport-achievements.md`](../drafts/passport-achievements.md)).

## Decision (locked)

- **Faithful Car** is only for `VehicleKind.car` (UI **and** engine).
- **Stop** creating new Faithful Car unlocks and progress for two-wheelers.
- **Keep** every existing unlock (motorbike, archived car) in the ledger, `.carodo` backup and
  iCloud badge records — no delete, no migrate, no rewrite of history.
- **Hide** Faithful Car for two-wheelers on **all** UI, including Journey Detail and journal lines.
- **Hidden unlocks must not leave a Passport new-dot** (`seen_threshold` raised to cover them on
  reconcile / Passport read; `hasUnseen` ignores non-car Faithful Car).
- **Cars:** collection on **Vehicle Detail** (archived cars included). Passport may show **earned**
  car medals only — no per-car progress / next on Milestones All or the strip’s next row.
- Same `carIDs` set on every device for `crossings` / `progress` / reconcile so restore and a
  second iPhone do not keep inserting motorbike unlocks.

## Surfaces

| Surface | Behaviour |
|---|---|
| Engine `crossings` | Vehicle-scoped badges only for ids in `carIDs` |
| Engine `progress` | Faithful Car instances only for `kind == car` (archived cars kept) |
| Passport strip | Lifetime next + **earned** Faithful Car (cars); no per-car next |
| Milestones All | Road Miles + Provinces sections only; optional earned-cars summary |
| Vehicle Detail (car) | Faithful Car section (earned / next / locked) |
| Vehicle Detail (two-wheeler) | No Faithful Car |
| Journey Detail / journal lines | No Faithful Car medal or line when the vehicle is not a car |

## Acceptance

- Bike with ≥ 1,000 km GPS does not insert a new `faithful_car` unlock; an existing bike unlock
  remains in SQLite and is never shown.
- Car Vehicle Detail shows that car’s ladder; Passport All has no per-car section.
- Passport tab dot does not stick for hidden bike unlocks.
- Unit tests: crossings/progress both sides of car vs bike; presentation filters; archived car.

## Files

- `Achievements.swift`, `BadgeLedger.swift`, `JournalUpkeep.swift`
- `MilestonePresentation.swift`, `PassportStampsView`, `PassportMilestones`, `PassportViewModel`
- `JournalMilestones`, Journey Detail milestones filter
- `VehicleDetailView` / ViewModel + `AppDestination` wiring
- `docs/specs/passport.md`, `garage.md`, ADR 0013, this plan
- Tests: `AchievementsTests`, Passport / Garage as needed
