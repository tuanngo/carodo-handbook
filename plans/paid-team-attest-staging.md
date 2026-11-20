# Paid team: App Attest on an iPhone against staging

Status: **approved 2026-11-18 (D1–D6 as recommended); iOS steps 1–5 built, uncommitted, waiting for
the device check.** `task lint`, `task warnings`, `task release-check` clean; `task test` 2570 tests
(24 skipped), 0 failures. Resolved settings: Simulator `CARODO_API_URL = http://localhost:8080`,
iPhone `https://api-stg.carodo.app`, both with `CARODO_APPATTEST`. Left: the owner's Apple steps,
the owner's `Local.xcconfig` (step 6), the backend's staging deploy, PV-29 on the iPhone, then D3
(staging's debug proof off). Follows [ios-backend-integration.md](ios-backend-integration.md) and
closes PV-28 and PV-29 when it passes. iCloud sync on the device and WeatherKit are the next slices.

## Status 2026-11-19 09:15 (paused)

Done:
- Apple: the individual enrolment kept Team ID `C2L2MYQLPF`; the Xcode-made App IDs `app.carodo.ios`
  and `app.carodo.ios.widgets` already belong to the paid team (R1 did not happen). `app.carodo.ios`
  has App Attest (not "App Attest Opt-In": undocumented, seen only with macOS CDHashes), iCloud
  with CloudKit and container `iCloud.app.carodo.ios` attached, Push, WeatherKit. Two Apple
  Development certificates were made (harmless). App Store Connect record: not yet.
- Profile: Xcode kept a stale 08:14 profile with an empty container list until it was moved out;
  the 08:35 profile carries the container. `xcodebuild` from the shell reports "No Accounts" and
  cannot refresh profiles: refresh them by a build in Xcode. A device Debug build from the shell
  succeeds.
- `Configs/Local.xcconfig`: `DEVELOPMENT_TEAM = C2L2MYQLPF`, `CARODO_CLOUDKIT_FLAG =`,
  `CARODO_WEATHERKIT_FLAG =`; `CARODO_ENTITLEMENTS =` removed.
- carodo-app: staging D1, R2 and `SECRET_KEY` exist (2026-11-18); `APP_ID` =
  `C2L2MYQLPF.app.carodo.ios` in staging and production, with deploy.md and architecture.md
  (uncommitted, waits for PV-29). Commit `2ff7d6d` fixed a publish test that failed before
  02:00 UTC. Staging NOT deployed (`api-stg.carodo.app` does not resolve).

Paused by the owner: the drive and privacy API is reviewed in its own session before deploying.
Next session: iCloud sync on the device (its own plan). This slice's uncommitted carodo-ios files
stay as they are; the iCloud slice removes `CARODO_CLOUDKIT_FLAG =` from `Local.xcconfig`.
Still open here: deploy staging, WAF rate limit on `/v1/auth/*`, `task pull-db` → `task device`
→ PV-29, then the commits named in step 5.

## Handoff for 2026-11-19

Where it stands: carodo-ios has 8 uncommitted files of this slice (`Carodo/Configuration/Configuration.swift`,
`Carodo/Resources/Carodo.entitlements`, `Configs/Local.xcconfig.example`, `Configs/Shared.xcconfig`,
`docs/operations/setup.md`, `docs/sync.md`, `project.yml`, and the regenerated project);
`docs/privacy.md` and `skills-lock.json` belong to another session, never stage them. Until the
paid Team ID is in `Local.xcconfig`, do not run `task device` (staging is not deployed and a Personal
Team cannot sign App Attest; `CARODO_APPATTEST_FLAG =` in `Local.xcconfig` if a device build is urgent).

In order:
1. Owner: the Apple steps below (Team ID, certificate, App IDs, container, App Store Connect record);
   watch for R1.
2. Owner: `Configs/Local.xcconfig` = the paid `DEVELOPMENT_TEAM`, `CARODO_CLOUDKIT_FLAG =`,
   `CARODO_WEATHERKIT_FLAG =`; the line `CARODO_ENTITLEMENTS =` removed.
3. Backend session (carodo-app): staging D1, R2, `SECRET_KEY` (owner creates them), `APP_ID` with the
   Team ID in `env.staging` and `env.production` (D5), WAF on `/v1/auth/*`, `task deploy:staging`,
   the `curl` check in step 4 of the backend list.
4. `task pull-db`, then `task device`; run the PV-29 checks (acceptance criteria), reading the
   staging log (`task wrangler:staging -- api tail`) for the attestation environment.
5. Pass: commit carodo-ios (`feat(backend): attest on an iphone against staging`, own paths only),
   close PV-28 and PV-29 in technical-debt.md, then D3 on the backend (staging's
   `APP_ATTEST_DEBUG` off). Fail: systematic debugging, nothing committed.
6. Next plan: iCloud sync on the device.

## Brief

```text
Outcome: an Xcode build on the owner's iPhone, signed by the paid team, joins the Feed on
  https://api-stg.carodo.app with a real App Attest key; the Feed no longer reads "can't reach".
User story: as the owner, I claim a username on my iPhone and see the Feed served by the deployed
  staging backend, so the Feed is tested as testers will get it.
Existing behaviour (files read): see Audit.
Owner decisions needed: D1–D6 below.
Spec (Ready?) and mockups: no screen changes; contract 0.28.2-draft unchanged.
Acceptance criteria: see below.
Non-goals: iCloud sync on the device, WeatherKit, a production deploy, TestFlight, a staging
  app variant, report/block, any contract or schema change.
Relevant files/docs: carodo-ios Configs/Shared.xcconfig, Configs/Local.xcconfig.example,
  Carodo/Resources/Carodo.entitlements, Carodo/Configuration/Configuration.swift,
  Carodo/Core/Networking/BackendService.swift, docs/sync.md (App Attest), docs/operations/setup.md
  (Signing, Capabilities); carodo-app apps/api/wrangler.jsonc, docs/operations/deploy.md, ADR 0004.
Constraints: P1 (recording never waits on the server), P6 (entitlement change approved first),
  P7 (only App Attest-backed calls; production never accepts the debug proof).
Validation commands/device checks: task lint, task warnings, task test; task device; PV-29 steps.
Allowed scope: the files above; no Swift behaviour change beyond the URL choice in Configuration.
Do not: commit the Team ID into carodo-ios (it lives in Configs/Local.xcconfig), turn on CloudKit
  or WeatherKit on the device in this slice, deploy production.
```

## 1. Audit: what the code does today

| What | Today | File |
|---|---|---|
| Which server a build calls | Debug: `CarodoAPIURL` from Info.plist, set by `CARODO_API_URL` (`http://localhost:8080` in `Shared.xcconfig`, a LAN address in `Local.xcconfig`). Release: `api-stg.carodo.app` if the bundle id contains "staging", else `api.carodo.app`. No target has a staging bundle id, so every Release build (TestFlight, App Store) calls production | `Configuration.apiBaseURL` |
| Which key attests | `DeviceAttestKey` when compiled with `CARODO_APPATTEST` and the device supports it; else in Debug the `carodo-debug` software key; else none (every call fails "App Attest unavailable") | `BackendService.attestKey()` |
| The App Attest flag | `CARODO_APPATTEST_FLAG =` (empty): no build uses real App Attest | `Configs/Shared.xcconfig` |
| Entitlements | iCloud (CloudKit, `iCloud.app.carodo.ios`), `aps-environment`, WeatherKit. No `com.apple.developer.devicecheck.appattest-environment` | `Carodo/Resources/Carodo.entitlements` |
| This Mac | Personal Team: `CARODO_ENTITLEMENTS =` and `CARODO_CLOUDKIT_FLAG =` empty, so the device build has no entitlements | `Configs/Local.xcconfig` (gitignored) |
| Bundle ids | `app.carodo.ios`, `app.carodo.ios.widgets`, `app.carodo.ios.tests` (contracts) | `project.yml`, `docs/operations/setup.md` |
| Backend environments | Local (debug proof on), staging (`api-stg.carodo.app`; App Attest `development,production`, debug proof on), production (`api.carodo.app`; `production` only, never the debug proof, enforced in `services/attest/policy.ts`). Staging and production `APP_ID` are the placeholder `TEAMID0000.app.carodo.ios` | carodo-app `apps/api/wrangler.jsonc`, ADR 0004 |
| Deployed? | No environment deployed (PV-28 "Nothing deployed") | technical-debt.md PV-28 |

Assumed, not checked: (a) Apple's rule that App Store and TestFlight builds always attest in the
`production` environment whatever the entitlement says, and Xcode builds in `development` (check
Apple's "Establishing your app's integrity" before step 3); (b) that `app.carodo.ios` is free to
register under the paid team (see Owner steps, risk R1).

## 2. Which server each build calls (answer to the owner's question)

Proposed (D1):

| Build | Server | App Attest environment | Key |
|---|---|---|---|
| Debug on the Simulator | local (`task app:dev`), `http://localhost:8080` | none | `carodo-debug` software key |
| Debug on an iPhone (Xcode, `task device`) | **staging**, `https://api-stg.carodo.app` | `development` | `DeviceAttestKey` |
| Release: TestFlight and App Store | **production**, `https://api.carodo.app` | `production` | `DeviceAttestKey` |

Why TestFlight goes to production: TestFlight and the App Store ship **the same binary** (a build
is promoted, never rebuilt), so a TestFlight build cannot call staging without a second app (a
staging bundle id, its own App ID and App Store Connect record). Before the first public release
production is empty and testers are the only users, so it is the place they belong. Staging
remains where the owner's Xcode builds and backend rehearsals go. The safety this gives for free:
production accepts only `production` attestations, so an Xcode build can never write to it.

A Debug iPhone build may still name a LAN backend in `Configs/Local.xcconfig` (the existing
override), for testing a backend change before it is deployed.

## 3. Proposal: steps

**Owner, in Apple's portals (tomorrow, before any code):** see "Owner steps" below.

**Backend (carodo-app, in parallel, its own session):**
1. The owner creates the billable staging resources and the secret (`docs/operations/deploy.md`:
   `d1 create carodo-staging --location apac`, `r2 bucket create carodo-staging`,
   `secret put SECRET_KEY`).
2. `APP_ID` in `env.staging` and `env.production` becomes `<TeamID>.app.carodo.ios` (D5).
3. The WAF rule on `/v1/auth/*` on the `carodo.app` zone (deploy.md).
4. `task deploy:staging`; then a guest read `curl -i https://api-stg.carodo.app/v1/feed/stats`
   answers 401 (no token), not a Cloudflare error.

**iOS (carodo-ios, after approval):**
1. `Carodo/Resources/Carodo.entitlements`: add
   `com.apple.developer.devicecheck.appattest-environment` = `development` (P6, D2).
2. `Configs/Shared.xcconfig`: `CARODO_APPATTEST_FLAG = CARODO_APPATTEST`; `CARODO_API_URL` chosen by
   SDK: `CARODO_API_URL[sdk=iphonesimulator*] = http://localhost:8080`,
   `CARODO_API_URL[sdk=iphoneos*] = https://api-stg.carodo.app` (D1).
3. `Configuration.apiBaseURL`: Release always production; the "bundle id contains staging" branch
   goes (no such bundle id exists, D1). Its doc comment says the table above in a line.
4. `Configs/Local.xcconfig.example`: the paid team is the default; the Personal Team lines stay as
   the fallback; the comment for keeping CloudKit and WeatherKit off while a slice does not need
   them (D6).
5. Docs in the same change: `docs/operations/setup.md` (Signing: the paid team, the App IDs and
   capabilities; the table of section 2), `docs/sync.md` (App Attest: which build attests where;
   "Development" bullet: staging's debug proof per D3).
6. Owner's `Configs/Local.xcconfig` (not committed): the paid Team ID; remove `CARODO_ENTITLEMENTS =`;
   keep `CARODO_CLOUDKIT_FLAG =` and add `CARODO_WEATHERKIT_FLAG =` (D6).
7. `task pull-db` before `task device` (a schema change erases the device database in Debug).

## 4. Acceptance criteria

- `task lint`, `task warnings`, `task test` pass after the last change; `task release-check` passes.
- PV-29 on the owner's iPhone against staging:
  1. Join the Feed: a username is claimed; the backend's log shows an attestation in the
     `development` environment (not `carodo-debug`).
  2. Relaunch: no new attestation (the key and the secret are reused).
  3. Delete the app and reinstall: the account secret returns from iCloud Keychain, App Attest
     refuses the old key, a new key is attested, the same username is back.
  4. Feed, Profile, Start/Stop sharing, publish and unpublish a drive, a reaction: each reaches
     staging; the Feed no longer shows "can't reach".
  5. Airplane mode: a drive records and saves; the Feed shows its offline state (P1).
- The Simulator still reaches a local backend with the debug key (`BackendLiveTests` opt-in).
- PV-28 and PV-29 closed in technical-debt.md with the figures seen.

## 5. Decisions for the owner

- **D1 Environments.** Debug iPhone → staging, Simulator → local, TestFlight and App Store →
  production; no staging app variant. *Recommended* (section 2). Alternative: a second app
  `app.carodo.ios.staging` for internal TestFlight on staging: a second App ID, App Store
  Connect record and CloudKit container to keep; worth it only once real users are on production.
- **D2 App Attest entitlement** (P6): add it with `development`. *Recommended*: Xcode builds attest
  in development, which staging accepts and production refuses.
- **D3 Staging's debug proof** (`APP_ATTEST_DEBUG`): turn it off once PV-29 passes, so a public
  server accepts only Apple's attestation; the Simulator then uses the local backend. *Recommended.*
  Keep it on only if the Simulator must reach staging (screenshots of staging data).
- **D4 Production deploy:** not in this slice; it comes with the TestFlight preparation (it needs
  its own D1, R2, secret, and TD-8 report/block reviewed). *Recommended.*
- **D5 The Team ID in `wrangler.jsonc`:** commit it in carodo-app. It is not a secret (every signed
  build carries it). *Recommended.* In carodo-ios it stays in `Local.xcconfig`, as today.
- **D6 iCloud and WeatherKit stay off on the device in this slice** (the flags empty in
  `Local.xcconfig`), so the first paid build changes one thing; the iCloud slice turns CloudKit on
  with its own checks (`docs/operations/cloudkit.md`). *Recommended.*

## Owner steps (Apple, tomorrow)

1. **Team ID.** developer.apple.com → Account → Membership details: note the Team ID (10
   characters). It replaces the Personal Team's in `Configs/Local.xcconfig`.
2. **Xcode.** Settings → Accounts: the Apple ID shows the paid team beside "Personal Team". Select
   it → Manage Certificates → + → Apple Development (the old ones were revoked).
3. **The app's App ID.** Certificates, Identifiers & Profiles → Identifiers → + → App IDs → App →
   Description `Carodo`, Bundle ID **Explicit** `app.carodo.ios`. Capabilities: App Attest, iCloud
   (Include CloudKit support), Push Notifications, WeatherKit. App Services tab: WeatherKit. Save.
4. **The iCloud container.** Identifiers → + → iCloud Containers → `iCloud.app.carodo.ios`. Then
   open `app.carodo.ios` → iCloud → Configure → tick the container → Save.
5. **The widget's App ID.** + → App IDs → App → `Carodo Widgets`, Explicit `app.carodo.ios.widgets`,
   no capabilities (a Live Activity needs none). The test bundle needs no App ID.
6. **The iPhone.** Devices: Xcode registers it on the first signed build (automatic signing); no
   manual step.
7. **Reserve the name.** App Store Connect → Apps → + New App: iOS, Name `Carodo` (or the name
   wanted on the Store), primary language, Bundle ID `app.carodo.ios`, SKU `carodo-ios`, Full
   Access. Not needed for staging; it holds the name and is needed for TestFlight.
8. **WeatherKit** answers about 30 minutes after it is enabled (only matters for the next slice).

**R1 — the bundle id may be taken by the Personal Team.** Xcode registered `app.carodo.ios` under
the free team for device builds. If step 3 says the identifier "is not available", the free team
still holds it: in Xcode, open the project's Signing & Capabilities with the Personal Team and
remove the app's profile, delete the app from the iPhone, wait for the free registration to lapse
(it is short-lived) or ask Apple Developer Support to release it. Do not change the bundle id: it
is a contract (P6) and the CarPlay shortcut points at `app.carodo.ios.StartDriveIntent`.

## Afterwards

The result lands in carodo-ios `docs/` (setup.md, sync.md) in the same change; PV-28 and PV-29
close; the next plan is iCloud sync on the device (CloudKit development, then Production schema
before TestFlight).
