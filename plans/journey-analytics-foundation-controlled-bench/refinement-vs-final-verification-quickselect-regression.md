# Targeted Refinement vs Foundation Final — controlled verification

**When:** 2026-11-25 02:11:06Z (UTC)
**Host:** simulator
**Dataset:** `/Users/tuanngo/code/carodo/drive-data` pin trip `10A8F867`
**Warm-ups / measured runs per phase:** 5 / 40
**Interleave:** round-robin batches of 5: final → refinement
**Wall clock:** 277s
**SHAs:** final=`c5dabf6` · refinement=`e27fa53`
**Build:** Debug simulator (shared `SIM_ID`), separate DerivedData per worktree
**Boundaries:** same `CONTROLLED_BENCH|` keys as [`controlled-verification.md`](controlled-verification.md)

## p50 comparison (Refinement vs Final)

| Metric | Final p50 | Refinement p50 | Δ | Final p95 | Refinement p95 |
|---|---:|---:|---:|---:|---:|
| Unpack | 35.9 | 35.6 | -0.9% | 40.2 | 36.2 |
| Fingerprint | 13.2 | 12.8 | -3.3% | 14.3 | 13.5 |
| analysisRoute | 46.4 | 46.0 | -0.9% | 50.5 | 51.1 |
| detailAnalysis | 47.3 | 47.3 | +0.0% | 48.4 | 52.3 |
| dynamics | 19.4 | 70.7 | +264.5% | 21.0 | 73.9 |
| Stepped sum | 149.8 | 199.4 | +33.2% | 154.7 | 211.8 |
| analyse | 144.9 | 177.1 | +22.2% | 148.3 | 190.8 |
| Cold session | 158.8 | 177.1 | +11.5% | 171.0 | 189.4 |
| Warm | 13.3 | 13.0 | -2.2% | 13.7 | 14.5 |
| Settle‖Detail | 172.3 | 189.8 | +10.2% | 183.1 | 198.1 |
| Post-settle | 13.3 | 13.1 | -1.5% | 14.4 | 13.4 |
| E2E (unpack+analyse) | 181.7 | 212.1 | +16.8% | 184.7 | 226.4 |

## Per-phase detail (p50 / p95 / mean ± stdev)

### final (n=40, trip=10A8F867, fixes=14644)

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 35.9 | 40.2 | 36.5 | 1.8 |
| Fingerprint | 13.2 | 14.3 | 13.3 | 0.6 |
| analysisRoute | 46.4 | 50.5 | 46.7 | 1.5 |
| detailAnalysis | 47.3 | 48.4 | 47.3 | 1.6 |
| dynamics | 19.4 | 21.0 | 19.4 | 0.7 |
| Stepped sum | 149.8 | 154.7 | 149.9 | 3.9 |
| analyse | 144.9 | 148.3 | 144.9 | 2.5 |
| Cold session | 158.8 | 171.0 | 160.2 | 6.0 |
| Warm | 13.3 | 13.7 | 13.2 | 0.5 |
| Settle‖Detail | 172.3 | 183.1 | 172.7 | 5.3 |
| Post-settle | 13.3 | 14.4 | 13.3 | 0.6 |
| E2E (unpack+analyse) | 181.7 | 184.7 | 181.4 | 2.6 |

### refinement (n=40, trip=10A8F867, fixes=14644)

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 35.6 | 36.2 | 35.5 | 1.1 |
| Fingerprint | 12.8 | 13.5 | 12.8 | 0.5 |
| analysisRoute | 46.0 | 51.1 | 46.0 | 1.7 |
| detailAnalysis | 47.3 | 52.3 | 47.6 | 1.9 |
| dynamics | 70.7 | 73.9 | 70.8 | 1.8 |
| Stepped sum | 199.4 | 211.8 | 199.8 | 5.3 |
| analyse | 177.1 | 190.8 | 177.8 | 6.2 |
| Cold session | 177.1 | 189.4 | 177.9 | 5.9 |
| Warm | 13.0 | 14.5 | 13.0 | 0.7 |
| Settle‖Detail | 189.8 | 198.1 | 190.1 | 5.0 |
| Post-settle | 13.1 | 13.4 | 12.9 | 0.4 |
| E2E (unpack+analyse) | 212.1 | 226.4 | 213.3 | 6.2 |

## heldTrack retained-memory trade-off (structural)

- `JourneyDetailCache.capacity` = 6
- `MemoryLayout<TripSample>.stride` = 112 bytes
- LRU-full estimate = capacity × fixes × stride = **9.38 MiB** (9,840,768 bytes)
- Unpacked-array stride upper bound (not Instruments RSS). Gaps / Entry overhead / allocator slack are extra. Final had no `heldTrack` (0 for this path).
- Trade-off: same-session reopen can skip unpack for passages/provinces; cost is retaining up to 6 unpacked tracks until LRU eviction.

## Complexity contracts checked in this study

- **Douglas–Peucker (`RouteSimplifier`):** classic worst-case **O(n²)**; explicit stack avoids deep recursion only — not a work bound. Accepted at finish/recovery off main actor.
- **Percentiles:** nearest-rank semantics vs sorted copy; DEBUG force exercises sort fallback.

## PV-50

Unchanged: Release/device gate before TestFlight — not this Simulator Debug study.

