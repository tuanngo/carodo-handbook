# Journey Analytics Foundation — controlled verification

**When:** 2026-11-24 → 25 (UTC)  
**Status:** Findings ready for owner review. **No 008 A/B/C selection.** Architecture / schema unchanged.  
**Worktrees:** `carodo-ios-bench-p0` @ `b2c7efd` · `carodo-ios-bench-p1` @ `205245e` · `carodo-ios-bench-final` @ `c5dabf6`  
**Host:** shared Simulator Debug (`SIM_ID` iPhone 17 / iOS 26.0), Mac mini  
**Dataset:** `/Users/tuanngo/code/carodo/drive-data` pin trip `10A8F867`, **14 644** fixes, class `car`  
**Method:** interleaved round-robin batches of 5 measured runs (p0 → p1 → final), warm-ups per launch, **40 measured runs per phase**; identical metric keys (`CONTROLLED_BENCH|`); separate DerivedData per worktree  
**Artefacts:** `controlled-verification.json`, `controlled-bench-lines.log`, `run_controlled_bench.py` (host-side; temporary benches live only in worktrees)

## Verdict

Under controlled interleaved measurement, **Foundation Final is not a stepped-sum regression** vs Phase 0 or Phase 1. The earlier informal Final session (+35% stepped / +57% analyse vs Phase 1) does **not** reproduce. The ~13 ms v2 fingerprint accounts for essentially all of the Final vs Phase 1 `analyse` delta. Session warm / post-settle stay ~13 ms with settle∥Detail ≈ one cold analyse. **No root-cause optimisation proposed** (no confirmed structural regression). **PV-50 remains open** (Release + device).

## p50 comparison (n=40 each)

| Metric | Phase 0 p50 | Phase 1 p50 | Final p50 | Final vs P1 | Final vs P0 |
|---|---:|---:|---:|---:|---:|
| Unpack | 36.4 | 35.8 | 36.2 | +1.1% | −0.4% |
| Fingerprint | — | — | 13.1 | — | — |
| analysisRoute | 49.0 | 47.3 | 47.2 | −0.3% | −3.6% |
| detailAnalysis | 49.2 | 48.4 | 48.2 | −0.5% | −2.1% |
| dynamics | 19.8 | 19.6 | 19.6 | +0.0% | −1.4% |
| Stepped sum | 153.8 | 151.7 | 151.1 | **−0.4%** | −1.8% |
| analyse | 117.1 | 134.9 | 148.0 | **+9.7%** | +26.4% |
| Cold Detail/session | — | 134.9† | 161.4 | +19.6% | — |
| Warm | — | 135.2† | 13.3 | cache | — |
| Settle‖Detail | — | — | 173.8 | — | — |
| Post-settle | — | — | 13.3 | — | — |
| E2E (unpack+analyse) | 154.3 | 170.9 | 183.7 | +7.5% | +19.0% |

† Phase 1 has no `JourneyAnalyticsSession`: `cold`/`warm` are first/second full `analyse` (not a cache).

### Final p95 (n=40)

| Metric | p50 | p95 | mean | stdev |
|---|---:|---:|---:|---:|
| Fingerprint | 13.1 | 15.7 | 13.3 | 1.1 |
| Stepped sum | 151.1 | 173.3 | 153.8 | 11.9 |
| analyse | 148.0 | 178.4 | 152.0 | 12.6 |
| Session cold | 161.4 | 202.0 | 166.2 | 14.3 |
| Session warm | 13.3 | 13.8 | 13.2 | 0.5 |
| Settle‖Detail | 173.8 | 251.4 | 182.2 | 29.0 |
| Post-settle | 13.3 | 13.9 | 13.2 | 0.5 |

## Interpretation

1. **Stepped sum flat.** Unpack / route / detail / dynamics agree across phases within noise. Final stepped p50 **151.1 ms** vs Phase 1 **151.7 ms**. The informal Final stepped **207.6 ms** was host/load variance, not a code regression.
2. **Analyse +9.7% vs Phase 1 ≈ fingerprint.** Final−P1 analyse ≈ **13.1 ms**; isolated `trackFingerprint` p50 = **13.1 ms**. `Generation.make` (inside `analyse` / session) walks the same fields. No evidence of a second unexplained O(n) pass beyond the intentional v2 fingerprint.
3. **Session cold +19.6% vs Phase 1 analyse** ≈ fingerprint + MainActor `Generation.make` before the `@concurrent` analyse Task + Result store. Warm and post-settle **~13 ms** confirm cache hit; settle∥Detail stays one analyse-class cost.
4. **Phase 0 → Phase 1 analyse +15%** (117 → 135) is orchestration overhead of the shared API (presentation + dynamics behind one entry), not Final-specific.
5. **Do not sample or fuse the fingerprint**; cost ≪ full analyse and is explained.
6. **No schema / safeguard removal / architecture reopen** indicated.

## Informal Final baseline (superseded for absolute ms)

Previous single-session Final harness (5 runs, non-interleaved) reported stepped **207.6** / analyse **214.4** / fingerprint **16.9**. Keep that log for history only; **use this controlled table for decisions.** Structural signals from the informal run (warm hit, settle dedupe, warm_extra_analyse_starts=0) still hold and are confirmed here.

## Instruments

| Capture | Result |
|---|---|
| Time Profiler (Sim, all-processes, 35 s, during Final bench) | Trace recorded; CLI export is all-process noise (host tools + sim). No Carodo-only hang (>250 ms microhang threshold configured) isolated to analytics symbols from the export. Trace **not** committed (large). |
| Allocations (same setup) | Trace **malformed** / incomplete — no peak-memory figure. |
| Main-thread blocking | Wall harness: fingerprint + `Generation.make` run where session is MainActor; `JourneyAnalytics.analyse` remains `@concurrent`. No production change. |

**Conclusion:** Instruments did not contradict the wall-clock story; did not yield a separate peak-memory number this session.

## PV-50 (Release + device) — assessed, still open

| Path | Why it does not close PV-50 |
|---|---|
| Host `drive-data` XCTest | Needs host filesystem; not on-device Release |
| `SampleJournal` / LongDrive PERF | Lives under `Core/PreviewData`, **excluded from Release** |
| Putting Debug-only harness into production | **Rejected** (owner constraint) |

**To close later (owner pick, not this step):** Release-safe opt-in — synthetic packed track in the **test** bundle (no GPS commit), or figures-only read of the on-device journal DB under a developer gate. Device is available (`TuanNgo iPhone`); harness gap remains.

## LongDrive Sim informal +66%

Not re-run in this controlled microbench (different path: `JourneyDetailViewModel.load` + SampleJournal). Controlled stepped/analyse evidence does **not** support treating that single LongDrive delta as Foundation regression without its own interleaved worktree study. Left open as optional follow-up, not blocking.

## What this does *not* do

- No 008 Option A/B/C choice  
- No Foundation architecture reopen  
- No schema / correctness-safeguard removal  
- No production code change on `main`

## Next (awaiting review)

Owner reviews these findings. If accepted: treat Final controlled numbers as the Detail Composition perf baseline; PV-50 stays open; proceed to 008 discussion only after that review.
