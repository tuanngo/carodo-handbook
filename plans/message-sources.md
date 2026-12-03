# Message sources: filter words, a source catalog, more sources

Status (2026-12-03): owner approved the order. **Pipeline v2 built** (2026-12-03, uncommitted, see
below); phase 3 still waits for real messages. Earlier: Phase 1 shipped (carodo-ios `2da79a88`), phase 2
shipped (`581a8c06`), and a generic debit reader behind filter words (`f410422e`); phase 3 waits
for real messages from ePass and banks. Insurance is deferred.

## Phase 1 — Filter words (shipped)

Words a message must hold to be read, set per iPhone in Payment Notifications (owner: named
"Filter words", not "Trigger words": Shortcuts' notification trigger already owns that name; kept
on this iPhone only, no iCloud, no `.carodo`). `MessageFilter` runs first in `MessageIntake`.
Any text may be a word, a plate too (owner, 2026-12-03), so the list lives in the Keychain on this
device only (`message-filter-words`; UserDefaults would go with the iPhone's backup); ADR 0023
records the exception. Chips with a remove tap; the page's fields share one focus. Spec:
carodo-ios `docs/specs/integrations.md#filter-words`.

Device check still required: the shortcut's automation with filter words set, in the background
(the Keychain item is readable after first unlock).

Deferred by the owner: "Only my cars" (drop charges whose plate hash is no garage car's; shown only
once a plate is linked, otherwise every charge would be dropped before the first is learnt).

## Phase 2 — One source catalog (shipped)

Today "which source" (`MessageRecipe`) and "how it is read" (`VETCParser`, named after one app) are
apart. Replace both with a bundled catalog, edited by no one but Carodo:

```swift
struct MessageSource {
    let id: String              // = received_messages.provider ("vetc"): never renamed
    let appName: String         // as Shortcuts / the sender names it
    let region: String          // "VN"
    let kinds: Set<Kind>        // VETC, ePass: [.toll]; a bank: [.fuel, .wash, .service, .parking, .toll]
    let words: [String]         // folded words that say a message is this source's
    let format: MessageFormat   // how the amount, time and place are read (patterns, as data)
}
```

Flow: filter words → source (sender + words) → format reads the transaction → kind: the source's
only kind, else `MessageRules` then the model, both limited to `source.kinds`. VETC becomes one
catalog entry; `VETCParserTests` must pass unchanged.

Built as planned: `MessageSource` (catalog, `MessageSource.all`), `MessageFormat` (regexes as
`@Sendable` closures returning `Regex<AnyRegexOutput>`, so the literals stay compile-checked),
`MessageSourceParser` (one parser for every source with a format). ePass is in the catalog with no
format, so it is not offered. Spec: carodo-ios `docs/specs/integrations.md#sources`.

## Phase 3 — More sources

ePass and banks once their real wording is known; each a catalog entry. Until then, with a filter
word set, `FilteredPaymentParser` reads any app's debit (amount and time, no place, the kind left to
the rules); its patterns were written on synthetic messages and need real samples to tune.
Still open: the Shortcuts automation with filter words, run in the background on a device. A new kind such as
`insurance` adds a stored raw value and an expense kind: a product decision first (owner, deferred).

## Pipeline v2 — any app, judged about a car (built 2026-12-03)

Owner, 2026-12-03: Carodo depends on no app's notifications. Every payment has the same shape
(amount with its unit, a time, words); read that first, then decide whether it is about a car
(a garage plate, a filter word, a source that names its kind, one kind's words, a plate; the
model only weakly), then the kind, then linking. A source's format only sharpens the reading.
Weak or unsure: `suggested`, with a hint to add a filter word.

Built in carodo-ios: `Core/Integrations/Pipeline/` (`MessagePipeline` of pluggable stages, each
declaring the facts it needs and gives, the order checked at init; `@concurrent` run), the generic
debit reader always on (`GenericPaymentReader`, `debit@1`, never an amount after a balance word),
`MessageNoise`, two-key duplicate check (`MessageDeduplication`, 10 min window for untimed
charges), the notification's `date` from the shortcut, `MessageDelivery` (Ready once a shortcut
ran). `v4_received_messages` changed in place (owner approved; the owner's iPhone reinstalls):
`notified_at`, `source` (was `provider`), `format_id`, `relevance`, `direction`,
`status_changed_at`; the charge index on `(amount, charged_at)`. Docs: carodo-ios
`docs/message-pipeline.md`.

Ideas taken from studying other ledgers (owner, 2026-12-03), recorded as Carodo's rules: stages
in a fixed order with a generic fallback after per-source formats; versioned formats; fixtures
from real, anonymised wording; one-time codes ignored unless money moved; balance-aware amount
picking; an exact and a near duplicate key; "exactly one, else nothing"; the automation's health
from a last-delivery time; the notification's date bound in the shortcut. Not taken: storing the
message text; a person-built format editor.

Still open:
- Real messages from ePass and two or three banks, anonymised, as fixtures; then their formats.
- Device check: does iOS 27's notification trigger give the shortcut a Date? If so, add `date`
  to the shared shortcut's dictionary.
- Built (2026-12-03, owner): filter words are a signal, never a gate; a word may name a kind
  ("PLX" → Fuel, `classified_by` person); Place Charge asks "Remember for Next Time?" after a kind
  the person named (UI idea from studying another ledger, in Carodo's terms). `plx` in the fuel rules.
- Built (2026-12-03, owner): longest filter word wins; the generic reader keeps the bank's content
  cut down to the payee (≤ 40 characters, no number over three digits); "Remember and Update
  Earlier"; the model held back while a drive records (`pending`, asked in the next on-screen
  enrichment pass after the drive, deleted if not about a car or after 7 days).
- Device check still required: a message during a recording drive stays hidden, then becomes a
  suggestion after the drive with the app open; CPU and heat with the model off the drive.
- Planned: "Add as filter word" on a suggested row; a warning when no message has arrived for days; refunds (`direction`).
