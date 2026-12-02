# Message sources: filter words, a source catalog, more sources

Status (2026-12-03): owner approved the order. Phase 1 shipped (carodo-ios `2da79a88`), phase 2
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
