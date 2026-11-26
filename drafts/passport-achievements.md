# Achievements (one-shot badges)

Status: **Proposal** (2026-11-26). Separate feature from Milestones. **No code** until this
draft is Accepted and an implementation plan exists.

**Blocked on:** owner approval of this Achievements spec (Faithful Car cars-only UX is
already shipped — [`../plans/faithful-car-vehicle-detail.md`](../plans/faithful-car-vehicle-detail.md)).
Milestones catalogue: [`achievements.md`](achievements.md). Rules: carodo-ios ADR 0013
(Milestones vs Achievements), ADR 0007.

## Purpose

Recognise meaningful **experiences** already lived in the journal — exploration, terrain,
weather, garage diversity — as one-shot illustrated Carodo badges. Not cumulative ladders, not
personal records, not a game. Offline-first, private by default, no reward for speed, night
driving, streaks or driving more often.

## Three pillars (Passport)

| Pillar | Nature | Form |
|---|---|---|
| **Milestones** | Cumulative ladders | `CarodoMedal`, metal tiers (ADR 0013) |
| **Achievements** | One-shot experiences | Illustrated badge, single face, **no** six metals |
| **Personal Records** | Current best / latest (may move) | Editorial card + `RecordMark` |

No double meaning: the same product moment is not both a Record and an Achievement. A drive may
still cross a Milestone tier and unlock an Achievement (different stories).

## Non-goals / anti-goals

- Metal tiers, progress rings toward a grind, points, XP, levels.
- Speed, time of day (Night Owl / Early Bird), streak or drive-count targets, long-drive goals
  (*Long Hauler*), leaderboards.
- Overlap with Road Miles / Faithful Car / Provinces or with Personal Records.
- Feed publish in v1 (place-shaped forever non-publishable).
- Shipping before Faithful Car Vehicle Detail UX.

## Catalogue V1 (proposed)

Stable ids. Thresholds are hypotheses to tune with device drives. English / Vietnamese copy lands
in String Catalogs when built.

| Id | Name (EN) | Name (VI) | Unlock when | Data source | Backfill note |
|---|---|---|---|---|---|
| `first_tunnel` | Under the Mountain | Qua hầm | First tunnel passage on a counted drive | `trip_passages` (`kind = tunnel`) | Evaluate when `road_match` is `done`; `earned_at` = passage `at` |
| `hill_country` | Into the Hills | Lên đồi | First drive with `ElevationTerrain.significant` | Elevation summary (same thresholds as Journey Detail) | Skip drives that cannot classify |
| `province_run` | Across the Line | Qua ranh giới | First drive with `ProvincesCrossed.isShown` (≥ 2 provinces, complete) | Route + bundled boundaries | Not the lifetime Provinces **milestone** |
| `another_country` | Another Country | Đất nước khác | First other country in the journal’s country sequence, or ≥ 2 countries on one drive | `ProvincesCrossed.countries` | Private; rare early |
| `through_the_rain` | Through the Rain | Trong mưa | First drive with `trip_weather.rain != none` | `trip_weather` | Wait until weather enrichment `done`; copy = memory, not a challenge |
| `white_roads` | White Roads | Đường trắng | First drive with `snow == true` | `trip_weather` | Sparse; fine as rare |
| `two_ways` | Two Ways to Drive | Hai cách lái | ≥ 1 counted drive in a **car** and ≥ 1 in a **two-wheeler** | `trips` → `vehicles.kind` | Diversity, not distance |
| `fresh_stretch` | Fresh Stretch | Cung đường mới | First drive with shown new road ≥ **2 km** | `trip_new_roads` (`NewRoads.shown`) | Soft bar; not a hunt for cells |
| `full_circle` | Full Circle | Vòng tròn | Distance ≥ 30 km and end within 500 m of start | Display-route ends + `distance_m` | Does not name Home; revisit if chore-like |

**Deferred:** toll-only; explored-area / lifetime-new-road **ladders** (would be milestones if
ever); landmark POI visits.

**Rejected:** Night Owl, Early Bird, Journal Keeper, Road Warrior, Long Hauler, any speed badge,
streak flames.

### Owner cut (open)

Ship all nine, or drop `white_roads` / `full_circle` / `another_country` for a smaller v1?
Fresh Stretch at 2 km vs 5 km vs any shown (≥ 100 m)? Recommendation: nine @ 2 km.

## Unlock rules

- Counted drives only (completed, not Recently Deleted, person drove) — same as milestones.
- **One-shot:** locked → earned; no metal ladder; no progress bar on the Passport strip (All page
  may show a plain condition sentence when locked).
- Immutable unlock row (ledger family `achievement` or dedicated table — chosen at
  implementation with P6 if schema changes): snapshot, `trip_id`, `earned_at` = drive end or
  passage time.
- Never removed when drives are deleted; Journey Detail mark goes with the trip.

## Data already available

| Need | Where | Sync / backup |
|---|---|---|
| Drives, distance, vehicle | `trips` / passport facts | iCloud trip sync; `.carodo` |
| Vehicle kind | `vehicles.kind` | synced |
| Multi-province / country on a drive | `ProvincesCrossed` from route + boundaries | recomputed; offline |
| New road metres | `trip_new_roads` | **local derived** — not in backup/sync |
| Tunnels | `trip_passages` | **local derived** |
| Weather | `trip_weather` | **local derived** |
| Elevation class | track → `ElevationTerrain` | recomputed from track |

Local-only enrichment: a drive cannot prove tunnel / rain / fresh stretch until the row exists;
when it appears later, insert unlock with the **drive’s** moment. Multi-device: once the unlock
is in the ledger and sync carries badge rows, other devices show it without re-matching.

## Backfill

Same window as milestones (`AchievementEngine.momentWindow` = 24 h):

1. First engine run over an existing journal, restore, or import: insert missing unlocks;
   `earned_at` = real crossing moment; **no** moment animation / new-dot if older than 24 h.
2. Enrichment completing days later: same — treat as backfill if `now - earned_at > 24 h`.
3. Earlier crossing proved later (import): move `earned_at` earlier only, never later; never
   delete.

## Presentation (when built)

- Passport section under Milestones: earned strip + optional ≤ 3 locked silhouettes; “N of 9
  experiences”; See All → Achievements page + sheet.
- Not `CarodoMedal`; distinct illustrated art (Copper / Ivory / Charcoal).
- Personal Records stay editorial cards.

## Acceptance (future build)

- Unlocks exactly once at condition; unit tests both sides of each threshold.
- No Achievement for speed, night/early, streak, drive count, or long-drive goals.
- Backfill > 24 h has no new-dot.
- Offline, private; Works with no account.
- Does not ship in the same change as Faithful Car Vehicle Detail unless the owner explicitly
  combines them.

## Next after approval

Implementation plan + ADR 0013 amendment listing the achievement metric whitelist (or a short
companion ADR). First code moves accepted text into `carodo-ios/docs/specs/`.
