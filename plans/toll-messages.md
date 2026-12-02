# Integrations: messages read through Shortcuts (tolls first)

Status: **S1, S2 built** on `feat/integrations`; handoff in §7b (S3, empty state, Set Up with
ready-made shortcuts, FAQ). Earlier: **S1 built** on `feat/integrations` (carodo-ios `61fa6d83`, worktree
`carodo-ws/carodo-ios-integrations`, not merged): Process Messages, `v4_received_messages`, Settings →
Integrations (Set Up with VETC, ePass; Activity). No parser yet. Next: S0 on the owner's iPhone (the
automation reaching Carodo, locked, without asking), real VETC notifications, then S2.

## 1. Intent (owner, 2026-12-01)

Settings gains **Integrations**. Messages from other services about a drive (VETC and ePass first,
later others) tell Carodo *when* the car went through a toll station and *how much* it paid. Carodo
uses that to:

- **enrich the trip**: the fee beside the station's line on Journey Detail, a toll expense for the car;
- **check the recording**: a charge with no matching passage means a station or a whole drive was
  missed (or the passage match was wrong).

Two pages under Integrations: **Set up** (guided Shortcuts automations, prepared per region:
Vietnam first, VETC and ePass) and **Activity** (every message received, how it was read, what it
was matched to).

## 2. What iOS allows (researched 2026-12-01, corrected the same day)

- **No app API reads another app's notifications**; the sandbox forbids it on every version. The
  way in is **Shortcuts**, which runs a personal automation and hands what it read to Carodo's App
  Intent.
- **iOS 27 adds a Notification trigger** ("When I get a notification"): pick the **App** (VETC,
  ePass, a bank), filter on its **Title, Subtitle or Message**; the notification is the shortcut's
  input. Sources: Apple's iOS 27 "Add automations" page now says automations run "when … a
  notification is received"; the iOS 26 event-triggers page has none; third-party guides and press
  for iOS 27 describe it (Beard.fm, MacStories via AppDook, TechRepublic, derekseaman.com). **Not
  verified on a device yet.** Open points:
  - Apple's iOS 27 list of automations that "can be run automatically" (without confirmation) does
    **not** include Notification: it may ask before each run, which would make it useless while
    driving. To test on an iPhone on iOS 27.
  - A developer reports (Apple Developer Forums, iOS 27.0.1) that it does not fire for every
    notification delivered, silently. Hence the cross-check in §5.3 and the Activity page matter:
    a missing message must never read as "no toll".
  - Carodo's minimum is iOS 26 (ADR 0018): the notification path is **iOS 27 and later**; on iOS 26
    only the Message/Email paths and the import (4) work. Set up shows only what the iOS allows.
- **Seen on the owner's iPhone, iOS 27 (2026-12-01):** the trigger exists ("Khi tôi nhận được
  thông báo từ [app]", app picker with several apps, "Add filter"); a notification gives the
  shortcut three fields, **Sender, Body, Title** (vi: Người gửi, Nội dung, Tiêu đề). **No time
  field**: Carodo stamps the moment the intent runs. A new automation starts **turned off**; whether
  it can run without asking is still to be seen.
- **What can reach Carodo:**
  0. **Notification trigger (iOS 27+), the main path:** the VETC or ePass app's own push per
     passage, no paid SMS. Needs samples of their notifications (title, body) (§8 Q1).
  1. **Message trigger** (SMS/iMessage, "Message contains …", Run Immediately since iOS 17): the
     message's text is the shortcut's input, passed to a Carodo App Intent. Works only if the
     person receives an **SMS** per passage: ePass sells "SMS VIP" (real-time SMS per toll
     transaction, 30,000 VND/month); VETC's per-passage SMS is **not confirmed**; a bank or
     e-wallet linked to the toll account may SMS each debit. To verify with real messages (§8 Q1).
  2. **Email trigger**: same path, if a provider emails receipts (unconfirmed for both).
  3. **Transaction trigger** (an Apple Pay tap in Wallet: merchant, amount): not tolls, but fuel
     and parking paid by Apple Pay; a natural later integration (fill-ups, ADR 0017).
  4. **Share or paste** (no trigger): a screenshot or copied text of the VETC/ePass app's history,
     shared to Carodo, read on the device (Vision text recognition), many passages at once.
     Works for everyone today, no paid SMS; the person acts after the fact.
