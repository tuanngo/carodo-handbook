# Audit ledger reconcile (2026-12-03)

**Date:** 2026-12-03  
**Repos:** `carodo-ios` at `440d7e85` (read-only). Handbook audits/plans only were updated.  
**Purpose:** Re-check open findings from the 2026-11-20 full audit and the 2026-11-24 delta against
HEAD so the next delta does not re-discover fixed work. This file is a **status ledger**, not a new
finding list — full evidence stays in the source audits and in `plans/technical-debt.md`.

**Disposition:** **Fixed** (commit) · **Still open** (current evidence) · **Accepted / superseded**
(TD/KL or owner call) · **Needs owner call**

---

## 1. Audit index (what changed in README)

| Audit | Ledger note |
|---|---|
| 2026-11-12 source audit | Added to README; iOS batches fixed; backend leftovers under TD-20 / Feed |
| 2026-11-20 full | Groups 1–5 done; residuals below |
| 2026-11-24 delta | Groups 1–7 done; residuals below / TD |
| 2026-11-24 Journey Analytics Foundation | PV-50 + TD-104 closed; TD-105 Accepted (independent review) |
| 2026-11-25 independent review | **Closed** |
| 2026-11-25 Feed API wire | Unchanged: decided, N1 done |
| Plan `audit-2026-11-20-group-5.md` | Header corrected **in progress → done** (reconcile) |

---

## 2. 2026-11-24 delta — A1–A22 × groups

| ID | Group | Status at HEAD |
|---|---|---|
| A1 | G1 | Fixed `a43880d` |
| A2–A4 | G2 | Fixed `7cae836` |
| A5, A6, A13 (claim), A14, A16, A17 | G3 | Fixed `6ec7844` |
| A8–A10, A18 (Replay chips half), B1 | G4 | Fixed `a412286` |
| A7, A19 | G5 | Fixed `b896cf5` |
| A11, A12, A15, B3, B4 | G6 | Fixed `85e5dd7` |
| A20, B5, B6, D/C leftovers | G7 | Fixed `ae222c5` / `1bc8a7c` |
| A18 stop∩toll overlap | — | Accepted (rejected in G4–6 plan) |
| A21 | — | Accepted (rejected in G7; window fixed at 168h) |
| A22 + weather `.public` keys | G1 | Fixed `a43880d` |
| B2 | G6 → TD-98 | Closed later `2b897a0` |
| B7 | G7 → TD-99 | Closed `ea66ad3` |

**A13 residual:** claim-before-read fixed passages/weather; revision match on save and out-of-route
drop in `JourneyPassageLine.make` remain **TD-94** (Still open).

---

## 3. 2026-11-20 full — still open after groups 1–5

| Id | Status | Evidence at HEAD |
|---|---|---|
| TRK-1…4, DAT-1/2/4/5/6/9, UIA/UIB (planned), XC-1/3/5, API-2/3/10 | Fixed | See group plans 1–5 / G3 |
| DAT-3 leftover → **TD-79** | **Still open** | `GRDBJourneyRepository+Backup.swift:126-129` inserts track bytes without `TrackCodec` decode/bounds |
| UIB-5 Garage half | **Still open** | `GarageViewModel.swift:98-99` still runs `PassportAnalysis.vehicleTotals` on load (main actor) |
| XC-2 | **Still open** | Dark ground `30/255…` duplicated in `ReplayVideoOverlay.swift:53` and `ShareCardRenderer.paper` `:368-369` |
| XC-4 | **Still open** | Named test gaps (`JournalUpkeep`, Feed transport/answers) still absent as dedicated suites |
| XC-8 fades / XC-9 / XC-10 / TRK-8 | Accepted | Left on purpose |
| API-1 | Accepted **TD-81** | |
| API-5 | Accepted **TD-82** | |

Device checks still pending (not open code bugs): TRK-1 pause/resume; TRK-4 kill mid-drive; G5-3
long finish/recovery; PV-43/44 as listed in TD.

---

## 4. Related TD rows (audit-cited)

| ID | Status |
|---|---|
| TD-79 | Still open (DAT-3 `.carodo` restore) |
| TD-81, TD-82 | Accepted |
| TD-94 | Still open (partly done: claim; revision + out-of-route left) |
| TD-95 | Still open (passage polish) |
| TD-96 | **Superseded by TD-99** (`ea66ad3`) — TD-96 row text still says Open; needs owner close/merge |
| TD-98…TD-101, TD-102 | Closed |
| TD-106 | Still open (`deriveArrived` / enrichment basis — same family as TD-94) |

---

## 5. Needs owner call (ledger only)

| Item | Question |
|---|---|
| TD-96 vs TD-99 | Close or merge the stale TD-96 row? |
| TD-94 / TD-106 | Require revision/`StoredTrip.Basis` on enrichment writes next touch? |
| XC-2 | One shared dark paper colour now, or leave until next share/video pass? |
| UIB-5 Garage | Move totals off the main actor, or accept for current garage size? |
| XC-4 | Schedule the named test gaps, or demote? |

---

## 6. Gate for the 2026-12-03 delta

Still-open High/Medium from Nov 20/24 that matter for product correctness today are few and already
in TD: **TD-79, TD-94, TD-106**, plus low-urgency **XC-2, UIB-5 Garage, XC-4**. Everything else from
those audits’ ranked lists is Fixed or Accepted. The new delta ([2026-12-03-ios-delta-audit.md](2026-12-03-ios-delta-audit.md))
covers Places, Integrations, and `trip_figures` since 2026-11-25 only.
