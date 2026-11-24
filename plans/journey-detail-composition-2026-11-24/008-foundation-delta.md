# 008 — plan delta after Journey Analytics Foundation (v2)

**Date:** 2026-11-25  
**Status:** Waiting owner approval before any further implementation.  
**Skills:** SwiftUI / Swift concurrency / clean boundaries (AGENTS.md) — applied to this review only.

## What 008 already shipped (spike + PR A–C)

| Piece | State |
|---|---|
| Spike verdict | Split eventually via loaders + Map/Story hosts; no rewrite |
| PR A loaders | `Route` / `Passage` / `Province` / `Weather` loaders; façade owns generation |
| PR B | `JourneyDetailMapHost` (006-safe) |
| PR C | `JourneyDetailStoryHost`; chrome stays on `JourneyDetailView` |
| PR D observation bags | **Skipped** unless Instruments shows whole-page invalidation |

## Foundation changes that affect 008

| Decision | Implication for composition |
|---|---|
| `JourneyAnalytics` + `Result` (rules v2) | Pace / elevation / stops / dynamics are Domain facts — Views and hosts **bind**, they do not recompute |
| `JourneyAnalyticsSession` (Generation fingerprint, flight id, epoch) | Route/Dynamics loaders already join settle; further extractors must take session + generation, not a second unpack |
| Settle utility precompute | Cold open after save should hit warm/seed path; characterization should cover “open Detail during settle” if extended |
| Phase 3 deferred / no analytics table | No persistence loader; session cache only |
| Multi-pass retained | Do not fuse analytics into one ViewModel walk for “cleaner” composition |
| Hard Cornering / OBD / Motion | Out of scope — no UI hooks in 008 follow-ons |
| TD-104 province double `RouteCells.chain` | Optional small follow-up; not a god-split prerequisite |
| PV-50 | Device Release cold-open still open — do not claim production perf from Sim/Debug |

## Deltas to the original 008 sequence

1. **No new “analytics loader” PR.** Domain + session already exist; do not duplicate computation in Features.
2. **PR D remains optional / skip-default.** Prefer clearer host inputs over new `@Observable` bags.
3. **Any new 008 follow-on PR** (if owner wants more than A–C) should be thin chrome/maintainability only:
   - Keep visual/behaviour parity
   - Consume shared analytics facts from the façade / cache
   - No schema, no detection-rule, no Cornering UI
4. **Characterization:** existing load/track-sharing tests stay the gate; add settle→Detail join only if a follow-on touches that path.
5. **Perf baseline:** use **controlled** Foundation Final ([`../journey-analytics-foundation-controlled-bench/controlled-verification.md`](../journey-analytics-foundation-controlled-bench/controlled-verification.md)): session cold ~161 ms / analyse ~148 ms / warm ~13 ms / settle∥Detail one analyse on Sim Debug (n=40, trip `10A8F867`). Informal 214 ms Final row is superseded. Detail Composition changes must not reintroduce duplicate `analyse` starts on that path. **No A/B/C pick until owner reviews controlled findings.**

## Recommended next step (awaiting approval — after controlled perf review)

| Option | Action |
|---|---|
| **A (default)** | Treat composition 001–008 **closed** for god-split; next Detail work is feature-sized, using loaders + hosts + `JourneyAnalytics` |
| **B** | One optional chrome extract (`JourneyDetailChrome`) — parity-only, no observation split |
| **C** | Revisit PR D only with Instruments evidence of whole-page invalidation |

**STOP:** Do not start Option B/C until the owner picks one. Foundation Final is the perf baseline for whichever path.

## Veto list (unchanged + Foundation)

- Rewrite map coordinator / timeline UI / Replay / Trim in the same change  
- Move business analytics back into Views  
- Persist analytics table (Phase 3)  
- GPS Hard Cornering or OBD channels  
- Big-bang observation-bag split without evidence  
