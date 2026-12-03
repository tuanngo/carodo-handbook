# Integrations in any region: learnt and configured, not shipped per country

Status (2026-12-03): slices 1 to 5 shipped (carodo-ios `2c2e6040`, `fe26c893`, `dabc99d2`, `992bb885`, `42b883da`, unpushed; the copy of slices 4 and 5 is a draft the owner rewrites after trying it). Next: the device checks, then what the owner picks. Owner's direction:
Integrations should work in other countries the way filter words already do, **by what the
person configures and what Carodo learns from them**, not by a data pack Carodo ships for each
country.

## Where things stand (carodo-ios `6b6877c4`, unpushed)

Read first: carodo-ios `docs/message-pipeline.md`, `docs/specs/integrations.md`,
`Core/Integrations/` (+ `Pipeline/`), ADR 0023.

- One pipeline for any app: filter words → noise → source → transaction (a catalog source's
  format, else `GenericPaymentReader`) → plate → kind by words → kind by the model → verdict.
  Stages are pluggable and declare the facts they need and give.
- Already region-free and person-driven: filter words as signals, a word naming a kind (longest
  wins), a plate of any country marked by the person and given its car ("Which Car",
  `vehicle_links` kind `filter_word`), "Remember for Next Time" (and earlier charges) after a kind
  the person named, the model held back while a drive records (`pending`).
- Region-gated: `PlateFormat` (Vietnam only, picked by the iPhone's region at the composition
  root), `MessageSource+Catalog` (VETC, ePass), Settings shows Integrations only where a source
  exists in the region (`MessageSource.available`) and on iOS 27+.
- Still Vietnam's, hard-coded:
  - `GenericPaymentReader`: VND, a minus before the amount, `dd/mm/yyyy` and `hh:mm`, Vietnam's
    time zone, the content labels "ND:" / "Nội dung:", the bank words dropped from the content.
  - `MessageNoise`: Vietnamese and English words (codes, promotions, notices, top-ups, money moved).
  - `MessageRules`: Vietnamese brands and words per kind.
  - `AppleIntelligenceMessageKindModel` instructions: "often in Vietnamese without accents".
- Not yet proven: UI screenshots (Light/Dark, xxxLarge, Vietnamese) of the filter words row and
  the remember alert; the device checks in `plans/message-sources.md`.

## The idea to work out

1. **The reading comes from the device and the person, not a country table.**
   - Currency, decimal and grouping separators, date order: from the iPhone's `Locale`, with
     the person able to set the currency once in Set Up. An amount is a number next to that
     currency's code or symbol, before or after it.
   - Debit or credit: a sign, or words the person confirms. Carodo ships a short neutral list
     (English) and learns the rest (below).
   - Time zone of an untimed or zone-less time: the iPhone's.