- **An app cannot create a personal automation.** "Pre-built per region" means: Carodo ships the
  App Intent and, per provider, a **recipe** (the trigger's phrase, the sender, what to pick) and
  the **parser** for its text; the Set up page walks the person through creating it (deep link to
  the Shortcuts app). The person always taps through Shortcuts once.
- **Google Maps, Waze**: on iOS 27 their notifications can be read the same way, but they say
  little about a drive Carodo does not already know (traffic, an ETA, a report nearby). Out of
  scope until a notification worth reading is found (§3); the intake is generic, so adding one is
  a parser, not a new path.

## 3. Goals, non-goals, anti-goals

- **Goals:** a `Log toll message` App Intent taking text; on-device parsers per provider (VETC,
  ePass) bundled by region; stored receipts matched to `trip_passages` (station + time); the fee on
  the passage line; an optional toll expense on the car's log; an Activity page; a "charge without
  a passage" signal.
- **Non-goals:** reading notifications outside Shortcuts (impossible); Google Maps/Waze; fees from tariffs; anything on
  the backend; Transaction trigger and screenshot import (later slices, §7).
- **Anti-goals:**
  - a fee shown on a passage it does not belong to (a wrong fact is worse than none: in doubt, the
    receipt stays unmatched in Activity, never guessed);
  - a message's text, balance, plate or account number in a log, analytics or the backend (P5);
  - a receipt time shown to others (P9): the fee and time stay the person's own;
  - the intent touching the tracking path or waiting on anything (P1).

## 4. What exists today (read 2026-12-01)

- `Carodo/App/StartDriveIntent.swift`: the only App Intent; `CarodoShortcuts` provider;
  `@Dependency` wiring from `CarodoApp`.
- `Core/Domain/Journey/Passage.swift` + `trip_passages`: each toll station passed, exact `at`,
  `featureID` into `Resources/Geo/vn-tolls.json` (288 named stations, `name.vi`, `shortName`).
- `Core/Domain/Vehicle/VehicleLog.swift`: expense logs with a `toll` kind (`ExpenseLabel`), money as
  `amount` + `currency` (`docs/data-model.md#money`).
- Plan `tunnels-and-tolls.md` named fees a later, separate plan and "a later slice may show a linked
  toll expense in the station's line": this plan is that slice, with the fee from the person's own
  message instead of a tariff.
- `docs/specs/settings.md`: no Integrations section yet.

## 5. Design (proposed)

### 5.1 Intake
**One generic action, not a toll one** (owner, 2026-12-01): the same action reads a notification
(iOS 27), an SMS or an email, from VETC, ePass, a bank or any app a later parser knows; tolls are
only the first kind. Its Swift name is its identifier in people's shortcuts and never changes once
shipped (iOS invariant 8), so it is generic from the start. Shown in Shortcuts as **"Process
Messages"** (vi "Xử lý tin nhắn"); the table and types say *received message* (not *inbox*: the
backend's `OutboxMessage` is another concept). The title carries no "Carodo": Shortcuts files every
action under its app's name and icon, and searching "Carodo" lists them (as Start Drive,
`intent.startDrive.title`). `received_messages` follows the tables' naming (plural noun, standalone
like `places`, `tags`, `tracking_events`): one row per message received, holding only what was
read from it.

`ProcessMessagesIntent` (`supportedModes: [.background]`): parameters `text: String` (the
notification's or message's body), optional `title: String`, optional `source: String` (the app or
sender, as Shortcuts gives it), optional `receivedAt: Date` (defaults to now). One intent for the
notification, message and email triggers.

**The input shape (owner's pattern, 2026-12-01):** the shortcut builds a list of dictionaries
`{channel, sender, subject, body}` and passes it as one text (`Message content`); the intent accepts that
JSON list (one item or many, so a later "process recent messages" batch uses the same intent) or a
bare text. Foreign input: at most 2 KB per item and 50 items per call; anything else is
`unreadable` in Activity, never a crash (AGENTS.md, foreign bytes get bounds). It hands the text to `MessageIntake`, which stores one
row and returns; parsing and matching happen right after, off the main actor. Never opens the app.

### 5.2 Parsers (`Core/Integrations/`, name to check against the codebase)
- `MessageParser` protocol (a parser says which kind it reads: `toll` first; later fuel, parking); one per provider (`VETCParser`, `EPassParser`), registered in a
  `RegionPack` (`vn`: VETC, ePass). Output: provider, station name as written, passage time (from
  the text; else the message's time, flagged *approximate*), amount + currency (VND, integer),
  lane/plate ignored and never stored.
- Rules (keywords, patterns) in each parser's `Configuration` (memory: tunables in one
  Configuration); tests on **synthetic** messages shaped like the real ones (fixtures never real).

### 5.3 Matching
A receipt matches a toll `Passage` when the station name matches the layer's feature (normalised:
case, diacritics, "Trạm thu phí", a small alias list in the pack) **and** the passage time is within
a window (start: ±10 min if the text has a time, −60…+5 min if only the arrival time; to tune on
real messages). Exactly one candidate, or nothing. States: `parsed`, `matched`, `noPassage`
(charge with no passage: no drive recorded then, or the station not detected), `unreadable`.

