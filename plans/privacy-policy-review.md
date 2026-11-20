# Privacy policy review: checklist

Status: **open** (review 2026-11-18). The privacy policy on carodo.app/privacy
(`carodo-app/apps/web/src/pages/privacy-content.ts`) was read against the backend code and
`carodo-ios/docs/privacy.md`. It is enough for App Review today; the items below make it say exactly
what the code does, and cover the law. This is a technical record, not a legal opinion.

## Done (2026-11-18)

- [x] `carodo-ios/docs/privacy.md`: share links removed (none exist today): Defaults, the "What
  leaves the device" table, account deletion. They return when share links are built.
- [x] Policy Feed time: kept as "a coarse time of day" until device-side hour rounding ships
  (do not publish the rounded-hour sentence early).
- [x] Policy section 4: Apple App Attest (key id, public key, sessions).
- [x] Policy section 8: split into "On your iPhone" and "On our servers" (username hash 90 days;
  sessions/keys until expiry or prune; email support with username). Dropped the vague "law where
  you live" line until rights are listed properly.

## Hour rounding before sending (owner's decision, 2026-11-18)

Today the device sends exact `started_at`/`ended_at`; the server keeps them (`drives`,
`feed_items.last_ended_at`) and uses them to order a day's drives, for statistics windows and for
"2h ago". The owner chose to round on the device. The live policy stays on "coarse time of day"
until this ships; then update the Feed sentence to match.

- [ ] Contract: `carodo-ios/docs/api/carodo-api.yaml` (publish body: times to the hour, or
  `local_date` + start hour only), `carodo-ios/docs/sync.md`; then the backend's copy (P6, owner's
  approval).
- [ ] iOS publish: round before the outbox writes the body.
- [ ] Backend: schema (`started_at`, `ended_at`, `feed_items.last_ended_at`); ordering inside an
  hour (by `trip_id`, or a device-sent sequence), stats windows, `agoBucket`; reject a time finer
  than the hour.
- [ ] Policy + `carodo-ios/docs/privacy.md`: Feed sentence and the Feed table / Collected data
  list say the rounded-hour story.
- [ ] ADR 0007 / P9 text: the backend no longer keeps exact Feed times.

## Policy says what the code does not

- [ ] "We do not … infer your location from the connection": Analytics Engine keeps each request's
  `country` and `colo` (`apps/api/src/lib/observability/analytics.ts`). Say it: country of a
  request, for aggregate counts, never tied to an account. Or stop recording `country`.
- [ ] "We do not store IP addresses": true for the database; add that the address is used briefly as
  a rate-limit key on sign-in routes (`apps/api/src/http/rate-limit.ts`), never stored or logged,
  and that Cloudflare processes it as host.
- [ ] Reactions: kept on the server, linked to the account (`reactions` table); the policy does not
  mention them.
- [ ] `carodo-ios/docs/privacy.md` names "the drivers you follow" on the backend; the backend has
  no follows table. Remove the phrase, or confirm where follows live.

## Policy leaves out data that exists

- [x] Apple App Attest: the app asks Apple to attest its key; the server keeps the key id, its
  public key and sessions. One line in section 4 (third parties).
- [x] Retention: section 8 covers username hash 90 days and sessions/keys until expiry or pruning
  (analytics retention still open).
- [ ] The account secret lives in iCloud Keychain and stays there after the app is deleted.
- [ ] Apple Maps: also points of interest for detected places and fuel stations/chargers near the
  person when the fill-up sheet opens (`carodo-ios/docs/privacy.md` table).

## Law (GDPR; Vietnam's personal data law)

Needs the owner's facts, and a final read by someone qualified.

- [ ] Who "we" are: the person or entity responsible for the data, and its country.
- [ ] Rights listed one by one: access, correction, deletion, portability, objection, withdrawing
  consent, complaining to a supervisory authority; how to ask and the reply time (e.g. 30 days).
- [ ] Legal bases: contract (the Feed), consent (location, sharing), legitimate interest (abuse
  limits).
- [ ] International transfer: Cloudflare processes requests worldwide.
- [ ] Location as sensitive personal data under Vietnamese law (check the current text): explicit
  consent and notice wording.
- [ ] Children: 13 is the US floor; consider 16 for the EU, or a plain adult audience.

## In the app and App Store Connect

- [ ] Join the Feed sheet links the Privacy Policy beside the Terms (the moment the person agrees
  to publish).
- [ ] App Privacy label matches the policy: User ID, Other User Content (drive summaries,
  reactions); decide whether the abstract Feed shape counts as location.
- [ ] When share links, the encrypted backend backup (carodo-ios ADR 0011) or export ship: the
  policy, `docs/privacy.md`, the privacy manifest and the label change in the same release.
