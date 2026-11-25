# TestFlight readiness — audit and plan (2026-11-25)

Status: **audit done, decisions taken (owner, 2026-11-25); T0–T4 done (carodo-ios `f4441ed`, `2101825`, `4f5ede3`, `6263e53`, `d847d55`; carodo-app `daf08a0`); T5, T6 next (owner: ASC).** Replaces the open
"Release scope" rows of [ios.md](ios.md) and steps 5–10 of [master-plan.md](master-plan.md) as the
one list between today and the first TestFlight build.

## Owner's decisions (2026-11-25)

| # | Question | Decision |
|---|---|---|
| D1 | Feed in v1 | **Yes.** What leaves the phone tells nothing of where (ADR 0007): no route, place or speed; times to the quarter hour, distance to 100 m, the shape from recorded fixes only, ends trimmed |
| D2 | Widget | **(b)** a Start Drive shortcut that claims no state (`widgetURL` → `carodo://trip/start`); no App Group, no new entitlement |
| D3 | Report and block (TD-8) | **Build now**, before any external tester: a flag beside the row's time on the Feed, balanced with it |
| D4 | Weather on the Feed | **Hidden in v1.** The owner is not sure the rain label is right; Journey Detail's weather is reviewed too (new debt row) |
| D5 | Export compliance | `ITSAppUsesNonExemptEncryption = false`: every cipher is the system's (below) |
| D6 | Backend | Staging deployed and reviewed first, then `api.carodo.app` |

## Audit findings

**Feed payload (checked in code).** `DriveInput` carries revision, quarter-hour `endedAt`, local
day and start hour, part of day, distance (100 m), moving and elapsed time (minutes), make and
model, weather, shape. `FeedPublisher` builds the shape from `JourneyRepository.points(for:)`, the
recorded fixes, never from a gap Apple routed. No province is sent (`DriveArea` is not in the
contract). Full wire examples + REST/naming audit (recommend keep names before TF):
[`audits/2026-11-25-feed-api-wire-and-naming.md`](../audits/2026-11-25-feed-api-wire-and-naming.md);
shipped copy also in `carodo-ios/docs/reviews/feed-wire-bodies.md`.

**Blocking for any TestFlight build**

1. `api.carodo.app` does not resolve (2026-11-25). Every Release build calls production
   (`Configuration.apiBaseURL`), so the Feed fails on TestFlight until it is deployed. The backend
   must accept **production** App Attest keys: a TestFlight build attests in production whatever
   `Carodo.entitlements` says.
2. No release tooling: no archive/upload task, the build number is a fixed `1`.
3. App Store Connect: no API key in `asc` yet, no app record checked, CloudKit schema not deployed
   to Production.

**Blocking for external testers and the App Store**

4. Report and block (TD-8, Guideline 1.2): **built** on both sides (contract 0.30.1):
   `POST /v1/feed/items/{itemId}/report`, `…/block-author`, `GET`/`DELETE /v1/me/blocks`. Still
   needed: someone reads reports within the 24 hours the copy promises (`task reports`). Wire
   examples: [`audits/2026-11-25-feed-api-wire-and-naming.md`](../audits/2026-11-25-feed-api-wire-and-naming.md) §2.3.
5. The Feed shows weather labels without Apple Weather's attribution (`docs/specs/feed.md`,
   2026-11-20), against ADR 0021 ("Apple Weather's mark and legal link show wherever weather
   does"). Resolved by D4.
6. The widget always says "Ready to drive" (Guideline 2.3). Resolved by D2.
7. `carodo.app/support` answers 404; App Store Connect requires a Support URL. `/privacy` and
   `/terms` answer 200 (content not reviewed here).

**TD-2 (Apple Maps data): mostly done.** Addresses 7 days at most outside the database; POIs by
identifier only; snapshots in Caches; the share card draws recorded fixes and keeps the Apple
logo. Provinces now come from the bundled OpenStreetMap layer (`BoundaryIndex`), so rows 4–5 and
question 5 of [apple-maps-data-review.md](apple-maps-data-review.md) no longer involve Apple data;
the narrative's region comes from the same layer. Left: (a) the Journeys list's ward-name titles
shown with a map (§2.4), checked on a screenshot; (b) the share card's ward names at the ends
(TD-26), proposed: removed in v1; (c) O1, the agreement accepted in the account matches the text
read (owner); (d) the questions in [apple-questions.md](apple-questions.md) sent (owner); then an
ADR "Map Data in Carodo" and TD-2 closed. Apple's answers are not awaited.

**Encryption (D5).** Every cipher is Apple's: the `.carodo` file's password encryption is AES-GCM
(CryptoKit) with a PBKDF2 key (CommonCrypto); App Attest is `DCAppAttestService` plus SHA-256; HTTPS
is `URLSession`. The encrypted server backup (ADR 0011) is not built; when it is, it uses CryptoKit
too, which keeps the answer. Apple's questionnaire: no proprietary algorithm, no standard algorithm
"instead of, or in addition to" the operating system's, so exempt.

**App Privacy label, with the Feed:** User ID (the username) and drive summaries (other usage
data), linked to the person, not used for tracking. Checked against `docs/privacy.md` in T6.

## Slices

| # | Slice | Repo | Notes |
|---|---|---|---|
| T0 | Release config: `ITSAppUsesNonExemptEncryption = false`; build number from `git rev-list --count HEAD`; `task archive` + `task testflight` (asc `xcode`/`builds upload`) | carodo-ios | Done `f4441ed`; not yet run against App Store Connect (needs the API key) |
| T1 | Widget → Start Drive shortcut (D2): title, one action, no state; gallery copy EN/VI; spec | carodo-ios | Done `2101825`; a tap starts a drive (simulator) |
| T2 | Weather off the Feed (D4): no chips; publish `weather: unknown` (allowed by the contract, no change); `feed.md`, ADR 0021 updated; a debt row for Journey Detail's weather accuracy | carodo-ios | Done `4f5ede3`; TD-107 |
| T3 | Report and block (D3, community-access S4): backend endpoints and tables, a notification for the operator; iOS: a small `flag` beside the time, on others' rows only (owner chose, 2026-11-25), opening Report… / Block, the report sheet, local hide, Blocked drivers + Unblock all; copy EN/VI | carodo-app, carodo-ios | Done: carodo-app `daf08a0` (endpoints, `reports`/`blocks` in the baseline, `task reports`), carodo-ios `6263e53` (flag, sheet, Blocked drivers); staging D1 needs `task db:reset:staging` (owner). Left: vehicle names unfiltered (TD-8); email notice (b, then a) |
| T4 | TD-2 close: (a) screenshot check, (b) ward names off the share card, ADR "Map Data in Carodo" | carodo-ios, handbook | Done: carodo-ios `d847d55` (ADR 0022). Owner chose to keep Apple's names in lists and ask Apple (A6, A7); the share card's ends stay (over its own Apple map). Left to the owner: O1, sending the questions |
| T5 | Backend: staging review and deploy, then production (D1, R2, custom domain, production App Attest) | carodo-app | D6 |
| T6 | App Store Connect (owner + asc): API key; bundle ids and capabilities (iCloud, Push, App Attest, WeatherKit); app record; CloudKit deploy to Production; Support page; privacy label; Privacy Report from the archive; internal group, then external with Beta App Review notes | owner, asc | |

Order: T0–T2 (small), T3 (largest, backend first), T4; T5 and T6 run beside them. First upload:
internal testers once T0, T5 and T6 are done; external testers after T1–T4.
