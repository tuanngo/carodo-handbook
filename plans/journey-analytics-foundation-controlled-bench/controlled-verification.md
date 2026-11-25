# Journey Analytics Foundation — controlled verification (canonical baseline)

**When:** 2026-11-24 → 25 (UTC)  
**Status:** **Accepted** (owner, 2026-11-25). Canonical Foundation performance baseline.  
Foundation programme **COMPLETE** with Targeted Refinement + 008 Option A (same day).  
**Supersedes:** informal single-session Final harness absolute ms (stepped 207.6 / analyse 214.4).  
**Decisions locked with this acceptance:** no fingerprint optimisation; no Foundation reopen; no schema change; fingerprint overhead kept for cache correctness; **PV-50** open until Release/device before TestFlight; **TD-104** stays deferred backlog.  
**Detail Composition:** Option **A** closed — god-split finished (see [`../journey-detail-composition-2026-11-24/008-foundation-delta.md`](../journey-detail-composition-2026-11-24/008-foundation-delta.md)).  
**Refinement follow-up (accepted):** [`refinement-vs-final-verification.md`](refinement-vs-final-verification.md).

---

## Methodology

| Item | Value |
|---|---|
| Worktrees | `carodo-ios-bench-p0` @ `b2c7efd` · `carodo-ios-bench-p1` @ `205245e` · `carodo-ios-bench-final` @ `c5dabf6` |
| Host | Shared Simulator Debug (`SIM_ID` iPhone 17 / iOS 26.0) on Mac mini |
| Build | Debug; separate DerivedData per worktree; `build-for-testing` once, then `test-without-building` |
| Dataset | Host `/Users/tuanngo/code/carodo/drive-data`; pin trip `10A8F867`; **14 644** fixes; class `car` |
| Interleave | Round-robin batches of **5** measured runs: p0 → p1 → final |
| Warm-ups | First launch of a phase: 3–5; later launches: 2 (not scored) |
| Measured runs | **40 per phase** (n=40) |
| Clock | `ContinuousClock` wall ms inside the XCTest process |
| Log key | `CONTROLLED_BENCH\|` (figures only; no coordinates — P5) |
| Runner | `run_controlled_bench.py` (host-side); temporary `ControlledFoundationBenchTests` only in worktrees — **not** on `main` / production |
| Artefacts | `controlled-verification.json` (all rows + summary); this file |

### Measurement boundaries (same keys every phase)

| Key | What is timed |
|---|---|
| `unpack_ms` | `TrackCodec.decode` of the packed track |
| `fingerprint_ms` | Final only: `JourneyAnalytics.Generation.trackFingerprint` (P0/P1: N/A) |
| `route_ms` | `TripReplay.analysisRoute` |
| `detail_ms` | `JourneyDetailAnalysisBuilder.build` |
| `dynamics_ms` | Dynamics path (P0 inline / P1+ `JourneyAnalytics.dynamicsOutcome`) |
| `stepped_sum_ms` | unpack + route + detail + dynamics (same run) |
| `analyse_ms` | P0: sequential route+detail+dynamics after unpack; P1+/Final: `JourneyAnalytics.analyse` |
| `cold_ms` / `warm_ms` | Final: `JourneyAnalyticsSession.result` miss then hit; P1: first/second full `analyse` (no session) |
| `settle_ms` | Final only: parallel settle∥Detail join on one session |
| `post_settle_ms` | Final only: third `result` after settle join (expect warm) |
| `e2e_ms` | unpack + analyse |

---

## Verdict (accepted)

**No meaningful stepped-sum regression.** Final stepped p50 **151.1 ms** vs Phase 1 **151.7 ms** (−0.4%).  
Final `analyse` **+9.7%** vs Phase 1 is explained by the **~13.1 ms** v2 fingerprint (cache-correctness trade-off — **keep**).  
Session warm / post-settle **~13 ms**; settle∥Detail ≈ one cold analyse-class cost.  
Informal Final deltas (+35% stepped / +57% analyse) **do not** bind decisions.

---

## Canonical tables (n=40 each)

### Cross-phase p50

| Metric | Phase 0 | Phase 1 | Final | Final vs P1 | Final vs P0 |
|---|---:|---:|---:|---:|---:|
| Unpack | 36.4 | 35.8 | 36.2 | +1.1% | −0.4% |
| Fingerprint | — | — | 13.1 | — | — |
| analysisRoute | 49.0 | 47.3 | 47.2 | −0.3% | −3.6% |
| detailAnalysis | 49.2 | 48.4 | 48.2 | −0.5% | −2.1% |
| dynamics | 19.8 | 19.6 | 19.6 | +0.0% | −1.4% |
| Stepped sum | 153.8 | 151.7 | **151.1** | **−0.4%** | −1.8% |
| analyse | 117.1 | 134.9 | **148.0** | **+9.7%** | +26.4% |
| Cold session | — | 134.9† | **161.4** | +19.6% | — |
| Warm | — | 135.2† | **13.3** | cache | — |
| Settle‖Detail | — | — | **173.8** | — | — |
| Post-settle | — | — | **13.3** | — | — |
| E2E (unpack+analyse) | 154.3 | 170.9 | 183.7 | +7.5% | +19.0% |

