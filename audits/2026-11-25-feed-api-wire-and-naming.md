# Audit: Feed API wire bodies and REST / naming

**Date:** 2026-11-25  
**Repos:** `carodo-ios`, `carodo-app`  
**Scope:** What the iOS app actually encodes for Feed-related calls (App Review evidence), plus
whether paths and JSON field names should change for REST clarity or brevity before TestFlight.  
**Sources (code wins):** `Carodo/Core/Networking/{Endpoints,FeedAPI,APIClient}.swift`,
`Carodo/Core/Domain/Feed/FeedPublication.swift`, `docs/api/carodo-api.yaml` (0.30.x),
`carodo-app` `services/drives/{input,publish}.ts`, `services/shared/coarse-time.ts`.  
**Product docs (shipped evidence, no handbook link from the repo):**
`carodo-ios/docs/reviews/feed-wire-bodies.md`.  
**Status:** Owner decisions recorded (2026-11-25): **keep** Feed publish shape and field names;
N2–N5 keep; **N1 done** as option A (`DELETE /v1/me/account`, `GET /v1/me/export`, contract 0.31.0).
Report/block are **built** (0.30.1+); keep `…/report`, `…/block-author`, `/v1/me/blocks`.

**Disposition key:** **Keep** · **Fix before TF (breaking, needs yes)** · **Defer** · **Document only**

---

## 1. Verdict

The Feed write model is already the right privacy shape for App Review: one coarse `endedAt`, no
start/Departure/Arrival, no coordinates, SI unit suffixes, camelCase throughout. Renaming fields
or paths now costs a coordinated iOS + api break for almost no reviewer or developer gain.

Report and block ship on nested action paths under the Feed item (Guideline 1.2). They are
RPC-flavoured by design so the client never learns an author id — that constraint outweighs a
purer `POST /v1/me/blocks` shape. Do not rename them before TestFlight.

---

## 2. Wire bodies as the app encodes them today

Encoder: `JSONEncoder.carodoAPI` — RFC 3339 UTC, keys sorted. Auth tokens and
`Carodo-App-Assertion` are headers, not JSON.

### 2.1 Publish (the body App Review cares about)

```http
PUT /v1/feed/drives/{tripId}
```

```json
{
  "distanceM": 9000,
  "elapsedDurationS": 1080,
  "endedAt": "2026-11-06T21:30:00Z",
  "localDate": "2026-11-07",
  "localStartHour": 4,
  "movingDurationS": 1020,
  "partOfDay": "early_morning",
  "revision": 4,
  "shape": {
    "points": [[0.02, 0.48], [0.15, 0.51], [0.31, 0.47], [0.48, 0.52],
               [0.62, 0.49], [0.78, 0.53], [0.91, 0.50], [0.98, 0.51]],
    "version": 1
  },
  "vehicle": { "make": "Kia", "model": "K3" },
  "weather": "unknown"
}
```

Exact key set (`FeedAPITests`): `revision`, `endedAt`, `localDate`, `localStartHour`, `partOfDay`,
`distanceM`, `movingDurationS`, `elapsedDurationS`, `vehicle`, `weather`, `shape`.

| Never on the wire | Why |
|---|---|
| `startedAt`, Departure, Arrival | P9 / ADR 0007 — only `endedAt`, already quarter-floored on device |
| lat/lon, route, place, province | ADR 0007 — shape is unit-box only |
| speed | ADR 0007 |
| device / installation id | ADR 0009 — App Attest |

`weather` is always `"unknown"` in Feed v1 (owner, 2026-11-25 / TestFlight readiness D4).

### 2.2 Other Feed-related requests