2. **Learnt from one sample** (the "Test a Message" box grows into it): the person pastes a real
   payment notification, Carodo shows what it read (amount, time, payee) with the words around
   them, the person corrects what is wrong once ("this is the amount", "this is the payee", "this
   word means money left"), and Carodo keeps that as a **person's format** for that sender: data,
   local, never the message's text. The same shape as a catalog `MessageFormat`, so the pipeline
   reads it with the existing `TransactionStage`. Bounded: no free regex typed by the person;
   anchors and positions only.
3. **Noise and kind words learnt the same way:** "Not a payment" on a received charge teaches a
   noise word for that sender; "Remember for Next Time" already teaches kind words.
4. **What Carodo still ships:** the pipeline, a neutral English default, the Vietnam data as the
   first set of defaults (kept, so nothing regresses here), plate formats and sources where real
   messages exist. Settings shows Integrations wherever iOS 27's notification trigger exists, not
   only where a source does.
5. **The model's instructions** neutral (any language); it stays a suggestion.

## Decisions (owner, 2026-12-03)

- **Kept in the Keychain, this device only.** No table, no migration. A format is a few hundred
  bytes; the item is `AfterFirstUnlockThisDeviceOnly`, so the intent reads it while the iPhone is
  locked, like the database.
- **One Keychain item for everything the person teaches Integrations**, the existing
  `message-filter-words` (a Keychain key is data and is never renamed: iOS invariant 8). It holds
  one document: the words and the formats per sender. The list saved today (a plain
  `[FilterWord]` array, and the older plain strings) still reads. Not one item per kind of lesson.
  Every item costs a read per message, outlives the app's removal and is one more name kept
  forever.
- **A word has one `role` instead of the `isPlate` flag:** `car` (about a car, with an optional
  `kind`), `plate`, `noise` (not a payment), `debit` (money out). A new kind of lesson is a new
  role, never a new field or item. A saved word with `isPlate: true` reads as `plate`. The Filter
  Words screen shows `car` and `plate` as today. `noise` and `debit` come from correcting a
  message, and the person can review and remove them.
- **Never leaves the iPhone:** no iCloud, no `.carodo`, as filter words today.
- **Integrations shows in every region on iOS 27+**, not only where a catalog source exists.
- **No region first:** the neutral reading (the iPhone's `Locale`, a short English list) comes
  first, tested on synthetic messages in common formats (US, EU). Vietnam's data stays as the
  first set of defaults, so nothing regresses here.
- Not a reference: shipping a regex template per bank as bundled data. Useful from it: a format
  is Codable data, compiled into a reader at run time. `MessageFormat` holds regex closures today
  and cannot be stored as it is.

## Slices (each its own audit, plan and approval)

1. **Shipped (`2c2e6040`). One document, words with a role.** `FilterWord.role` replaces `isPlate`. The item holds a
   document (`words`, room for `formats`), and the saved array and plain strings still decode.
   Damaged-input tests. No behaviour change on screen.
   **Audit (2026-12-03, carodo-ios `6b6877c4`):**
   - One Keychain item already: `FilterWordsStore`, account `message-filter-words`, a JSON array
     of `FilterWord {text, kind?, isPlate}`. An older array of strings still decodes.
   - Writers: `FilterWordsModel.save(_:)` writes back the whole list the screen holds.
     `FilterWordsStore.remember` (from Place Charge) reads the list, changes it and writes it.
     Reader: `DependencyContainer.messageIntake`, once per message.
   - **Defect:** `words` returns `[]` for both "nothing kept" and "could not read" (a Keychain
     failure or damaged bytes). `remember` then writes `[]` plus one word over a list it could not
     read, and every earlier word is lost. With a document that also holds formats and words of
     other roles, `FilterWordsModel.save` writing its own list would drop the rest too.
   - **Gap:** Erase Data on This iPhone deletes the identifier hash key but not this item, and it
     can hold a plate in readable form typed by the person.
   - `isPlate` is used only through `plateKey` (`FilterWordsStage`, `FilterWords`,
     `FilterWordsModel`) and in tests.

   **Plan:**
   - `FilterWord.Role` (`car`, `plate`; stored raw values, iOS invariant 8) replaces `isPlate`.
     `kind` only for `car`. `noise` and `debit` are added by the slices that use them, never as
     unused cases. A word decodes `role`, else `isPlate` (true → `plate`), else `car`. A word whose
     role this build does not know is skipped, never the whole list.
   - `FilterWordsDocument {version, words}`, written as an object; it reads the document, the old
     array of words or the old array of strings.
   - The store: `load() throws` tells absent (empty document) from failed (throws).
     `update(_:)` loads, changes, writes, and never writes over what it could not read. `add`,
     `remove` and `remember` go through it. `save([FilterWord])` goes. The pipeline's `words`
     still falls back to none on failure: a signal less, never a wrong fact.
   - `FilterWordsModel` adds and removes one word through the store, never writes back its whole
     list.
   - Erase Data on This iPhone deletes the item (owner's call).
   - Tests (`FilterWordsStoreTests`): the document, the old array with `isPlate`, the old strings,
     an unknown role skipped, damaged bytes make `load` throw and `update` leave the item as it
     was. Existing tests move from `isPlate: true` to `role: .plate`.
   - Docs: `docs/specs/integrations.md#filter-words` (the document, roles); `specs/settings.md`
     and `privacy.md` for the erase.
   - Nothing on screen changes. No schema, API, entitlement or dependency change.

2. **Shipped (`fe26c893`). Neutral reading.** `GenericPaymentReader` takes currency, separators, date order and time
   zone from the iPhone's `Locale` (the currency can be set once in Set Up). Debit by a sign or
   the person's `debit` words beside a short English list. The word lists stay English plus
   Vietnamese in every region (owner, 2026-12-03). The model's instructions are neutral. Synthetic US and
   EU fixtures. Every Vietnam fixture still passes.

   **Audit (2026-12-03, carodo-ios `2c2e6040`):**
   - `GenericPaymentReader` (`debit@1`) is Vietnam's in every part:
     - **Debit:** only a minus before the amount. Messages in English usually have no minus
       ("You spent $12.50 at …", "Purchase of EUR 12,50").
     - **Currency:** `VND|VNĐ|đ|d` after the amount, fixed `"VND"`. A symbol before the amount
       ("$12.50") is never read.
     - **Amount:** `Int(digits only)`, right for VND only. "$12.50" reads 1250 by chance; "$12"
       reads 12 where the minor unit is 1200; "12,50 €" is unread. `Money.fractionDigits` and
       `Money.defaultCurrency` already exist and are reused.
     - **Time:** `dd/mm/yyyy` with `hh:mm`, the zone fixed to Asia/Ho_Chi_Minh. A US
       `mm/dd/yyyy`, `dd.mm.yyyy`, `yyyy-mm-dd` and `h:mm PM` are unread or misread.
     - **Payee:** only after "ND:" / "Nội dung:". English writes "at <payee>".
   - `MessageNoise`, `MessageRules`, `contentNoise`: folded word lists, Vietnamese and English mixed.
     They apply everywhere today and cost nothing elsewhere.
   - The model's instructions say "often in Vietnamese without accents".
   - `MessageReaders.all` is a static list holding `GenericPaymentReader()` with its default
     configuration. Nothing from the iPhone's `Locale` reaches it.
   - Skills: pure parsing on value types, no concurrency or SwiftUI change; swift-concurrency-pro
     and swiftui-pro are run again on the diff in review.

   **Plan:**
   - `GenericPaymentReader.Configuration.init(locale:)`, built at the composition root
     (`DependencyContainer.messageIntake`) from `Locale.current`; tests pass a locale.
     - **Currency:** the iPhone's (`Money.defaultCurrency`) with its symbols (`$`, `€`, `₫`/`đ`
       for VND), before or after the amount. Any ISO 4217 code written beside an amount is read
       as that currency too (a Vietnamese debit on a phone set to another region).
     - **Amount:** separators judged by the currency's `Money.fractionDigits`: the last separator
       followed by exactly that many digits is the decimal mark, every other one groups. Whole
       units scale to the minor unit. The amount is bounded (`VehicleLogEntry.maxAmount`), never
       a trapping conversion.
     - **Debit:** a minus before the amount, or a debit word near it ("spent", "purchase", "paid",
       "debited", "charged", "payment of", and the Vietnamese ones). A credit word ("received",
       "refund", "deposit", "cong", "nhan") or `+` makes it no payment. The person's `debit` words
       come with slice 4, where they are taught.
     - **Time:** day-first or month-first from the locale's short date pattern; `yyyy-mm-dd`
       always; `/`, `.` or `-` between parts; 24-hour or `AM/PM`. A time written without a zone
       is the iPhone's zone. An impossible day stays nil (the time received stands in), as today.
     - **Payee:** after a content label ("ND:", "Nội dung:") or after "at" / "tai" up to the next
       "on" / date / end of the sentence, cut as today.
   - All word lists stay together in every region: English plus Vietnamese, folded (owner,
     2026-12-03: a Vietnamese person with the iPhone set to another region still reads their
     banks). Each stays in its stage's `Configuration`.
   - `formatID` becomes `debit@2`: what it reads changed. Rows already stored keep `debit@1`.
   - The model's instructions say "in any language, perhaps without accents".
   - Tests: every Vietnamese case of `GenericPaymentReaderTests` unchanged and passing. Synthetic
     US cases (`$12.50`, `$12`, `12/03/2026 2:28 PM`, "at SHELL 123") and EU cases (`-12,50 EUR`,
     `1.234,56 €`, `03.12.2026 14:28`). Bounds: a huge amount and too many decimals are no payment.
     A VND debit on a US locale.
   - Docs: `docs/message-pipeline.md` (stage 4), `docs/specs/integrations.md` (reading any app).
   - Not in this slice: the currency set by the person in Set Up (slice 3, with the screen).
   - Nothing on screen changes. No schema, API, entitlement or dependency change.
3. **Shipped (`dabc99d2`). Every region.** `MessageSource.available` gates on iOS 27+ only. Set Up outside a catalog
   region starts from pasting a message. The spec is updated.

   **Audit (2026-12-03, carodo-ios `fe26c893`):**
   - The gate `MessageSource.available()` (the iPhone's region has a catalog source with a format,
     and iOS 27+) is read in four places: the Settings Integrations section
     (`SettingsView`), Set Up from Received Messages' empty state (`AppDestination`, `canSetUp`),
     the FAQ's Payment Notifications topic (`FAQCatalog.topics`, through `AppDestination`), and
     its doc comment in `MessageActivityView`. Nothing else uses it.
   - **Settings → Currency already exists** (`CurrencyPreference` in `AppState`: Automatic follows
     the region, or a code from a short list). The reader takes the locale's currency instead and
     ignores it. No new currency setting in Set Up: the existing one is reused.
   - Copy written for Vietnam or no longer true:
     - `filter.footer` "such as PLX or your plate": PLX is a Vietnamese brand.
     - `paymentsAnotherApp.answer` "Carodo reads only payments from apps it knows": wrong since any
       app's debit is read, in every region.
     - The rest (Set Up steps, the privacy note, the other answers, the empty state) names no
       country.
   - The Set Up page already has Test a Message below Filter Words. A page reordered for regions
     without a source is left out: the order is the same everywhere.
   - Specs: `specs/settings.md` item 4 ("only in a region with recipes", "Toll Notifications"),
     `specs/integrations.md#settings--integrations` (region `VN`).
   - Skills: swiftui-pro for the two views touched (only their gate changes), run again on the diff.

   **Plan:**
   - `PaymentNotifications.isAvailable(hasNotificationTrigger:)` in `Core/Integrations`: iOS 27+
     only. It replaces `MessageSource.available()` at the four places. `MessageSource.available`
     and its region filter go; its tests move to the new type.
   - The reader's currency is Settings → Currency (`currencyPreference.resolved(in: .current)`),
     passed by `DependencyContainer.messageIntake` (`Configuration(locale:timeZone:currency:)`).
     Automatic stays the locale's.
   - Copy, English and Vietnamese:
     - `filter.footer`: "Words that say a message is for your car, such as a fuel brand or your
       plate. Messages without them are still read. Changes are saved automatically." /
       "Những chữ cho biết tin nhắn là của xe bạn, như tên hãng xăng hay biển số. Tin không có
       chúng vẫn được đọc. Thay đổi được lưu tự động."
     - `paymentsAnotherApp.answer`: "… and choose one more. Carodo reads payments from any app and
       keeps only those for your car." / "… rồi chọn thêm. Carodo đọc thanh toán từ mọi ứng dụng
       và chỉ giữ những khoản cho xe của bạn."
   - Specs: `settings.md` item 4 and `integrations.md#settings--integrations` say every region on
     iOS 27+; the currency follows Settings → Currency.
   - Tests: the gate (iOS 26 hidden, 27 shown, any region), the reader given a currency.
   - Screenshots (a simulator of the session's own, region set to the US): Settings with
     Integrations, Set Up with the new footer, the FAQ answer; Light and Dark, xxxLarge,
     Vietnamese, on the iOS 27.2 runtime already installed.
   - No schema, API, entitlement or dependency change.
4. **Shipped (`992bb885`), as words with a role (owner, 2026-12-03). Learnt format from one sample.** "Test a Message" shows what it read, with the words around
   it. The person corrects the amount, the payee or the money-out word once, and that is kept as
   a stored format for that sender: anchors and positions, no free regex, never the message's
   text. It is read through `TransactionStage` like a catalog format.
   **Audit (2026-12-03, carodo-ios `dabc99d2`):**
   - **A per-sender format cannot be taught from Test a Message:** a pasted message has no
     sender (`IncomingMessage.sender` is nil; only the shortcut's JSON carries one). Keyed by
     sender, a lesson made in Set Up would never apply to the shortcut's messages, or the person
     would have to name the app by hand.
   - **What the generic reader misses is mostly words, not shapes** (`debit@2`): it already finds
     an amount beside a currency, any separator, any day order and any zone. It misses three things
     a person can point at:
     - money out written in another language ("Abbuchung", "Lastschrift");
     - an amount with no currency beside it ("Betrag: 12,50", "So tien 500.000");
     - the payee after a label it does not know ("bei", "Empfänger:", "Merchant:").
   - Those three fit slice 1's document as **roles of a word**, not a stored format:
     `debit`, `amountLabel`, `payeeLabel`. A word is region-free, needs no sender, applies at once
     to the shortcut's messages, and is bounded by design (no regex typed, no message text kept).
     `MessageFormat` (regex closures) stays the catalog's, and nothing new is compiled from data.
   - `MessageTryModel.Outcome.notRead` folds "no payment found" and "a payment, nothing says it is
     about a car" into one. Teaching applies to the first; filter words already answer the second.
     The pipeline returns only a row or nil (`MessagePipeline.run`), with no reason.
   - `MessageTrySection` (200 lines) shows the outcome; a teaching flow is a view of its own
     (AGENTS.md, Files and views).
   - Skills: swiftui-pro and swift-concurrency-pro before the UI is written and again on its diff
     (the flow keeps an `async` read and its generation check).

   **Plan (the owner writes the final copy once the UI is in place, 2026-12-03):**
   - **Roles:** `FilterWord.Role` gains `debit`, `amountLabel`, `payeeLabel` (stored raw values).
     Folded, 1 to 3 words, letters only, at most 100 words per role (`FilterWordsDocument`
     configuration: the Keychain item stays a few KB). Slice 5 adds `noise` the same way.
   - **Reader:** `GenericPaymentReader.Configuration` takes the person's words beside its own:
     `debit` joins `debitWords`; an amount right after an `amountLabel` is read without a currency,
     in Settings → Currency; a payee is read after a `payeeLabel` like after "ND:". The composition
     root passes them from `FilterWordsStore` (`messageIntake`, built per message, so a lesson
     applies to the next one).
   - **Why not read:** `MessagePipeline` returns the stage that dropped a message.
     `MessageTryModel.Outcome` splits `notRead` into `noPayment` (offers **Teach Carodo**) and
     `notAboutCar` (points to Filter Words). A row that was read also offers **Not Right?**.
   - **Lesson, pure, in Core** (`MessageLesson`, tested): from the message's words and the word the
     person tapped, the label it teaches: for the amount, the 1 to 3 words right before it (no
     number, no currency); for the payee, the words right before where it starts; for money out,
     the tapped word itself. A tap on a number for a label, or a label already known, teaches
     nothing.
   - **Teach sheet** (`MessageLessonSheet`, its own view and model): the message as tappable word
     chips, three steps: the amount, where the payee starts, the word that says money left (each
     skippable). Below, what Carodo would now read, recomputed after each tap. **Save** keeps the
     words through `FilterWordsStore.update`. Nothing of the message is kept.
   - **Review:** Filter Words lists the taught words under their role, removable like any word
     (the chip shows the role). The car and plate words stay as today.
   - Tests: the reader with each role (synthetic German and Vietnamese cases), `MessageLesson`
     (a label of 1 to 3 words, a number tapped, a known label, the bounds), the outcome split, the
     document with the new roles (a build without them skips them alone).
   - Docs: `specs/integrations.md` (Test a Message, teaching, roles), `message-pipeline.md`
     (stage 4 reads the person's words).
   - Screenshots of the sheet and the outcome (Light, Dark, xxxLarge, Vietnamese), draft copy in
     English and Vietnamese for the owner to rewrite.
   - No schema, API, entitlement or dependency change.

5. **Shipped (`42b883da`). Noise learnt.** Taught in Test a Message, not on a received charge (owner, 2026-12-03); a taught word wins over "money moved" (owner, 2026-12-03).
   **Audit (2026-12-03, carodo-ios `992bb885`):**
   - **A received charge cannot teach a word:** `received_messages` keeps no message text, only
     the sender, the place written (`placeText`), the amount and what was read. The word that says
     "not a payment" (a promotion, a cashback, a code) is gone by the time the person sees the row.
   - **Neither field left is a sound noise word:**
     - the sender (an app's name, an SMS sender) also sends the real debits: "not a payment for
       this sender" would drop every later charge from the same bank;
     - the place ("PLX", a station) is the signal a real charge is kept by: as noise it would drop
       the next fuel charge.
   - **Where the text still is:** Test a Message. A message read wrongly as a charge reaches
     `MessageTryModel.Outcome.read`, and the slice 4 lesson sheet already turns a pasted message
     into tappable words, keeps only the word, and previews the result.
   - `MessageNoise` is shipped words in four lists; `topUps` wins over everything, `moved` ("da
     tru", "debited") overrides codes, promotions and notices. `NoiseStage()` is built without the
     person's words (`MessagePipeline.standard`); `TaughtWords` has no noise.
   - A wrong row is already removable: swipe → Delete in Payment Activity.

   **Plan:**
   - **Where:** taught in Test a Message, not on a received row. A message that was read offers
     **Not a Payment? Teach Carodo** beside **Not Right?**. The received row keeps its Delete; no
     new action there (it has nothing to learn from).
   - **Role:** `FilterWord.Role.noise` (stored raw value `noise`), taught like `debit`: the tapped
     word, letters only, at least 3, folded, at most 100 (`FilterWordsDocument.taughtPerRole`);
     never a car signal (`marksCar` stays `car`/`plate`).
   - **Rule:** a taught noise word drops the message like a top-up, before any "money moved" word
     (the person said so for this wording).
   - **Pipeline:** `TaughtWords.noise`; `MessageNoise.Configuration.taught`; `NoiseStage` takes it;
     `MessagePipeline.standard(taught:)` and `messageIntake` pass `FilterWordsStore().words`, so
     the next message applies it.
   - **Sheet:** `MessageLessonModel` gets a goal: `.read` (slice 4's three steps) or `.ignore` (one
     step: tap the word that says it is no payment). The preview for `.ignore` says whether Carodo
     would still keep a charge from this message. Save through `FilterWordsStore.teach`.
   - **Review:** Filter Words lists noise words with their role, removable.
   - A charge already kept stays until the person deletes it (its text is gone; nothing to re-check).
   - Tests: `MessageNoise` with a taught word (beats "money moved"; absent, nothing changes), the
     lesson's noise word, the model's `.ignore` goal and preview, the document with `noise`
     (an older build skips the word alone).
   - Docs: `specs/integrations.md#teaching-carodo`, `message-pipeline.md` stage 2. Draft copy
     (owner rewrites), screenshots (Light, Dark, xxxLarge, Vietnamese).
   - No schema, API, entitlement or dependency change.

## Rules that hold

No message text stored; fixtures synthetic or anonymised; in doubt nothing is made; a learnt rule
never overrides what the person chose (`classified_by` person); every tunable in its stage's
`Configuration`; no other app named in code, docs or the handbook.