† Phase 1 has no `JourneyAnalyticsSession`: cold/warm are first/second full `analyse`.

### Phase 0 — p50 / p95 / mean / stdev

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 36.4 | 55.8 | 40.0 | 7.4 |
| analysisRoute | 49.0 | 69.7 | 52.9 | 8.4 |
| detailAnalysis | 49.2 | 86.0 | 54.5 | 12.3 |
| dynamics | 19.8 | 37.1 | 22.3 | 6.0 |
| Stepped sum | 153.8 | 243.2 | 169.7 | 32.0 |
| analyse | 117.1 | 196.1 | 131.6 | 28.0 |
| E2E | 154.3 | 248.9 | 171.5 | 33.9 |

### Phase 1 — p50 / p95 / mean / stdev

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 35.8 | 58.0 | 38.7 | 7.8 |
| analysisRoute | 47.3 | 62.5 | 49.8 | 7.3 |
| detailAnalysis | 48.4 | 78.6 | 52.1 | 10.3 |
| dynamics | 19.6 | 27.3 | 20.9 | 3.9 |
| Stepped sum | 151.7 | 215.4 | 161.5 | 26.0 |
| analyse | 134.9 | 187.2 | 141.4 | 19.6 |
| Cold (= analyse) | 134.9 | 187.2 | 141.4 | 19.6 |
| Warm (2nd analyse) | 135.2 | 208.0 | 145.4 | 26.9 |
| E2E | 170.9 | 236.4 | 180.2 | 26.0 |

### Final — p50 / p95 / mean / stdev

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Unpack | 36.2 | 39.2 | 36.5 | 2.6 |
| Fingerprint | 13.1 | 15.7 | 13.3 | 1.1 |
| analysisRoute | 47.2 | 53.6 | 47.6 | 2.7 |
| detailAnalysis | 48.2 | 53.7 | 49.6 | 6.5 |
| dynamics | 19.6 | 24.2 | 20.0 | 1.7 |
| Stepped sum | 151.1 | 173.3 | 153.8 | 11.9 |
| analyse | 148.0 | 178.4 | 152.0 | 12.6 |
| Session cold | 161.4 | 202.0 | 166.2 | 14.3 |
| Session warm | 13.3 | 13.8 | 13.2 | 0.5 |
| Settle‖Detail | 173.8 | 251.4 | 182.2 | 29.0 |
| Post-settle | 13.3 | 13.9 | 13.2 | 0.5 |
| E2E | 183.7 | 214.9 | 188.5 | 14.6 |

---

## Interpretation (binding)

1. Stepped path is flat across phases within noise — **no optimisation programme** from this study.
2. Fingerprint cost is intentional for Generation / session cache correctness — **do not sample, fuse, or drop**.
3. Warm and post-settle prove the session cache; settle∥Detail stays one analyse-class join.
4. Phase 0→1 analyse uplift is shared-API orchestration, not Final-specific.
5. Informal Final absolute ms are historical only.

---

## Limitations

| Limit | Detail |
|---|---|
| Debug Simulator only | Not Release; not physical device — **PV-50** still required before TestFlight production claims |
| One long trip | Pin `10A8F867` (14k fixes); other lengths / classes not re-sampled here |
| Host `drive-data` | Opt-in XCTest on the Mac; not the on-device journal path |
| Worktree benches | Temporary; not shipped; do not put Debug-only harness into production |
| Batch size 5 | Final Sim occasionally jetsamed / hung on ~10+ heavy session iterations per process; methodology used smaller interleaved batches + reboot when needed |
| Phase 1 warm ≠ Final warm | No session in Phase 1 — structural comparison only |
| Instruments | Time Profiler (35 s, all-processes) did not yield a clean Carodo-only hang call tree from CLI; Allocations trace malformed — **no peak-memory number** |
| LongDrive PERF | Separate SampleJournal/`JourneyDetailViewModel.load` path; informal Sim +66% **not** re-controlled here and does not override this baseline |
| MainActor fingerprint | `Generation.make` on the session’s actor includes the hash; `analyse` itself stays `@concurrent` |

---

## Informal Final harness (superseded for absolute ms)

Non-interleaved 5-run Final session: stepped **207.6** / analyse **214.4** / fingerprint **16.9** / warm **13.6** / settle **201.1**. Structural signals (warm hit, settle dedupe) matched; absolute ms did not — attributed to host/load variance once controlled data existed.

---

## Debt (unchanged by acceptance)

| ID | Status |
|---|---|
| **PV-50** | Open — Release + device cold-open before TestFlight production claims |
| **TD-104** | Backlog — province double `RouteCells.chain`; not a Foundation reopen |

---

## What acceptance forbids

- Fingerprint “optimisation” (sampling, fusion, dropping fields for speed)  
- Reopening Foundation architecture or Phase 3 schema  
- Removing correctness safeguards to chase ms  
- Treating informal Final or uncontrolled LongDrive deltas as the baseline  
- Option B/C Detail composition work without a real need or profiling evidence  
