# 008 — plan delta after Journey Analytics Foundation (v2)

**Date:** 2026-11-25  
**Status:** **Closed — Option A** (owner, 2026-11-25). God-split programme finished; no further 008 B/C.  
**Skills:** SwiftUI / Swift concurrency / clean boundaries (AGENTS.md).

## What 008 already shipped (spike + PR A–C)

| Piece | State |
|---|---|
| Spike verdict | Split eventually via loaders + Map/Story hosts; no rewrite |
| PR A loaders | `Route` / `Passage` / `Province` / `Weather` loaders; façade owns generation |
| PR B | `JourneyDetailMapHost` (006-safe) |
| PR C | `JourneyDetailStoryHost`; chrome stays on `JourneyDetailView` |
| PR D observation bags | **Skipped** — revisit only with Instruments evidence of whole-page invalidation |

## Owner decision (2026-11-25)

| Choice | Meaning |
|---|---|
| **Option A** | Composition **001–008 closed** for the god-split. Further Journey Detail work is **feature-sized**: loaders + hosts + bind to `JourneyAnalytics` / `JourneyAnalyticsSession`. No parallel analytics refactor. |
| **Option B** (`JourneyDetailChrome`) | **Not started** — only if a real maintainability need appears. |
| **Option C** (PR D bags) | **Not started** — only with profiling evidence of whole-page invalidation. |

## Foundation changes that affect Detail going forward

| Decision | Implication |
|---|---|
| `JourneyAnalytics` + `Result` (rules v3 after Targeted Refinement) | Pace / elevation / stops / dynamics are Domain facts — Views and hosts **bind**, they do not recompute; `TrackQuality` not on `Result` |
| `JourneyAnalyticsSession` (Generation fingerprint, flight id, epoch) | Loaders join settle; new extractors take session + generation, not a second unpack |
| Fingerprint overhead | **Accepted** trade-off for cache correctness — do not optimise away |
| Settle utility precompute | Cold open after save should hit warm/seed path |
| Phase 3 deferred / no analytics table | Session cache only |
| Multi-pass retained | Do not fuse analytics into one ViewModel walk for “cleaner” composition |
| Hard Cornering / OBD / Motion | Out of scope — no UI hooks from composition leftover |
| TD-104 province double `RouteCells.chain` | Backlog follow-up; not a god-split prerequisite |
| PV-50 | Open until Release/device before TestFlight — no production perf claim from Sim/Debug |

## Perf baseline (canonical)

Use **controlled** Foundation Final:  
[`../journey-analytics-foundation-controlled-bench/controlled-verification.md`](../journey-analytics-foundation-controlled-bench/controlled-verification.md)

| Signal (Sim Debug, n=40, trip `10A8F867`) | p50 |
|---|---:|
| Stepped sum | ~151 ms |
| `analyse` | ~148 ms |
| Session cold | ~161 ms |
| Session warm / post-settle | ~13 ms |
| Settle‖Detail | ~174 ms (one analyse-class) |

Informal Final absolute ms (214 / 207) are **superseded**. Feature-sized Detail changes must not reintroduce duplicate `analyse` starts on the settle/Detail path.

## Veto list (still in force)

- Rewrite map coordinator / timeline UI / Replay / Trim in the same change as unrelated Detail work  
- Move business analytics back into Views  
- Persist analytics table (Phase 3) without a new owner decision  
- GPS Hard Cornering or OBD channels  
- Big-bang observation-bag split without evidence  
- Option B/C without documented need / Instruments evidence  
