# Audits

Source audits of the repositories and what each one taught us. An audit file records the cases it
found, how each was fixed (with the commit) and the pattern behind it, so the same mistake is
caught in review instead of found again in the next audit.

- One file per audit: `YYYY-MM-DD-<repo>-source-audit.md`.
- Each case: what went wrong, why it slipped through, the fix and its commit, the test that now
  guards it, and the rule that avoids it next time.
- A rule that binds the code (not just this audit) also lands in the repository's `AGENTS.md` or
  `docs/`; the audit links to it, never the other way round.
- Open-finding status across audits is reconciled in
  [2026-12-03 audit ledger](2026-12-03-audit-ledger-reconcile.md) (re-checked against carodo-ios HEAD).

| Audit | Repo | Cases | State |
|---|---|---|---|
| [2026-11-07 iOS source audit](2026-11-07-ios-source-audit.md) | `carodo-ios` | 7 | All fixed and committed; device checks pending |
| [2026-11-12 source audit](2026-11-12-carodo-source-audit.md) | `carodo-ios`, `carodo-app` | H/M/L batches | iOS batches fixed; backend leftovers tracked under TD-20 / Feed plan |
| [2026-11-16 `geocoded_cells` audit](2026-11-16-ios-geocoded-cells-audit.md) | `carodo-ios` | TD-2 row 1, TD-36, TD-6 | Phase 1 built (carodo-ios dd58a24); phase 2 (OSM) not started; TD-6 closed 2026-11-25 |
| [2026-11-16 location and background audit](2026-11-16-ios-location-runtime-audit.md) | `carodo-ios` | 4 findings, 2 ideas | Written; waiting for the owner's review |
| [2026-11-18 app composition audit](2026-11-18-ios-app-composition-audit.md) | `carodo-ios` | 4 findings, 1 idea | D1–D4 approved; steps 1–3 done, step 4 (F3, F4) not started |
| [2026-11-19 Auto Mode wake / battery audit](2026-11-19-ios-auto-mode-battery-audit.md) | `carodo-ios` | 5 findings, 3 ideas + §6 hybrid balance | F1 done; §6 Shortcuts + OwnTracks-light recommended (D3/D6); F2–F5 open |
| [2026-11-20 full source audit](2026-11-20-carodo-full-source-audit.md) | `carodo-ios`, `carodo-app` | 1 High, 20 Medium, 59 Low | Groups 1–5 mostly fixed; remaining open items in [ledger](2026-12-03-audit-ledger-reconcile.md) |
| [2026-11-24 iOS delta audit](2026-11-24-ios-delta-audit.md) | `carodo-ios` | A1–A22, B, C, D | Groups 1–7 done (2026-11-24); leftovers as TD-98…; see [ledger](2026-12-03-audit-ledger-reconcile.md) |
| [2026-11-24 Journey Detail composition](2026-11-24-ios-journey-detail-audit.md) | `carodo-ios` | 7 findings + god-split spike | 001–008 **Option A closed** (2026-11-25) — plans in `plans/journey-detail-composition-2026-11-24/` |
| [2026-11-24 Hard Cornering GPS trial](2026-11-24-ios-hard-cornering-gps-audit.md) | `carodo-ios` | GPS lateral rejected for product | Feeds Journey Analytics Foundation; no GPS-only cornering UI |
| [2026-11-24 Journey Analytics Foundation](2026-11-24-ios-journey-analytics-foundation-audit.md) | `carodo-ios` | Schema, consumers, pipelines | **COMPLETE** (2026-11-25): built + Targeted Refinement verified; Phase 3 deferred; PV-50 + TD-104 closed; TD-105 Accepted |
| [2026-11-25 Journey Analytics independent review](2026-11-25-ios-journey-analytics-independent-review.md) | `carodo-ios` | F1–F13 | **Closed** (2026-11-25): S1–S3 shipped; PV-50 closed; TD-105 Accepted |
| [2026-11-25 Feed API wire + naming](2026-11-25-feed-api-wire-and-naming.md) | `carodo-ios`, `carodo-app` | Wire JSON for App Review; REST/path/field naming | **Decided** (2026-11-25): keep publish shape; N1 done (`/v1/me/account`, `/v1/me/export`); N2–N5 keep |
| [2026-12-03 audit ledger reconcile](2026-12-03-audit-ledger-reconcile.md) | `carodo-ios` | Status of open findings at HEAD | Ledger only — no new findings |
| [2026-12-03 iOS delta audit](2026-12-03-ios-delta-audit.md) | `carodo-ios` | Places, Integrations, trip_figures since 2026-11-25 | Re-checked at `a19b7a36`: A3–A5 fixed; A1/A2 → TD-114; A6 Accepted (TD-116); B1 deferred TD-115 |
| [2026-11-07 backend source audit](../plans/backend-source-audit.md) | `carodo-app` | 6 | Open (still in `plans/`) |
