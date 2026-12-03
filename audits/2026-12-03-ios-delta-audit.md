# 2026-12-03 carodo-ios delta audit (since 2026-11-25)

Read-only audit of what carodo-ios changed after the Journey Analytics / Feed wire audits of
2026-11-25. Baseline `1839cce2` (2026-11-25) → first write at `440d7e85` (~182 commits). Hotspot
slices: **Places**, **Integrations**, **trip_figures / day-night**. Prior open findings were
reconciled first ([ledger](2026-12-03-audit-ledger-reconcile.md)).

**Re-check:** 2026-12-03 evening against HEAD `a19b7a36` (after agent fix commits `5ff28199`,
`a19b7a36`). Owner: fix all except B1 (aware, defer until measured). Status column below is that
re-check.

**Not audited:** widget-only churn, String Catalog polish beyond TD-111, carodo-app except
plan-linked notifications. Device behaviour not re-proven.

**Disposition key:** **Fixed** · **Narrowed (TD)** · **Still open** · **Deferred (TD)** · **Accept**

---

## 1. Verdict (after re-check)

Places save/cancel and passenger coverage are fixed. Integrations A1/A2 were **not** rewritten as
first proposed: owner kept the noise top-up rule and recorded the leftover as **TD-114**. **A6**
accepted by the owner (2026-12-03): hiding a secondary figure whose read failed follows *Unknown
is not zero*; its misleading comment was corrected (carodo-ios `200b827e`). **B1** deferred by owner
as **TD-115**.

Nothing here wants a schema reopen. Remaining product work from this audit: TD-114 when a real
alternate top-up wording shows up.

---

## A · Logic / privacy (ranked) — status at `a19b7a36`

| # | Finding | Status | Evidence / note |
|---|---|---|---|
| A1 | Catalog word → `.notTransaction` drop before generic reader | **Narrowed → TD-114** | `SourceFormatReader` / `TransactionStage` unchanged. Bank “NAP TIEN VETC/ePass” is dropped earlier by `MessageNoise.topUps` (`MessageIntakeTests.testABankTopUpOfATollAccountIsNoPayment`, `5ff28199`). Leftover: other top-up wordings still hit ePass/VETC kinding — TD-114 |
| A2 | `kinds.count == 1` forces toll (ePass word) | **Narrowed → TD-114** | `KindRulesStage.swift:12-15` unchanged; same TD |
| A3 | `coverage` ignored rider (passenger stalls match) | **Fixed** `5ff28199` | `coverage` now `t.rider = ?` (driver); `testAPassengersRideStillRecordingKeepsNoChargeWaiting`. Residual: still no `parent_id IS NULL` (passages have it) — Accept for now (joined parts rarely recording) |
| A4 | Save `Task` + ✕ after dismiss reopens place | **Fixed** `a19b7a36` (alternate) | ✕/`close` disabled while `isSaving` (`NewPlaceCard`, editor toolbar, rename ✕). Unstructured `Task` remains; cancel during write is refused instead of cancelled |
| A5 | Cancel after delete/save left `request` set | **Fixed** `a19b7a36` | Delete always clears `request` / sets `isDeleted`; cancel after write clears `request`; `testADeleteDoneAsTheSheetClosesIsNoLongerBusy` |
| A6 | New-road refresh assigns `nil` on throw | **Accept** (owner, 2026-12-03; TD-116) | Not a defect: carodo-ios AGENTS.md *Unknown is not zero* lets a failed secondary read hide its figure; it never shows a wrong one. Detail keeping the prior value is a display difference only. `JourneysViewModel.refreshDetails` said a failed read keeps what was shown: corrected to say a month's new road is hidden (carodo-ios `200b827e`) |

Privacy spot-check unchanged: plates as keyed hashes (ADR 0023); no coords in Integrations log lines in this pass.

---

## B · Performance / main actor

| # | Finding | Status | Evidence / note |
|---|---|---|---|
| B1 | Place sheet stays: one SQL per visit (`nextStarts`) | **Deferred → TD-115** | Owner 2026-12-03: aware; cost acceptable today; revisit when measured slow on a large Home/Work page. Still `@concurrent` (`PlaceVisitsPage` / `GRDBJourneyRepository.nextStarts`) |

Checked and sound: day/night / new-road counters off main actor; Integrations pipeline `@concurrent`.

---

## C · Considered and rejected

| Topic | Why |
|---|---|
| Readable plate in filter-words Keychain | ADR 0023 / owner exception |
| Approximate dedup with both `place_text` nil | Documented in message-pipeline |
| Counter race (bases then route) | Documented; next `JournalUpkeep` corrects |
| Figures missing from iCloud / `.carodo` | Intentional — derived |
| A3 `parent_id` on coverage | Accept residual; rare while recording |
| Prior Nov 20/24 ranked items | Fixed/Accepted — [ledger](2026-12-03-audit-ledger-reconcile.md) |

---

## D · What’s left (no new groups unless picked)

| Item | Action |
|---|---|
| **TD-114** | When a real bank top-up wording bypasses “nạp tiền”: extend `MessageNoise.topUps` + fixture |
| **TD-115** (B1) | Measure on device when a place with many visits feels slow; then one ordered scan |
| Ledger carry-over | TD-79, TD-94, TD-106; close stale TD-96 vs TD-99 |

---

## E · Verification this re-check ran

- Code read at `a19b7a36` for every row above.
- Full `task test` on the shared simulator: **3553 passed**, 38 skipped; **1 unrelated failure**
  (`AtlasOverlaysTests/testRidesStayAThinGreyLineUnderTheGlow` — glow stroke count, not this audit).
  New regression tests from `5ff28199` / `a19b7a36` are in that green set.
