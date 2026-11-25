# Audits

Source audits of the repositories and what each one taught us. An audit file records the cases it
found, how each was fixed (with the commit) and the pattern behind it, so the same mistake is
caught in review instead of found again in the next audit.

- One file per audit: `YYYY-MM-DD-<repo>-source-audit.md`.
- Each case: what went wrong, why it slipped through, the fix and its commit, the test that now
  guards it, and the rule that avoids it next time.
- A rule that binds the code (not just this audit) also lands in the repository's `AGENTS.md` or
  `docs/`; the audit links to it, never the other way round.

| Audit | Repo | Cases | State |
|---|---|---|---|
| [2026-11-07 iOS source audit](2026-11-07-ios-source-audit.md) | `carodo-ios` | 7 | All fixed and committed; device checks pending |
| [2026-11-16 `geocoded_cells` audit](2026-11-16-ios-geocoded-cells-audit.md) | `carodo-ios` | TD-2 row 1, TD-36, TD-6 | Phase 1 built (carodo-ios dd58a24); phase 2 (OSM) not started |
| [2026-11-16 location and background audit](2026-11-16-ios-location-runtime-audit.md) | `carodo-ios` | 4 findings, 2 ideas | Written; waiting for the owner's review |
| [2026-11-18 app composition audit](2026-11-18-ios-app-composition-audit.md) | `carodo-ios` | 4 findings, 1 idea | D1–D4 approved; steps 1–3 done, step 4 (F3, F4) not started |
| [2026-11-19 Auto Mode wake / battery audit](2026-11-19-ios-auto-mode-battery-audit.md) | `carodo-ios` | 5 findings, 3 ideas + §6 hybrid balance | F1 done; §6 Shortcuts + OwnTracks-light recommended (D3/D6); F2–F5 open |
| [2026-11-20 full source audit](2026-11-20-carodo-full-source-audit.md) | `carodo-ios`, `carodo-app` | 1 High, 20 Medium, 59 Low | Groups 1 and 2 fixed (carodo-ios 5aae671, 8f4fef9); the rest open |
| [2026-11-24 Journey Detail composition](2026-11-24-ios-journey-detail-audit.md) | `carodo-ios` | 7 findings + god-split spike | 001–008 **Option A closed** (2026-11-25) — plans in `plans/journey-detail-composition-2026-11-24/` |
| [2026-11-24 Hard Cornering GPS trial](2026-11-24-ios-hard-cornering-gps-audit.md) | `carodo-ios` | GPS lateral rejected for product | Feeds Journey Analytics Foundation; no GPS-only cornering UI |
| [2026-11-24 Journey Analytics Foundation](2026-11-24-ios-journey-analytics-foundation-audit.md) | `carodo-ios` | Schema, consumers, pipelines | **COMPLETE** (2026-11-25): built + Targeted Refinement verified; Phase 3 deferred; PV-50 + TD-104 remain gates/debt — [`plans/journey-analytics-foundation.md`](../plans/journey-analytics-foundation.md) |
| [2026-11-25 Feed API wire + naming](2026-11-25-feed-api-wire-and-naming.md) | `carodo-ios`, `carodo-app` | Wire JSON for App Review; REST/path/field naming | **Decided** (2026-11-25): keep publish shape; N1 done (`/v1/me/account`, `/v1/me/export`); N2–N5 keep |
| [2026-11-07 backend source audit](../plans/backend-source-audit.md) | `carodo-app` | 6 | Open (still in `plans/`) |
