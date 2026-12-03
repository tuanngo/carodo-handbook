# Integrations in any region: learnt and configured, not shipped per country

Status (2026-12-03): handoff for a new session. Owner's direction: Integrations should work in
other countries the way filter words already do, **by what the person configures and what Carodo
learns from them**, not by a data pack Carodo ships for each country. Not started: audit, plan,
owner's approval, then code (`AGENT_WORKFLOW.md`).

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

## Questions for the owner (ask before planning)

- Where a person's format is kept: the Keychain (like filter words, device only) or a table (a
  migration, P6)?
- Show Integrations in every region on iOS 27+, with only filter words and learnt formats?
- Which region to try first, and are there real messages from it (anonymised, fixtures only)?
- Does a learnt format ever leave the iPhone (iCloud, `.carodo`)? Today filter words never do.

## Rules that hold

No message text stored; fixtures synthetic or anonymised; in doubt nothing is made; a learnt rule
never overrides what the person chose (`classified_by` person); every tunable in its stage's
`Configuration`; no other app named in code, docs or the handbook.