| Method | Path | Body |
|---|---|---|
| `DELETE` | `/v1/feed/drives/{tripId}?revision=` | none |
| `DELETE` | `/v1/me/feed/drives?endedBefore=` | none (bound ceil’d to a quarter UTC) |
| `PUT` | `/v1/me/sharing` | `{"sharing","displayAs","showVehicle"}` |
| `PUT` | `/v1/feed/items/{itemId}/reaction` | `{"reaction":"fire"}` |
| `DELETE` | same reaction path | none |
| `POST` | `/v1/feed/items/{itemId}/report` | `{"reason","note?"}` — guests + members (§2.3) |
| `POST` | `/v1/feed/items/{itemId}/block-author` | none — members only (§2.3) |
| `GET` | `/v1/me/blocks` | none → `{"count":n}` |
| `DELETE` | `/v1/me/blocks` | none (unblock all) |
| `POST` | `/v1/accounts` | `{"username","deviceCheckToken"}` (+ optional sharing) |
| `PUT` | `/v1/me/profile` | `{"username"}` |
| `GET` | `/v1/feed`, `/v1/feed/stats`, `/v1/me/sharing`, `/v1/me/profile` | none |

Auth plumbing (no drive data): `POST /v1/auth/{challenge,guest,session,refresh}`.

### 2.3 Report and block (built, 2026-11-25)

No author id ever leaves the server. The client names the **Feed item** it saw; the server maps
that to the author for block / report bookkeeping.

**Report** (guest or member; App Attest key counts once per item; 3 distinct keys hide the item
for everyone until operator review — `task reports`):

```http
POST /v1/feed/items/{itemId}/report
Authorization: Bearer <guest_or_access_token>
Carodo-App-Assertion: …
Content-Type: application/json
```

```json
{
  "note": "Vehicle name is a slur",
  "reason": "offensive_vehicle"
}
```

`reason` one of: `offensive_name`, `offensive_vehicle`, `spam`, `impersonation`, `other`.  
`note` optional, ≤ 500 characters (or `null`). Answer **204**.

**Block author** (members only; empty body — item id is enough):

```http
POST /v1/feed/items/{itemId}/block-author
Authorization: Bearer <access_token>
Carodo-App-Assertion: …
```

Answer **204**.

**Blocked count / unblock all:**

```http
GET /v1/me/blocks
→ { "count": 2 }

DELETE /v1/me/blocks
→ 204
```

---

## 3. Endpoint catalogue (community / Feed surface)

| Method | Path | Role | REST note | Disposition |
|---|---|---|---|---|
| `POST` | `/v1/auth/challenge` | issue challenge | RPC-ish; fine for attest | **Keep** |
| `POST` | `/v1/auth/guest` | guest token | same | **Keep** |
| `POST` | `/v1/auth/session` | open session | same | **Keep** |
| `POST` | `/v1/auth/refresh` | rotate tokens | same | **Keep** |
| `POST` | `/v1/accounts` | claim username | collection create | **Keep** |
| `DELETE` | `/v1/me/account` | delete own account | under `/v1/me` with profile/sharing | **Keep** (N1 option A, 0.31.0) |
| `GET`/`PUT` | `/v1/me/profile` | self profile | `/me` is clear | **Keep** |
| `GET` | `/v1/usernames/{username}` | availability | noun collection | **Keep** |
| `GET`/`PUT` | `/v1/me/sharing` | Feed opt-in | resource, not verb | **Keep** |
| `GET` | `/v1/feed` | page | collection | **Keep** |
| `GET` | `/v1/feed/stats` | community numbers | sub-resource | **Keep** |
| `PUT`/`DELETE` | `/v1/feed/drives/{tripId}` | publish / hide | upsert by client id | **Keep** |
| `DELETE` | `/v1/me/feed/drives?endedBefore=` | erase published | bulk on “mine” | **Keep** |
| `PUT`/`DELETE` | `/v1/feed/items/{itemId}/reaction` | one reaction | nested resource | **Keep** |
| `POST` | `/v1/feed/items/{itemId}/report` | report row | action verb | **Keep** (Guideline 1.2; built) |
| `POST` | `/v1/feed/items/{itemId}/block-author` | block author | action verb | **Keep** as shipped (N2) |
| `GET`/`DELETE` | `/v1/me/blocks` | count / unblock all | **Keep** | |

