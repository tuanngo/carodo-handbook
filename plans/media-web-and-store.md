# Media: web hero and App Store screenshots

Status: **Ready to start** (handoff written 2026-11-28, after the first TestFlight build). Order set
by the owner: TestFlight first (done: 1.0.0 (2) in Beta App Review), then the web hero media, then
the App Store screenshots. This brief opens a new session for both.

## Task brief

```text
Outcome: the landing page's hero shows the current app (glass journey UI, 2026-11-28) on a
  showcase drive, Light and Dark; then the App Store set (6.9" iPhone, en and vi) is captured from
  the same data, framed, captioned and uploaded to App Store Connect.
User story: someone opening carodo.app or the App Store listing sees what Carodo looks like today,
  on a drive that reads well, with no real person's route.
Existing behaviour (files read):
  - carodo-app/apps/web/media/: live(-dark).jpg, journeys-detail(-dark).jpg,
    replay-video-1(-dark).jpg (440 px wide: a 6.9" capture at 1/3), replay-clip(-dark).mp4.
    All from 2026-11-16 (Hải Vân), before the glass journey UI and the tunnel rows.
  - carodo-app/apps/web/src/pages/landing-blocks.tsx: HERO = live, journeys-detail,
    replay-video-1 (+ clip "replay-clip", served from R2 through siteVideos); each key has a
    "-dark" twin. Same file names keep the page code unchanged.
  - carodo-handbook/showcase/: six synthetic drives on public roads (ma-pi-leng, hai-van,
    expressway, ngoan-muc, prenn, vinh-hy), out/<id>.json fixes, sim_drive.py plays a route live
    on the Simulator; plans/showcase-drives.md (S5 = the App Store set, not started).
  - carodo-ios: -carodo.showcaseJournal <folder> loads them (DEBUG, Simulator, in memory),
    -carodo.showcaseNow YES moves them so the newest ended within a day,
    -carodo.debugWeather clear (docs/operations/setup.md#qa-launch-arguments-debug).
Owner decisions needed (ask before capturing):
  1. Vĩnh Hy for all three web shots (the 2026-11-27 note), or Mã Pí Lèng for Replay?
  2. The `live` shot needs the app recording a drive played by sim_drive.py: a few minutes on the
     coastal stretch, not the whole 40-minute drive. Confirm.
  3. App Store (step 2 only): framed device + caption, or full bleed; how many shots (S5 lists
     Map, Journeys, detail, Replay, share card, Garage, Passport, Feed); km or mph for en-US.
Spec (Ready?) and mockups: plans/showcase-drives.md (S5), plans/web-landing.md.
Acceptance criteria:
  Web: three stills, Light and Dark, English, km, same names and size as today (440 px wide JPEG,
    from a 1320×2868 capture); replay clip 7 s at 720×1280 from the app's own "Make a video"
    export (not a screen recording), Light and Dark. Status bar 9:41, full battery and signal.
    The owner reviews them in the scratchpad before any commit.
  Store: 6.9" (1320×2868) set, en-US and vi, captions written with the ux-copy skill and kept in
    carodo-ios docs/app-store/metadata.md; uploaded with asc screenshots plan/apply after the
    owner approves the review page.
Non-goals: no real drive, no 40-minute live recording, no new app feature, no iPad set, no App
  Preview video (the App Review demo video is already on R2 at review/carodo-demo.mp4).
Relevant files/docs: carodo-ios docs/operations/setup.md (#screenshots-as-evidence,
  #reaching-a-screen-with-axe, #a-drive-on-the-simulator), docs/app-store/metadata.md,
  docs/copy-and-localization.md; carodo-app apps/web/README.md.
Constraints:
  - One simulator for the task, named "Carodo media", an iPhone 18 Pro Max (6.9"); shut down
    after each capture run, deleted at handover; never another session's simulator.
  - Screens are reached by taps with AXe on data the composition root is given; no hook in
    production code for a screenshot.
  - Showcase data only: synthetic. Anything that draws a road credits OpenStreetMap (web).
  - Captures stay in the session scratchpad until approved.
Validation commands/device checks: sips -g pixelWidth -g pixelHeight on every output; ffprobe the
  clip (7 s, 720×1280); carodo-app task check before its commit; asc screenshots sizes before upload.
Allowed scope: carodo-app apps/web/media/ (replace the seven files), carodo-ios
  docs/app-store/metadata.md (captions), the asc config files .asc/shots.settings.json and
  .asc/screenshots.json in carodo-ios if the plan-driven capture is used.
Do not: commit a real route; add a package or a launch flag without the owner; push.
```

## Skills

- `asc-shots-pipeline`: the store set (AXe plan capture, `asc screenshots frame` with Koubou
  0.20.0 installed by pip, `review-generate`, `plan`/`apply` upload). Local capture is
  experimental: say so in the handoff.
- `axe:axe`: reaching each screen by taps.
- `ux-copy`: the captions, English then Vietnamese written for the same intent.

## Steps

0. Create the "Carodo media" simulator; launch the Debug build with
   `-carodo.showcaseJournal ../carodo-handbook/showcase -carodo.showcaseNow YES -carodo.debugWeather clear`;
   `xcrun simctl status_bar … override --time 9:41 --batteryState charged --batteryLevel 100`.
1. Web: capture `live` (sim_drive.py on the chosen drive), `journeys-detail`, a Replay frame and
   the 7 s clip, Light then Dark; resize; show the owner; commit in carodo-app once approved; the
   owner uploads the clips to R2.
2. Store: ask decision 3, capture the list in en then vi, frame, caption, review page, upload.
