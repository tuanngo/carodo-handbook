# Drafts

Specs and designs for features that have no code yet. Use the spec template in
[`carodo-ios/docs/specs/README.md`](../../carodo-ios/docs/specs/README.md#template). The change that
adds a feature's first code moves its draft to `carodo-ios/docs/specs/<feature>.md`; delete it
here in the same step.

| Draft | Feature |
|---|---|
| [`achievements.md`](achievements.md) (Ready; file name = Milestones catalogue) | Cumulative medal catalogue (`CarodoMedal`): Road Miles, Faithful Car, Provinces; no points/levels. Faithful Car Vehicle Detail UX: [`../plans/faithful-car-vehicle-detail.md`](../plans/faithful-car-vehicle-detail.md) |
| [`passport-achievements.md`](passport-achievements.md) (Catalogue **Accepted**; core wave plan [`../plans/achievements-core-wave.md`](../plans/achievements-core-wave.md)) | Illustrated Achievements: 9 stable ids; first enable `two_ways` + `province_run` only; enrichment/research gated; Full Circle spike before unlock; ios spec: [`carodo-ios/docs/specs/achievements.md`](../../carodo-ios/docs/specs/achievements.md) (Ready, not built); ADR 0013 amended |
| [`badge-ledger.md`](badge-ledger.md) (Approved) | Badge unlock ledger and instance state, per-field merge rules for iCloud, explicit publishing through the outbox, contract and D1 changes, vehicle archive |
| [`passport-v2.md`](passport-v2.md) (Draft) | Driving Passport V2: identity, Footprint, Places Visited, highlights and milestones on one achievement engine, Rhythm strip, Garage preview; four slices |
| [`footprint-explorer.md`](footprint-explorer.md) (Draft) | Footprint Explorer: a full-screen dark history map from the Passport with periods, layers, a three-figure summary and the history glow; the Passport's Footprint as an editorial section |
| [`weather.md`](weather.md) (Draft) | Weather on a drive: looked up after saving (start, end, hourly) with WeatherKit, shown on the detail page and the share card; blocked on the paid developer account |
