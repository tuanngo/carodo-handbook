# Targeted Refinement vs Foundation Final — controlled verification

**When:** 2026-11-25 02:17:27Z (UTC)  
**Status:** **Accepted** (owner, 2026-11-25). Targeted Refinement closed with Foundation + 008 Option A.
Same methodology as the Foundation canonical baseline.  
**Host:** simulator  
**Dataset:** `/Users/tuanngo/code/carodo/drive-data` pin trip `10A8F867` · **14 644** fixes · class `car`  
**Warm-ups / measured runs per phase:** 5 / 40  
**Interleave:** round-robin batches of 5: final → refinement  
**Wall clock:** 213s  
**SHAs:** final=`c5dabf6` · refinement=`598821b` (post–Percentiles sort fix)  
**Build:** Debug simulator (shared `SIM_ID`), separate DerivedData per worktree  
**Boundaries:** same `CONTROLLED_BENCH|` keys as [`controlled-verification.md`](controlled-verification.md)  
**First-pass evidence (regressed):** [`refinement-vs-final-verification-quickselect-regression.md`](refinement-vs-final-verification-quickselect-regression.md) — multi-rank quickselect at `e27fa53` (dynamics **+264%**); not kept.

## Verdict

- **Stepped sum flat** (+0.2% p50): no presentation/dynamics stepped regression after keeping `Percentiles` on one sort.
- **`analyse` / cold / settle improved** (−12.3% / −19.8% / −18.4% p50): one Generation + one TrackQuality per analysis context (Targeted Refinement intent).
- **Warm / post-settle unchanged** (~13 ms): session cache hit path intact.
- **heldTrack:** ~**9.4 MiB** structural upper bound at LRU full (6 × 14 644 × 112 B stride); Final had none on this path.
- **No further Refinement refactor.** **PV-50** remains the Release/device gate before TestFlight.

## p50 comparison (Refinement vs Final)

| Metric | Final p50 | Refinement p50 | Δ | Final p95 | Refinement p95 |
|---|---:|---:|---:|---:|---:|
| Unpack | 35.8 | 36.3 | +1.4% | 36.4 | 36.7 |
| Fingerprint | 13.0 | 13.0 | -0.1% | 13.6 | 13.6 |
| analysisRoute | 46.2 | 45.9 | -0.6% | 47.8 | 47.4 |
| detailAnalysis | 47.1 | 47.4 | +0.6% | 49.0 | 48.3 |
| dynamics | 19.4 | 19.3 | -0.2% | 19.7 | 19.8 |
| Stepped sum | 148.7 | 149.0 | +0.2% | 152.6 | 151.7 |
| analyse | 144.4 | 126.7 | -12.3% | 147.2 | 128.7 |
| Cold session | 157.6 | 126.5 | -19.8% | 160.7 | 129.4 |
| Warm | 12.9 | 12.9 | +0.3% | 13.8 | 13.7 |
| Settle‖Detail | 170.8 | 139.4 | -18.4% | 175.2 | 142.2 |
| Post-settle | 13.0 | 13.0 | -0.0% | 13.7 | 13.6 |
| E2E (unpack+analyse) | 180.1 | 162.6 | -9.7% | 183.4 | 165.2 |

## Per-phase detail (p50 / p95 / mean ± stdev)

### final (n=40, trip=10A8F867, fixes=14644)

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 35.8 | 36.4 | 35.5 | 0.7 |
| Fingerprint | 13.0 | 13.6 | 12.9 | 0.5 |
| analysisRoute | 46.2 | 47.8 | 46.2 | 1.4 |
| detailAnalysis | 47.1 | 49.0 | 47.1 | 1.5 |
| dynamics | 19.4 | 19.7 | 19.2 | 0.5 |
| Stepped sum | 148.7 | 152.6 | 147.9 | 3.5 |
| analyse | 144.4 | 147.2 | 143.9 | 3.2 |
| Cold session | 157.6 | 160.7 | 156.8 | 3.6 |
| Warm | 12.9 | 13.8 | 13.0 | 0.5 |
| Settle‖Detail | 170.8 | 175.2 | 170.3 | 3.1 |
| Post-settle | 13.0 | 13.7 | 13.0 | 0.4 |
| E2E (unpack+analyse) | 180.1 | 183.4 | 179.4 | 3.4 |

### refinement (n=40, trip=10A8F867, fixes=14644)

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 36.3 | 36.7 | 35.9 | 0.8 |
| Fingerprint | 13.0 | 13.6 | 12.9 | 0.4 |
| analysisRoute | 45.9 | 47.4 | 46.1 | 1.1 |
| detailAnalysis | 47.4 | 48.3 | 47.0 | 1.2 |
| dynamics | 19.3 | 19.8 | 19.1 | 0.5 |
| Stepped sum | 149.0 | 151.7 | 148.1 | 3.1 |
| analyse | 126.7 | 128.7 | 125.8 | 3.0 |
| Cold session | 126.5 | 129.4 | 126.0 | 2.6 |
| Warm | 12.9 | 13.7 | 12.9 | 0.4 |
| Settle‖Detail | 139.4 | 142.2 | 138.6 | 3.0 |
| Post-settle | 13.0 | 13.6 | 12.9 | 0.4 |
| E2E (unpack+analyse) | 162.6 | 165.2 | 161.7 | 3.2 |

## heldTrack retained-memory trade-off (structural)

- `JourneyDetailCache.capacity` = 6
- `MemoryLayout<TripSample>.stride` = 112 bytes
- LRU-full estimate = capacity × fixes × stride = **9.38 MiB** (9,840,768 bytes)
- Unpacked-array stride upper bound (not Instruments RSS). Gaps / Entry overhead / allocator slack are extra. Final had no `heldTrack` (0 for this path).
- Trade-off: same-session reopen can skip unpack for passages/provinces; cost is retaining up to 6 unpacked tracks until LRU eviction.

## Complexity contracts checked in this study

- **Douglas–Peucker (`RouteSimplifier`):** classic worst-case **O(n²)**; explicit stack avoids deep recursion only — not a work bound. Accepted at finish/recovery off main actor (`docs/architecture.md`).
- **Percentiles:** nearest-rank after **one ascending sort** per distribution (**O(n log n)**). Semantics match `nearestRank` on a sorted copy (`PercentilesTests`). Multi-rank quickselect was measured slower on this trip and rolled back (`598821b`).

## PV-50

Unchanged: Release/device gate before TestFlight — not this Simulator Debug study.

