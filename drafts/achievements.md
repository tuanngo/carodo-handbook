# Milestones (catalogue)

Status: Ready (decisions 2026-11-03 … 2026-11-23; revised 2026-11-26 for shipped
`CarodoMedal` visuals and catalogue). Phase: Passport Milestones (built); Faithful Car
placement UX: [`../plans/faithful-car-vehicle-detail.md`](../plans/faithful-car-vehicle-detail.md)
(proposal). One-shot **Achievements** (separate feature):
[`passport-achievements.md`](passport-achievements.md) (Catalogue Accepted) — core wave
[`../plans/achievements-core-wave.md`](../plans/achievements-core-wave.md) (`two_ways`,
`province_run` only).

Decisions: carodo-ios ADR 0013, ADR 0014, ADR 0007. Storage / sync / publishing:
[`badge-ledger.md`](badge-ledger.md). Passport: `carodo-ios/docs/specs/passport.md`.

> **Name.** The app and specs say **Milestones**. This file kept the older “Achievements”
> filename; it documents the **cumulative medal** catalogue only.

Cumulative distance and province-count badges, earned from the person’s own history on the
device. No points, no levels, no score. A milestone stays private unless the person shares it
(Feed V1: not published).

## Purpose

Mark round-number moments of a driving life (the first 1,000 km, a car’s 10,000th kilometre,
provinces reached) as **medals** in the Driving Passport, without rewarding driving more often,
longer, later or faster.

## Today (shipped)

- Pure `AchievementEngine` + bundled `BadgeCatalogue` in
  `Carodo/Core/Domain/Passport/Achievements.swift`.
- Ledger: `badge_unlocks` (immutable), `badge_states` (seen / publication); `.carodo` backup
  carries both; iCloud record types marked, sync engine not carrying them yet.
- Passport: Milestones strip + All page (`PassportStampsView`); Personal Records are **not**
  milestones (`PassportRecordsView`, editorial + `RecordMark`).
- Visual: `CarodoMedal` (`design-system.md#milestone-medals`) — metal ring, painted scene, ivory
  label; SwiftUI tilt / shine once; Reduce Motion rests. **Not** passport rubber stamps; **not**
  SceneKit (SceneKit only if SwiftUI later proves short).
- Journey Detail: small medals for tiers that drive crossed.
- Moment after the drive: not built yet (new-dot on Passport today).

## Decided

- **Evaluated on the device,** always. One pure engine; Passport / Journey Detail / Feed only
  present results.
- **Records are not milestones.** First drive, longest drive, longest streak, most-driven car,
  newest province: recomputed highlights, no tier, never published as a badge.
- **What may be a milestone:** cumulative GPS distance and provinces driven to (below). Never
  speed, time of day, frequency, streaks or rankings. Night drives, driving days and streaks are
  neutral statistics only.
- **No points, no levels.**
- **Stable ids;** tier thresholds never change under an id; unlocks are immutable facts;
  publication is separate state (`badge-ledger.md`).
- **Medals (`CarodoMedal`).** The tier is the metal (Bronze · Copper · Pewter · Graphite · Brass
  · Pearl — never gold/silver). The badge is the picture: Road Miles a road (Earth at the last
  tier), Faithful Car the vehicle in its paint, Provinces mountains. Earned / next (ring
  progress) / locked.
- **Faithful Car: cars only** (owner, 2026-11-26; shipped): engine and UI for `VehicleKind.car`
  only; collection on **Vehicle Detail**; Passport shows earned car medals only (no per-car
  progress); two-wheeler unlocks kept in the ledger but hidden everywhere —
  [`../plans/faithful-car-vehicle-detail.md`](../plans/faithful-car-vehicle-detail.md).
- **One-shot Achievements** (illustrated, no metal tiers) are a **different feature**, not rows
  in this catalogue. Catalogue Accepted: [`passport-achievements.md`](passport-achievements.md);
  core wave: [`../plans/achievements-core-wave.md`](../plans/achievements-core-wave.md).

## Metrics the app accepts

| Metric | Measures | Scope | Visibility |
|---|---|---|---|
| `total_distance_m` | GPS distance of every counted drive | lifetime | Feed later, by choice |
| `vehicle_distance_m` | GPS distance with one vehicle (archived included) | vehicle | Feed later, by choice |
| `provinces_count` | Distinct first-level regions where a drive ended (bundled boundaries) | lifetime | **Never** (places) |

A counted drive is completed, not in Recently Deleted, and driven by the person. GPS ≠ odometer
(P2).

## The catalogue (bundled)

| Milestone | Id | Metric | Tiers (tier id · threshold) |
|---|---|---|---|
| Road Miles / Quãng đường | `road_miles` | `total_distance_m` | `km_100` 100 · `km_500` 500 · `km_1000` 1,000 · `km_5000` 5,000 · `km_10000` 10,000 · `km_40075` 40,075 km (once around the Earth) |
| Faithful Car / Bạn đồng hành | `faithful_car` | `vehicle_distance_m` | `km_1000` 1,000 · `km_5000` 5,000 · `km_10000` 10,000 · `km_50000` 50,000 km with one vehicle |
| Provinces / Tỉnh thành | `provinces` | `provinces_count` | `prov_5` 5 · `prov_10` 10 · `prov_20` 20 · `prov_34` 34 (global base top; private only) |

Tier display names (by badge + tier id, never by threshold alone): Road Miles First Steps · Road
Explorer · Long Rider · Road Wanderer · Distance Keeper · Once around the Earth; Faithful Car
First Bond · Trusted Companion · Road Partners · Lifelong Companion; Provinces New Horizons ·
Many Lands · Across the Country · Far and Wide.

Retired before first release (not in catalogue): `km_25000`, `km_50000` on Road Miles. A served
catalogue may tune names/thresholds only within the metric whitelist (ADR 0013).

## Future candidates (not in the catalogue)

Long Hauler, Explorer, Cartographer, Trailblazer, Road Warrior, and cumulative explored-area /
lifetime-new-road ladders each need product + safety review and an ADR amendment. Removed for
good as milestones: Night Owl, Early Bird, Journal Keeper.

One-shot experience badges belong under Achievements, not here.

## Data and privacy

- Device ledger + merge rules: [`badge-ledger.md`](badge-ledger.md), `carodo-ios/docs/sync.md`
  (Badges).
- Server catalogue / published badges: later; App Attest; never leaderboard weight.
- Provinces never publish. Earning never posts.

## Acceptance

- Each metric reaches each active tier at its threshold and not below (unit tests).
- Offline bundled catalogue awards; unknown metrics ignored.
- Deleting drives leaves unlocks; Journey Detail medals go with the drive.
- Restore/import uses crossing drive’s end as `earned_at`.
- Backfill > 24 h: no moment / new-dot.
- No point, level, or target outside this catalogue’s milestones.
- `CarodoMedal` + Reduce Motion / VoiceOver as in the design system.
