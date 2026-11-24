# Plan 007: One shared `detailTrack` read per open

> **Drift check**: `git diff --stat 6c297b8..HEAD -- Carodo/Features/Journeys/ViewModels/Detail/JourneyDetailViewModel.swift docs/specs/journey-detail.md CarodoTests/Features/Journeys/`

## Status

- **DONE** (2026-11-24): `openTrack` + `detailTrackForOpen` shared by analysis/passages/provinces; dropped after load; counting tests assert one read.
- **Priority**: P2 · **Effort**: M · **Risk**: MED · **Depends on**: 004 · **Category**: perf
- **Planned at**: commit `6c297b8`, 2026-11-24

## Why this matters

Spec: page reads raw track once; analyses share it. `loadPassages` / `loadProvinces` can call `detailTrack` again when `tunnelGaps`/track nil.

## Current state

- Spec `journey-detail.md` ~576–580 — one shared track per open.
- `loadPassages` ~797–800 second read; `loadProvinces` ~536–537 possible third.
- Cache keeps `tunnelGaps` after first open (test `testATunnelsTimeIsKeptWithTheCache`).

## Scope

**In**: ViewModel load pipeline; counting-repo test; spec if clarifying lifetime.
**Out**: Share/GPX action re-reads (acceptable) unless easy to reuse page track until dismiss.

## Steps

1. Keep `JourneyDetailTrack?` for the open (page-scoped); pass into passages/provinces.
2. Do not retain forever — clear on reload generation bump / dismiss if needed.
3. Counting repository test: one open-path `detailTrack` when tunnels need gaps.

## Done criteria

- [x] First open with tunnels: one `detailTrack` for analysis+gaps+provinces path
- [x] Generation still respected (004)
- [x] Tests + lint · README → DONE

## STOP conditions

- Holding full track blows memory on long drives — measure / ask before caching bytes beyond analysis route.