### 5.4 Storage (P6: schema, needs approval)
New migration **`v4_received_messages`**, appended after `v3_trip_figures` (iOS invariant 6;
owner, 2026-12-01: folding into v3 was weighed and dropped, since the tests cost the same and v4
needs no device reset and no tie to the TestFlight schedule). Tests: `v4_received_messages` in
`DatabaseMigrationTests.frozenMigrations`, its saved schema
`CarodoTests/Core/Persistence/Schema/v4_received_messages.sql`, the upgrade test extended with a
receipt.

`received_messages(id, received_at, channel, sender, provider NULL, kind NULL, place_text,
charged_at, charged_at_approximate, amount, currency, status, vehicle_id NULL, trip_id NULL,
expense_id NULL)`: **parsed fields only, no raw text** (owner, 2026-12-01). Where a message came
from is kept on three levels (owner asked, 2026-12-01):
- `channel`: how it arrived, `notification`, `sms`, `email` (stored raw values, never renamed);
  set by the recipe's shortcut, which knows its own trigger (`unknown` when absent);
- `sender`: as Shortcuts gave it (the app's name for a notification, the brand name or number for
  an SMS, the address for an email), at most 100 characters; shown in Activity, never logged;
- `provider`: the parser that recognised it (`vetc`, `epass`; stored raw values), NULL when none
  did, so an unknown app's message stays in Activity as `unreadable` with its sender.
