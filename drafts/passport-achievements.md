# Achievements (illustrated experience badges)

Status: **Catalogue Accepted** (owner, 2026-11-26). Separate from Milestones.
**Shipped rules now live in** [`carodo-ios/docs/specs/achievements.md`](../../carodo-ios/docs/specs/achievements.md)
and the Achievements family in carodo-ios ADR 0013 (core wave Task 1); that spec wins where this
draft differs. This file stays as the Accepted catalogue and research notes.
**Core-wave implementation plan:**
[`../plans/achievements-core-wave.md`](../plans/achievements-core-wave.md) (`two_ways`,
`province_run` only). Owner notes 2026-11-26 recorded there and in the ios spec: `two_ways`
ordered by `endedAt`; `province_run` pending stays eligible and reconcile never calls Apple;
restore/import never new-dot, even inside 24 h; placeholder art.

Faithful Car cars-only UX is shipped
([`../plans/faithful-car-vehicle-detail.md`](../plans/faithful-car-vehicle-detail.md)).
Milestones catalogue: [`achievements.md`](achievements.md). Privacy: ADR 0007.

## Purpose

Recognise meaningful **experiences** already lived in the journal as **illustrated Carodo
badges**. Offline-first, private by default, never auto-shared. Not cumulative Milestones, not
Personal Records, not a game that rewards speed, night driving, streaks or driving more often.

## Three pillars

| Pillar | Nature | Form |
|---|---|---|
| **Milestones** | Cumulative ladders | `CarodoMedal`, six metals (ADR 0013) |
| **Achievements** | Lived experiences | Illustrated badges; **not** the six metals. Mostly **one-shot**; tiered I/II/III only after a metric is proven |
| **Personal Records** | Current best / latest (may move) | Editorial + `RecordMark` |

## Form rules

- Illustrated badges (Copper / Ivory / Charcoal). Never milestone metals.
- V1 prefers **one-shot**. Tiered I/II/III only where verified (Full Circle candidate later).
- No points, XP, levels, chore progress bars, streak flames, or “collect all seven parts of day”.

## Non-goals / anti-goals

- Speed; Night / Late Night achievements; streaks; drive-count targets; Long Hauler; leaderboards.
- Checklist of all seven `PartOfDay` values.
- Overlap with Road Miles / Faithful Car / Provinces or Personal Records.
- Auto-share / Feed publish in v1.
- Multi-loop hunting for Full Circle.

## Data readiness

| State | Meaning | Engine |
|---|---|---|
| **unknown / pending** | Enrichment not finished, failed, gap, or insufficient coverage | **Do not unlock**; pending is **not** negative proof |
| **ready** | Inputs sufficient at current rules | May evaluate |
| **negative proof** | Ready and condition false | No unlock; no retry unless rules_version bumps |

Restore / import / historical backfill: write the ledger only; **no** unlock animation and **no**
bulk new-dots (same 24 h moment window as milestones: older unlocks are inked as already seen).

## Catalogue V1 — nine stable ids

Ship gates: **core** · **enrichment** · **research**. Keep all nine ids forever; enable by gate.

### Owner decisions (2026-11-26)

1. **First enable (core wave):** `two_ways` and `province_run` only. `another_country` stays a
   **core candidate** but is **not** enabled until country sequence + backfill are proven safe
   (no false unlock from GPS gap or import).
2. **`two_ways`:** requires **counted drives** with both a car and a two-wheeler — not merely
   two vehicle kinds in the Garage.
3. **First Light / Golden Hour:** allowed in a **later wave** after ADR + safety review; **not**
   in V1 enable set. `first_light` may use `early_morning`. `golden_hour` must **not** equal all
   of `evening` 17–21 — needs real sun data or renamed/copy that matches the window. No Night /
   Late Night, streaks, or seven-part checklist.
4. **Full Circle:** research gate; **mandatory spike on real journeys** before any unlock.
   Grid `retraceShare` is only a heuristic — also study length-weighted overlap, order, and
   travel direction for loop vs out-and-back. Ambiguous band → no unlock. I/II/III and 30/80/150
   km remain **deferred, not locked**.

### Enabled now (core wave)

| Id | Name (EN / VI) | Shape | Unlock | Reliability |
|---|---|---|---|---|
| `two_ways` | Two Ways to Drive / Hai cách lái | one-shot | First moment the journal has ≥ 1 counted drive whose vehicle is `kind == car` **and** ≥ 1 counted drive whose vehicle is `kind == two_wheeler` (from each drive’s `vehicle_id` → garage kind, archived included). Garage inventory alone never unlocks. `earned_at` = end of the drive that first completed the pair | Always evaluable from trips + vehicles once both kinds appear on counted drives |
| `province_run` | Across the Line / Qua ranh giới | one-shot | First counted drive with `ProvincesCrossed.isShown` (complete sequence, ≥ 2 distinct provinces). Incomplete / gap → **pending** for that drive (not negative). Not the lifetime Provinces milestone. `earned_at` = that drive’s end | Offline boundaries; needs a resolvable display route; pending until sequence is complete |

### Core candidate (not enabled)

| Id | Name | Hold until |
|---|---|---|
| `another_country` | Another Country / Đất nước khác | Country sequence and backfill verified: no unlock across GPS gaps; import/restore does not invent a “first other country” from incomplete geometry |

### Enrichment (not in core wave)

| Id | Notes |
|---|---|
| `first_tunnel` | `road_match` ready + tunnel passage |
| `hill_country` | `ElevationTerrain.significant`; unavailable = pending |
| `through_the_rain` / `white_roads` | weather ready; pending ≠ dry |
| `fresh_stretch` | `NewRoads.shown` and ≥ **2 km** experimental — validate on real journals before locking |

### Research (not enabled)

| Id | Notes |
|---|---|
| `full_circle` | Spike on real journeys first; refine beyond grid retraceShare (length-weighted overlap, order, direction); ambiguous → no unlock; tiers deferred |
| `first_light` | Later wave; `early_morning` OK after ADR/safety |
| `golden_hour` | Later wave; not whole `evening` 17–21 without sun data or honest rename/copy |

### Rejected

Night Owl, Late Night achievements, Early Bird grind, Journal Keeper, Road Warrior, Long Hauler,
speed badges, streak flames, seven-part checklist, multi-lap farming.

## Full Circle research notes (accepted direction)

- End ≈ start alone is insufficient (out-and-back).
- Spike must use real journeys before any unlock path ships.
- Study: cell retraceShare **and** length-weighted corridor overlap, visit order, and direction
  (outbound vs return) to separate loops from out-and-backs.
- Ambiguous → no unlock.
- I/II/III and 30/80/150 km: deferred hypotheses only.

## Privacy

Offline-first; private by default; no auto-share. Country/province-shaped achievements never
Feed when publishing exists later.

## Next

1. Execute [`../plans/achievements-core-wave.md`](../plans/achievements-core-wave.md) only
   (`two_ways`, `province_run`).
2. Do not enable enrichment/research ids in that slice.
3. Later waves: enrichment, then light/sun and Full Circle after their gates.
