# Audit 2026-11-20 — group 4: account secrets, a sent batch, drive dates

Status: **done** 2026-11-20 (owner: G4-1a yes, G4-1b yes, G4-3a as proposed). G4-1 carodo-ios
`db1e208` (+ `35c788b`, the project regenerated for its test files); G4-2 `fc59082`; G4-3 `d5566b2`.
Open: PV-44 (the reboot check). Notes from the work:
- G4-1: the Feed and Profile already had an "unknown" standing (`FeedProfile.unknown`, a failed
  `identity()` keeps the last answer), so the fix stayed in Core/Identity and Core/Networking: a
  new `NetworkError.keychainUnavailable`, `hasAccount()` throws, a claim is refused before it is
  sent while a secret is held or unreadable. `markAttested` keeps its `try?` (a failed write only
  re-attests next launch). Tested through fakes (`MemoryAccountSecrets`, `CountingAttestKey`, now in
  `CarodoTests/Support`); `KeychainItem` stays concrete, so `DeviceAttestKey` itself has no
  failing-Keychain test (it needs DCAppAttestService anyway).
- G4-2: `CloudSyncService.markSaved` (reachable without CloudKit); `sent` hands back its retries in a
  `defer`, so a later throw in the event no longer drops them either.
- G4-3: `DisplayFormat.day(_:timeZone:style:)` replaced `PassportHighlightsSection.date`/`compactDate`
  too. `latestDay` is a day key of the Day calendar (device zone, the journal's bucketing): it is now
  named in that calendar (`DayCalendar.style`), not re-bucketed. Not a drive's date, left as is:
  `GarageView.enteredLine` (an odometer reading's day), milestone `earnedAt`, the Passport header's
  "since". Screenshots (Passport stamps, Garage card; Light, Dark, xxxLarge, Vietnamese) in the
  session's scratchpad; the visited-places chip and Day's "quiet today" shortcut are not reachable on
  the sample data (no named places; drives today), so they were checked by tests only.
Source: the [2026-11-20 full source audit](../audits/2026-11-20-carodo-full-source-audit.md), DAT-6,
DAT-9 and XC-1. All three were re-checked against carodo-ios `39eaa01` on 2026-11-20 and still
hold. Groups 1–3: [group 3](audit-2026-11-20-group-3.md).

Take them in this order, one commit each: **G4-1** (an account can be lost), **G4-2**, **G4-3**.
For each: re-read the code (another session may have moved it), the brief below, wait for the
owner's answer to its decisions, then code. The rules: `carodo-ios/AGENTS.md` (the five audit
mistakes under Self-review apply here: "unknown is not zero", "an answer after an await").

## G4-1 · DAT-6 — a Keychain read that fails reads as "no account"

```text
Outcome: a Keychain read that fails (not "not found") is never taken for "no account" or "no key":
  the app shows the Feed as unavailable, never offers Claim, never writes over the stored secret
  and never makes a new App Attest key.
User story: as a member whose iPhone was locked when Carodo woke (or whose Keychain hiccuped), I
  keep my account and my username; nothing asks me to claim a name again.
Existing behaviour (files read):
  - Core/Identity/AccountSecrets.swift `text(_:)`: `(try? item.read())` folds any Keychain error
    (errSecInteractionNotAllowed before first unlock, an I/O error) into nil, so
    `accountSecret()` is nil and `APIClient.hasAccount()` (Core/Networking/APIClient.swift:93)
    says guest; `readerRole` (:134) answers `.guest`. A claim made then calls
    `save(accountSecret:)`, and `KeychainItem.write` (Core/Identity/Keychain.swift:38) updates
    the existing item: the old secret, so the account and its username, is gone for good (the
    secret is the only credential, ADR 0008: no sign-in, no recovery).
  - Core/Identity/AppAttestKey.swift `load()` (:92): `try? item.read()` → nil → a new key is made
    and saved over the old id; every token bound to the old key fails afterwards (and the
    account's per-key claim count, carodo-app `31a149a`, restarts on a new key). `save(_:)` also
    swallows a failed write (`try? item.write`), so a key made can be lost: next launch makes
    another.
  - The item is `kSecAttrAccessibleAfterFirstUnlock` (synchronized, the account secret) or
    `...AfterFirstUnlockThisDeviceOnly`: a background launch before the first unlock after a
    reboot (Auto Mode, a geofence) is the likely real trigger.
Owner decisions needed:
  G4-1a: while the secret cannot be read, the Feed shows its "cannot load" state (as offline) and
    Profile/Claim are not offered. Recommended: yes.
  G4-1b: an App Attest key that cannot be read is retried at the next request, never replaced;
    a key that cannot be saved is not used (the request fails, retried later). Recommended: yes.
Spec (Ready?) and mockups: docs/sync.md "Accounts" and "App Attest"; no new screen (the Feed's
  existing failed state).
Acceptance criteria:
  - `AccountSecretStore` reads throw (or return a three-way result: present, absent, unreadable);
    "absent" only for errSecItemNotFound.
  - `hasAccount()`/`readerRole` distinguish unknown from guest; nothing that claims, saves a secret
    or mints a key runs while unknown.
  - `DeviceAttestKey.load` throws on a read failure instead of making a key; `save` throws.
  - Tests with a fake Keychain that fails: no claim offered, no write over the secret, no new key;
    then the read succeeds and everything is as before.
Non-goals: Sign in with Apple or any recovery path; changing Keychain accessibility classes.
Relevant files/docs: Core/Identity/{AccountSecrets,AppAttestKey,Keychain}.swift,
  Core/Networking/APIClient.swift, the Feed/Profile view models that read `hasAccount`
  (search `hasAccount(`, `readerRole`), docs/sync.md (Accounts, App Attest).
Constraints: Keychain keys and item names never change (iOS invariant 8); no new dependency.
Validation commands/device checks: task lint, task warnings, task test. Device check: reboot the
  iPhone, let Auto Mode wake Carodo before unlocking, then unlock: still the same username.
Allowed scope: Core/Identity, Core/Networking/APIClient, the callers of `hasAccount`, their tests,
  docs/sync.md.
Do not: delete or rewrite a Keychain item on a read failure; log the secret or the key id.
```

## G4-2 · DAT-9 — a sent batch whose bookkeeping fails waits until the next start

```text
Outcome: when iCloud saved records but marking them sent fails, their changes go back to the
  engine at once, so the rows do not wait for the next launch and send a conflict round trip.
User story: none visible; backup stays current after a rare database write failure.
Existing behaviour (files read): Core/Sync/CloudSyncService.swift `sent(_:engine:)`: iCloud saved
  the records and the engine dropped their pending changes; if `CloudPayload.decode` of one saved
  record or `store.markSent` throws, `handle` catches it, no row clears `ck_pending` and no change
  is re-added; the pending observation does not fire (the id set did not change). The rows wait
  for the next `start()`, and their old `ck_metadata` makes that send a conflict.
  `sentRevisions` (TD-80, a3966bd) keeps each record's built revision in memory.
Owner decisions needed: none (a fix inside the sync engine's bookkeeping).
Acceptance criteria:
  - On a failure in `sent`, every saved record's `.saveRecord` is handed back to the engine
    (`outgoing` answers nil once nothing is left, so a retry of a sent row costs one read).
  - One saved record that fails to decode does not stop the others from being marked.
  - A test: `markSent` failing (a dropped table, as testAFetchThatFailsToApplyIsFetchedAgain does)
    hands the changes back; reachable without CloudKit like `applyFetched`.
Non-goals: changing conflict rules or the revision check.
Relevant files/docs: Core/Sync/CloudSyncService.swift, Core/Persistence/GRDBCloudSyncStore.swift
  (`markSent`), CarodoTests/Core/Sync/CloudSyncServiceTests.swift, docs/sync.md (Push, Errors).
Constraints: no schema change; no `await` inside a loop that can be one transaction (markSent is
  one already).
Validation commands/device checks: task lint, task warnings, task test. No device check.
Allowed scope: the files above.
Do not: drop a change the engine handed over; retry in a loop inside the same event.
```

## G4-3 · XC-1 (rest) — drive dates shown in the phone's zone

```text
Outcome: every date that is a drive's (its day, its last drive) reads in the zone the drive was
  recorded in (P3, docs/data-model.md#time), as the clock times already do.
User story: after a drive in Bali, back home in Hanoi, the Garage, Passport and Day screens name
  the day the drive was lived on, not a day off by one near midnight.
Existing behaviour (files read): device-zone `Date.formatted` on drive dates at
  - Features/Garage/Views/GarageView.swift:375 (`lastUsedLine`, last drive) and :450 (a day);
  - Features/Passport/Views/PassportExplorationSection.swift:341, :365 (a place's last visit);
  - Features/Passport/Views/PassportStampRow.swift:70–72 (a stamp's date);
  - Features/Journeys/Views/Day/JourneyDayView.swift:192 (`latestDay`).
  The photo tile (the original XC-1) is fixed (group 1). `DisplayFormat.day(_:timeZone:)`
  (Core/Formatting/DisplayFormat.swift:142) formats with a wide weekday; these sites use shorter
  styles ("29 Dec", "Sun 29 Dec", "29/12"), so the helper needs a style parameter, not a copy.
  `trips.time_zone` holds each drive's zone (NULL = current zone).
Owner decisions needed:
  G4-3a: per site, is it a drive's date? Proposed: Garage last drive — yes (the drive's zone);
    Passport place last visit — yes (the visit's drive); stamp date — yes (the drive that earned
    it); Day `latestDay` — check first whether it is already a day key built in the drives' zone
    (then format it in that zone, never re-bucket). Recommended: as proposed.
Spec (Ready?) and mockups: docs/data-model.md#time; no new string.
Acceptance criteria:
  - The summaries these screens read carry the drive's zone next to the date (from
    `trips.time_zone`), read in the same query, no extra pass over the journal.
  - One helper formats a drive's date in its zone with the style a site needs
    (`DisplayFormat.day(_:timeZone:style:)` or a sibling); no `Date.formatted` on a drive's date
    remains in Features/.
  - Tests: a drive at 23:30 in Asia/Makassar read on a device in Asia/Ho_Chi_Minh shows its own
    day on each surface's formatter.
Non-goals: showing a zone label; changing how days are bucketed in Journeys.
Relevant files/docs: the four views above, their view models and repository reads (search the
  date's source: `lastDriveAt`, `lastVisit`, stamp unlock date, `latestDay`),
  Core/Formatting/DisplayFormat.swift, docs/data-model.md#time.
Constraints: P3 (convert only at presentation); P9 does not apply (the person's own data).
Validation commands/device checks: task lint, task warnings, task test; screenshots of the three
  screens (Light, Dark, xxxLarge, Vietnamese) on the sample data, since it shows on screen.
Allowed scope: the files above and the queries that feed them.
Do not: re-bucket a day already computed in the drive's zone; add a column (time_zone exists).
```

## After the group

Report per `AGENT_WORKFLOW.md` (Agent completion report); mark each item done here and in the
audit's State line; what stays open goes to `plans/technical-debt.md`. Device checks: G4-1 (the
reboot check).