Index on `(received_at)` for Activity and on `(provider, charged_at)` for the duplicate check
(one charge arriving by notification and SMS both is kept once). **Device only**: no `ck_*` columns, no CloudKit record type, not in the
`.carodo` backup. What lasts is the expense: it lives in `vehicle_logs`, which iCloud and the
backup already carry. So the fee on Journey Detail is read from the drive's toll expenses
(`trip_id`, category `toll`, `occurredAt` equal to the passage's time), not from the receipt, and
shows on every device and after a restore. `DataOwnership`: an *owned record* referencing a trip,
a vehicle and an expense (deleting any of them unlinks, never deletes the receipt).

### 5.5 Screens
- **Settings → Integrations** (owner's layout, 2026-12-01): a section of two rows, **Set Up** and
  **Activity**, with a footer saying what it does ("Read toll charges from notifications using a
  Shortcuts automation"). Set Up lists the region's providers (from the device's region,
  changeable), each with a status (last message received).
- **Set up (per provider)**: 3–4 illustrated steps, the exact phrase to type ("Message contains:
  ePass"), a button opening Shortcuts, a **"Send a test"** that runs the parser on a sample and
  shows the result.
- **Activity**: newest first; each row the provider, station, fee, time and its state; a matched
  row opens the drive; `noPassage` explains; swipe to delete; filter by state.
- **Journey Detail**: the station's line gains the fee ("Long Phước · 14:14 · 40.000 ₫").
- Copy in `Integrations.xcstrings` (English + Vietnamese).

### 5.6 Expense, tied to the drive
`vehicle_logs` already has what this needs (read 2026-12-01, `VehicleLog.swift`,
`docs/data-model.md`): `kind = expense`, category `toll`, `amount` + `currency`, **`trip_id`** (the
drive it was paid on, no foreign key) and `declined_trip_id` (the suggestion flow: "Not this
drive", never suggested again). So a matched receipt becomes one expense on **the drive's car**
with `trip_id` set, `occurredAt` the passage's time; a receipt that matched no passage but falls
inside a drive is **suggested** on that drive through the existing flow, never attached silently.
No new column on `vehicle_logs`. Never twice for one receipt (the receipt keeps the expense's id);
deleting the receipt removes the expense it created. The car is the drive's: the plate in a
message is never read or stored (P5; `Vehicle` stores no plate), so a family's shared toll
account charging another car shows as `noPassage`, not as this car's expense.

### 5.7 Trigger words and the first run
- Each provider's recipe carries **trigger words** for the automation's filter (Title or Body
  contains …), so promotions and balance reminders do not run it; the parser is still the real
  check (anything else is dropped as `notToll`, kept in Activity a short while only).
- **Test before the road:** Set Up ends with "Run a test": the person runs the automation once by
  hand while parked, Shortcuts asks its one-time permissions (pass data to Carodo, run without
  asking), Carodo receives a sample and Activity shows it read. Status reads "Ready" only after
  that test arrived.

### 5.8 Not a drive start
A toll notification **does not start a drive** in Carodo (owner, 2026-12-01): it arrives late and at an unknown delay, after the start was already missed; it can
come for another car on a shared toll account (no plate to tell); and it would start a drive from
one signal, which detection never does (iOS invariant 3). Starting stays with Auto Mode and the
`StartDriveIntent` automations (CarPlay, Bluetooth). Instead, a charge while nothing records is
a **missed-drive signal** in Activity (and later possibly a hint to Auto Mode's diagnostics).
The person can still add Start Drive to their own automation; Carodo does not set it up.

### 5.9 Which car (later slice, owner 2026-12-01)
A receipt carries a nullable `vehicle_id`. Matched: the drive's car. Unmatched: none until the
person picks one in Activity. **Later:** a rule linking a source to a car (a toll account, a
provider, or what the notification names), so an unmatched charge lands on the right car. The
plate is the obvious key but is never stored (P5): a plate-based rule needs the owner's decision
first (e.g. a salted hash kept on the device only); until then the rule is per provider/account.

### 5.10 Journey Detail and manual matching
- The station's line on Journey Detail (built: `trip_passages`, tunnels-and-tolls plan) shows the
  fee when its receipt matched ("Long Phước · 14:14 · 40.000 ₫"); tapping opens the expense.
- A station passed with no receipt shows nothing new (unknown is not zero: no "0 ₫").
- **Manual match** from Activity: an unmatched receipt → "Match to a drive": the drives around its
  time, then that drive's toll stations; choosing one attaches the receipt to the passage and
  creates (or moves) the expense. "Unmatch" undoes it. One receipt, one passage, one expense.

## 6. Risks

- **The real messages decide everything**: their sender, wording, whether a time is in them. Without
  samples the parsers are guesses; providers change wording (a parser fails → `unreadable`, kept in
  Activity, never a wrong fact).
- iOS 27's Notification trigger: may ask before each run, may miss notifications silently (§2);
  device check on iOS 27 before S1 is built on it. On iOS 26 the person needs SMS (ePass SMS VIP
  costs money) or the import (§7 S5).
- Shortcuts' Message trigger may ask before running for some setups; device check required.
- Shortcuts input from an SMS is foreign text: bounded length (e.g. 2 KB) before parsing.

## 7. Slices

- **S0 — Spike on an iPhone with iOS 27 (owner + agent):** create a Notification automation for
  the VETC and ePass apps with a "Show Result" action; drive through a station; note whether it
  ran without asking, with the phone locked, and for every passage. Collect 5–10 real
  notifications (title + body) and any SMS, redacted (plate, account, balance), kept in
  `drive-data/`, never committed. The result decides whether S1 builds on notifications or SMS.
  Spike shortcut (no Carodo needed): Dictionary `{sender, subject, body, at: Current Date}` →
  **Append to Note** "Carodo S0". After a few drives, compare the note with the VETC app's
  transaction history: every passage there must have its line in the note (reliability), and the
  note gives the real wording for the parser.
- **Samples sooner (owner, 2026-12-01):** VETC's own in-app notification list and the iPhone's
  Notification Centre already hold past passages: screenshots of them give the wording without a
  drive. S0's note still proves reliability on the road.
- **S1 — The pipeline, no provider parser (can start before samples):** migration
  `v4_received_messages`, `ProcessMessagesIntent` (JSON list or text, bounds), `MessageIntake`, the
  `MessageParser` protocol and registry with **no real parser yet** (every message lands
  `unreadable` with its channel and sender: the pipeline is proven end to end), Settings →
  Integrations with its two rows, the Activity page. Tests on synthetic input. Device check: the
  automation runs Carodo's action with the phone locked, and Activity shows it.
- **S2 — VETC parser and trigger words (needs samples):** `VETCParser`, the VN pack, the recipe's
  filter words; synthetic fixtures shaped like the real wording. ePass when its samples exist.
- **S3 — Matching + auto expense + Journey Detail fee + manual match/unmatch + `noPassage`.**
- **S4 — Guided Set Up, "Run a test", status; spec `docs/specs/integrations.md`** (the spec starts
  in S1 and grows with each slice).
- **S5 (later) — Screenshot/paste import** (Vision on device), same parsers and matching.
- **S6 (later) — A receipt's car: link rule per source (§5.9).**
- **S7 (later) — Transaction trigger** for fuel and parking (Apple Pay).

## 7b. Handoff (2026-12-02): what is left

State: `feat/integrations` in `carodo-ws/carodo-ios-integrations` (carodo-ios `61fa6d83`, `ed6d48c5`,
`c4e9509b`, `2b6ab01f`, merge of `main` `b9bbb98e`; not merged to `main`, not pushed). Installed on the
owner's iPhone 2026-12-02 (its database has run `v4_received_messages`). S0 on the road pending.

### H1. S3: matching (S3a built 2026-12-02, carodo-ios `16cf01a5`: steps 1–5 and 8's integrations/data-model parts; S3b (step 6) built, uncommitted on `feat/integrations`, waiting for an iPhone check; approved 2026-12-02, order S3a matching + expense → S3b fee on Journey Detail → S3c match by hand → H2 → H4)

1. `status` gains `matched` and `no_passage` (stored raw values; data-model.md row).
2. `MessageMatcher` (pure, `Configuration`: window ±10 min when the message has a time, −60…+5 min
   when approximate): a charge → the toll `Passage` of the drive running at `charged_at`
   (`trip_passages_on_kind_at`), station by name (folded; for a section `A - B`, the exit `B`),
   exactly one candidate or none. A test on both sides of each window edge.
3. When matched, one transaction: `received_messages.trip_id/vehicle_id/expense_id` set and a
   `vehicle_logs` row (`expense`, category `toll`, `trip_id`, `occurred_at` = the passage's time, the
   drive's car). Never twice (`expense_id`); the receipt's delete removes its expense.
4. No passage matched: **no expense** (owner, 2026-12-02: a charge for another car on a shared
   account must never land in this car's log); the receipt is `no_passage` and waits in Activity
   for a match by hand (7). Inside a drive whose stations are known: a station not detected; no
   drive at all: a drive may be missing. A drive still recording or not road-matched yet: stays
   `read` until it is.
5. Matching runs at intake and again when a drive completes (a charge can arrive before its
   passage is stored: enrichment runs after the drive ends).
6. Journey Detail: the station's line shows the fee from the drive's toll expense (works after an
   iCloud restore: read from `vehicle_logs`, not from `received_messages`).
7. Activity: Match to a drive (drives around its time, then their toll stations) and Unmatch.
8. Docs: integrations.md, data-model.md (statuses), journey-detail.md (the fee), garage.md (the
   toll expense's origin).

### H2. Empty state of Received Messages

Today: `ContentUnavailableView` "No Messages Yet / Messages your automations hand to Carodo appear
here." Wanted: says what will appear and leads to the fix. Proposal: title "No toll charges yet",
body "Set up a toll app's notifications and each charge appears here after your next toll
station.", a button **Set Up** pushing `AppRoute.integrationsSetUp` (only where
`MessageRecipe.available()` is not empty). Light/Dark, xxxLarge, Vietnamese screenshots.

### H3. Set Up: ready-made shortcuts, as Auto Mode's CarPlay one

Model: `AutomationStepsView` (`Features/Drive/Views/AutoModeSheet.swift`) and
`Configuration.carPlayAutomationURL`: on iOS 27 a shared shortcut **carries its automation** and
installs it switched off; one tap installs, the person turns it on; manual steps behind a link.

- Three rows, each opening a fitted sheet like `AutomationStepsView`:
  - **VETC**: link to the shared **"Carodo VETC"** shortcut: automation *When I get a notification
    from VETC*, filter *Message contains "Tru phi qua"*, Run Immediately → Dictionary
    `{channel: notification, sender, subject, body}` → Text → **Process Messages**.
  - **ePass**: the same for ePass, once its wording (and filter words) is known; until then the row
    shows "Coming soon" or is left out (owner's call).
  - **Other apps (general)**: the shared **"Carodo Messages"** shortcut with no automation: takes
    Shortcut Input, builds the dictionary, runs Process Messages. The person attaches it to their
    own automation (an SMS, an email, another app's notification).
- `Configuration.vetcAutomationURL`, `ePassAutomationURL`, `messagesShortcutURL`, nil until set;
  `MessageRecipe` reads them. The sheet: intro, two quick steps (Add · turn it on), **Add** primary
  button, "Set it up by hand" link to the manual steps (today's footer text).
- **Owner, on an iPhone with iOS 27, once each:** Shortcuts → new shortcut → add the automation at
  the top (Notification · VETC · filter) → the actions above → name it → Share → Copy iCloud Link;
  send the three links. They call `app.carodo.ios.ProcessMessagesIntent`: a test pins the intent's
  type name and bundle id, as `StartDriveIntentTests` does.
- Per provider status: "Ready" once a message from that provider arrived (`count(provider:)`).

### H4. FAQ, one short group at the foot of Set Up

A `FAQTopic.integrations` group in `FAQCatalog`, shown at the foot of Set Up with `FAQQuestionRow`
(as Drive diagnostics shows `FAQCatalog.diagnostics`) and in the FAQ page. Four entries, two lines
each:
1. Why does Carodo need a shortcut? iOS lets no app read another app's notifications; your
   automation hands them over.
2. What does Carodo keep? The station, time and fee; never the message, your balance, account or
   plate; on this iPhone only.
3. Nothing arrives? Turn the automation on, Run Immediately, the toll app's notifications allowed;
   run it once by hand.
4. Does a charge start a drive? No: it may arrive late or be for another car on your account.

The Set Up page then keeps only the rows and the intro; today's long footers move into the sheets
and the FAQ.

## 7c. Concept realigned (owner, 2026-12-02): one shortcut, any source, classified on the device

- **One shared shortcut** ("Carodo Messages"): it only builds `{channel, sender, subject, body}` and
  runs Process Messages. What differs per source is the person's automation (which app, SMS or
  email) and its trigger words. A person who builds their own shortcut decides for themselves.
- **Tiers:** (1) a source parser (VETC, ePass, a bank, a wallet) reads a *transaction* (amount,
  currency, time, merchant or description); (2) a rules classifier, per region pack, names its kind
  (toll, fuel, parking, wash, service/repair, warranty…); (3) **Apple's on-device model**
  (Foundation Models), when available, classifies what the rules could not, with a confidence.
  Then one handler per kind (toll: the passage match built in S3).
- **Not recognised by tier 1: dropped. Nothing stored, nothing counted** (owner). `unreadable` stays
  only for a known source whose wording changed.
- **Trigger words** per source and language, folded (case, accents): the automation's filter is a
  coarse gate only; the classifier decides.
- Decided (owner, 2026-12-02): a model's kind is only a suggestion the person confirms; a
  transaction no tier names is dropped; `classified_by` + `confidence` go into `v4` (edited in
  place: only the owner's iPhone ran it, the owner resets it); fuel becomes an amount-only fill-up;
  warranty is `service`. Built, uncommitted on `feat/integrations` (tiers, rules, the model, kinds,
  Paid for picker, `parking` expense category). Open: one shared shortcut in Set Up (H3 reworked),
  bank parsers (real samples first), the model on a device (Vietnamese, in the background).

## 7d. Handoff (2026-12-02, 10:15)

Branch `feat/integrations` (worktree `carodo-ws/carodo-ios-integrations`), not merged, not pushed.
Committed today: `16cf01a5` S3a matching, `b3f26dd5` ADR 0023 (plate/VIN as keyed hash),
`dec68985` S3b fee on the station line + S3c placing by hand, `0569f0c5` three tiers (parser,
rules, on-device model suggestion; kinds toll/fuel/parking/wash/service; `v4` edited in place with
`classified_by`, `confidence`: the owner resets his iPhone app before installing).

**Uncommitted, waiting for the owner's look:** Set Up with one shared shortcut ("Carodo Messages",
`Configuration.messagesShortcutURL` nil until the owner sends the iCloud link), `SourceAutomationSheet`
per source (5 steps, Copy the Words), only sources with a parser (VETC), Received per source
(`ReceivedMessageRepository.providers()`), `NumberedSteps` extracted to DesignSystem (Auto Mode's
CarPlay sheet uses it, not re-screenshotted), `ProcessMessagesIntentTests`, Settings row renamed
"Payment Notifications" / "Thông báo thanh toán" (owner). 3445 tests pass, lint and warnings clean.

**Next:**
1. The shared shortcut: the owner's synced "VETC" shortcut (visible on the Mac, `shortcuts list`)
   becomes "Carodo Messages": Dictionary {sender, subject, body} from Shortcut Input → Text →
   Process Messages; no trigger inside; the VETC automation runs it (filter "Tru phi qua", Run
   Immediately). Its iCloud link goes into `messagesShortcutURL`; then commit.
1b. **Decided (owner, 2026-12-02, option C):** the shared shortcut carries a VETC notification
   automation (installs off, like CarPlay); more apps are ticked in that automation or cloned per
   app, both work; no filter words, the parser decides; a message that is no payment leaves **no
   row** (`not_charge` and its 30-day window removed; `unreadable` kept: a charge missed). Built,
   uncommitted. A signed `Carodo Messages.shortcut` built from the CarPlay one's format waits for the
   owner's iPhone test; its iCloud link is the final `messagesShortcutURL`.
1c. **Approved (owner, 2026-12-02):** Set Up's **Try a Message**: paste (PasteButton) or type a
   notification, read by the real tiers with nothing stored, then **Add This Charge** (stored and
   matched like the shortcut's; older messages can be added by hand). Built with the branch audit's
   fixes (double placing, a failed unmatch now said, step numbers read by VoiceOver), uncommitted.
   A pasted message shows its source's name (`MessageRecipe.appName(of:)`). The keyboard's Read
   above the keys did not answer an AXe tap on the Simulator: check by hand on the iPhone.
1d. **Decided (owner, 2026-12-02):** Set Up is one button (the shortcut, which carries the VETC
   automation), Try a Message and the FAQ (+ "How do I add another app?"). The per-app list, its
   steps sheet (`SourceAutomationSheet`), `providers()` and `MessageRecipe.Trigger` removed.
1e. **Committed** carodo-ios `73681809` (feat/integrations, unpushed): Set Up, Try a Message, option C,
   H2, H4, audit fixes. Shared shortcuts (owner, 2026-12-02): Vietnam
   `aff0b280ac1a4c7aae63037913643de5` (VETC), elsewhere `8368e6883a394830b2275bac580b7e14` (Messages,
   a sample). Outside Vietnam Settings still hides Set Up (no parser there): the SMS link waits for one.
2. ~~H2, H4~~ built 2026-12-02, uncommitted with the Set Up work: Activity's empty state "No Payments
   Yet" with Set Up (over the List: a NavigationLink in a List draws as a row); `FAQTopic.payments`,
   four entries, at the foot of Set Up and in the FAQ only where `MessageRecipe.available()`.
3. ~~S3d~~ built, carodo-ios `54e45780` (owner, 2026-12-02: D1 `received_messages.vehicle_hash`
   in v4, D2 a plate's car takes a charge no drive of it passed; one generic `PlateReader`, not in
   VETCParser; a plate counts only after a vehicle word, so a bank reference never replaces it;
   a drive with no car takes the plate's car). Device check: a real VETC plate read, then learnt on a hand placing.
4. Device checks: matching on real drives (owner resets the app first), the model's Vietnamese and
   background run, the Garage's new Parking tile (not screenshotted).
5. Open risk: VETC's station names vs OSM (e.g. "Km133+770"): real messages wanted for aliases.

## 8. Decisions for the owner

1. Is an iPhone on iOS 27 available for the S0 spike? Do the VETC/ePass apps push a notification
   per passage (station, time, fee in its text)? Samples, redacted. For iOS 26 people: SMS
   path, or the import (S5) only?
2. Matching window and "in doubt, unmatched" acceptable?
3. **Decided (owner, 2026-12-01):** a matched receipt creates the toll expense automatically,
   with `trip_id`; no drive start from a toll notification (§5.8); linking a notification to a
   car is a later slice (§5.9).
4. **Decided (owner, 2026-12-01):** parsed fields only, no raw text.
5. **Decided (owner, 2026-12-01):** receipts stay on the device; the expense syncs through
   `vehicle_logs` (§5.4).
6. **Approved (owner, 2026-12-01):** the schema `v4_received_messages` (§5.4) and `ProcessMessagesIntent` (P6).
