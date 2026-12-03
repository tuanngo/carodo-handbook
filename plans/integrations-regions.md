# Integrations in any region: learnt and configured, not shipped per country

Status (2026-12-03): slice 1 shipped (carodo-ios `2c2e6040`, unpushed). Next: slice 2's audit
and plan, then the owner's approval, then code (`AGENT_WORKFLOW.md`). Owner's direction:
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

2. **Neutral reading.** `GenericPaymentReader` takes currency, separators, date order and time
   zone from the iPhone's `Locale` (the currency can be set once in Set Up). Debit by a sign or
   the person's `debit` words beside a short English list. The Vietnamese words become the
   defaults chosen for Vietnam's region. The model's instructions are neutral. Synthetic US and
   EU fixtures. Every Vietnam fixture still passes.
3. **Every region.** `MessageSource.available` gates on iOS 27+ only. Set Up outside a catalog
   region starts from pasting a message. The spec is updated.
4. **Learnt format from one sample.** "Test a Message" shows what it read, with the words around
   it. The person corrects the amount, the payee or the money-out word once, and that is kept as
   a stored format for that sender: anchors and positions, no free regex, never the message's
   text. It is read through `TransactionStage` like a catalog format.
5. **Noise learnt.** "Not a payment" on a received charge keeps a `noise` word for that sender.

## Rules that hold

No message text stored; fixtures synthetic or anonymised; in doubt nothing is made; a learnt rule
never overrides what the person chose (`classified_by` person); every tunable in its stage's
`Configuration`; no other app named in code, docs or the handbook.