Shares, backups, badges, web-sessions exist in the contract but are outside this Feed wire review.

---

## 4. Payload / schema naming

### 4.1 Conventions already chosen (do not “REST-wash”)

| Convention | Example | vs Strava-like | Disposition |
|---|---|---|---|
| camelCase JSON | `endedAt`, `localDate` | Strava often `start_date` | **Keep** — whole Carodo API |
| Unit in the name (P3) | `distanceM`, `durationS`, `elapsedDurationS` | Strava `distance`, `elapsed_time` | **Keep** — SI at rest |
| Instant suffix `At` | `endedAt` | — | **Keep** |
| Enum snake_case values | `early_morning`, `heavy_rain` | common | **Keep** |
| No exact start stored or sent | — | Strava returns exact `start_date` | **Keep** — privacy, not a gap |

Deriving and **storing** a server `start_at` from `endedAt − elapsedDurationS` would violate P9
(minute-grain reconstruction). Do not add it.

### 4.2 Field-by-field (`DriveInput`)

| Field | Short? Clear? | Change? |
|---|---|---|
| `revision` | yes | **Keep** |
| `endedAt` | yes — only drive instant | **Keep** (do not rename to `end` / `ended`) |
| `localDate` | yes | **Keep** |
| `localStartHour` | a bit long; unambiguous | **Keep** — hour only on purpose |
| `partOfDay` | yes | **Keep** |
| `distanceM` | yes | **Keep** |
| `movingDurationS` / `elapsedDurationS` | long but parallel | **Keep** — do not collapse to Strava’s `moving_time` |
| `vehicle` | yes | **Keep** |
| `weather` | yes | **Keep** (v1 always `unknown`) |
| `shape` | yes | **Keep** |

### 4.3 Read model vs write model

| Write (`DriveInput`) | Read (`FeedDrive`) | Note |
|---|---|---|
| `elapsedDurationS` + `movingDurationS` | `durationS` | One display duration — **Document only**, not a bug |
| `endedAt` | `ago` | Relative label, quarter-aligned — intentional (P9) |
| `localStartHour` | (not per drive) | Only for busiest-hour stats — **Keep** |

### 4.4 Sharing / identity

| Field | Disposition |
|---|---|
| `sharing`, `displayAs`, `showVehicle` | **Keep** — short enough |
| `username`, `deviceCheckToken` | **Keep** |
| `accessToken` / `refreshToken` / `expiresIn` | **Keep** |

---

## 5. Owner decisions (2026-11-25)

| # | Change considered | Decision |
|---|---|---|
| N1 | `DELETE /v1/account` (+ export) under `/v1/me` | **Done** (2026-11-25, option A): `DELETE /v1/me/account`, `GET /v1/me/export`; claim stays `POST /v1/accounts` (contract 0.31.0) |
| N2 | Rename `…/block-author` to a noun collection | **Keep** shipped path (report/block already built via item id; no author id on the wire) |
| N3 | Shorten `elapsedDurationS` → `elapsedS` (and peers) | **Keep** current names |
| N4 | Server-stored `startAt` | **Keep** absent (P9) |
| N5 | Client-only `ago` | **Keep** server `ago` |

No contract rename from this audit.

---

## 6. How to re-prove for App Review

1. Unit: `FeedPublicationTests` / `FeedAPITests` encode JSON; assert no `startedAt`, no route coords.
2. Device: Proxyman / Charles on `PUT …/v1/feed/drives/{uuid}` with sharing on; optionally
   `POST …/report` and `…/block-author`.
3. Shipped copy in the iOS repo: `carodo-ios/docs/reviews/feed-wire-bodies.md` (same examples; the
   repo must not link here).

---

## 7. Out of scope

- Production deploy / DNS for `api.carodo.app`.
- Operator SLA for reading reports within 24 hours (copy promise; `task reports`).
- Share-link and backup ciphertext payloads.
