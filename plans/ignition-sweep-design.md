# Ignition Sweep (user-initiated start → Live expanded)

Short design. Status: approved (owner, 2026-11-25). Ships into `carodo-ios/docs/specs/drive-recording.md` with the code.

## Intent

A presentation-only “ignition” on the expanded Live `SpeedDial` after an **explicit, user-initiated** start: Copper arc sweeps the full 270° scale and returns while the floating Start spokes turn. Compact stays as today. Never invents a speed; never touches tracking.

## Goals

- Mint a one-shot in-memory ignition token only for starts we can treat as explicit user initiation (rules below).
- First open of Live expanded within **~10 s** of mint, while the journey is **not** under way, consumes the token and runs Ignition Sweep.
- During sweep: dial stays at quiet size (no temporary enlarge — sheet height must not jump); Copper
  fill 0% → 100% → 0% (~1 s); centre stays `–`.
- If the vehicle becomes under way mid-sweep → abort ignition and show **real** speed immediately.
- After sweep / abort / skip: presentation returns to today’s quiet/live rules.
- Compact: spokes only; **no** auto-expand. Token never persists. No replay on reopen, resume, or later expands.

## Non-goals / anti-goals

- No needle, glow, flash, or Brand3D reuse on this screen.
- No change to tracking architecture, session triggers, App Intent / Shortcuts contract, deep-link scheme, or persisted `start_trigger` **just to support this animation**.
- No fake or zero speed during ignition.
- Failure to avoid: sweep after Auto Mode / automation / recovery; or a token that fires long after the start.

## Who mints a token

| Start path | Token? | Reason |
|---|---|---|
| Manual Start in the app (floating button / Start panel → `DriveStart.manual`) | **Yes** | Explicit tap in Carodo |
| Auto Mode (`DriveStart.auto`) | No | Not user-initiated start of recording |
| Connected start (`DriveStart.connected`: app opened in a linked car) | No | Not an explicit Start action |
| Shortcut / `carodo://trip/start` / `StartDriveIntent` (`DriveStart.shortcut`) | **Only if** the path is already known to be user-initiated without new contract work; **today: No** | Same trigger covers CarPlay/Bluetooth Automations and a hand-run Shortcut; iOS does not give Carodo a reliable “human vs automation” bit on that intent. Prefer skipping over guessing |
| Background starts (Always / relaunch into recording) | No | Not an in-foreground Start gesture |
| Restored / recovered journey (launch recovery, backup restore into an active or past drive) | No | Not a new user start |
| Imported GPX | No | Not live start |

**Builder rule:** mint from the presentation layer when a start **outcome** is known and the trigger is allow-listed. Do not add fields to App Intents, deep links, or `trips.start_trigger` for this effect. If a future sure signal appears on an existing API, mint then; until then Shortcut stays out.

## Freshness and play

- Token: `{ startedAt }` (or equivalent) in process memory beside recording UI state — not in the session/recorder, not UserDefaults/Keychain/DB.
- Consume when expanded Live presents and: age ≤ ~10 s, not under way (`!phase.showsClock` / existing `isUnderWay`), Reduce Motion off.
- Otherwise clear / ignore: expired, already under way, Reduce Motion, session idle (Undo/finish), or non-minting start.
- One consume → one play. Reopen expanded later: no token → no sweep.

## Dial during sweep

- Thin presentation override on `SpeedDial` (builder picks smallest API): full diameter; Copper `filled` driven 0→1→0 independent of `speedMps`; figure forced to `–` (no unit); no peak mark.
- Real metrics keep updating underneath; early abort reads under way and exits override to live dial.
- 270° arc only; no needle / glow / flash.

## Constraints

- Spokes (~0.75 s) stay as today on idle→recording; sweep ~1 s should feel related, not hard-synced across layers.
- Presentation-only: no delay to GPS, tracking, `speedMps`, or phase transitions.
- Under way / early abort = existing panel meaning (`showsClock`), so Ready with noisy GPS does not jump to a live dial early (owner can override at approval).

## Approaches

| Approach | Trade-off | Choice |
|---|---|---|
| 1. Sweep only if expanded already open at Manual Start | Almost never fires with compact-first start | Rejected |
| 2. One-shot token; first expand within freshness window | Compact unchanged; dial visible when effect runs | **Accepted** (+ ~10 s + under-way guards) |
| 3. Auto-expand on start so sweep always shows | Breaks compact-first Manual Start | Rejected |
| A. Mint for every `.shortcut` | Automations would “ignite” with nobody looking / wrong moment | Rejected |
| B. Extend App Intent / trigger taxonomy to split human vs automation | Contract / P6 change for a cosmetic | **Rejected** (owner: do not change tracking or App Intent contract for animation) |
| C. Mint only when user-initiated is certain; today = in-app `.manual` only | Misses some Shortcut taps; never false-positive on Automation | **Accepted** |

## Left to the builder

- Exact token type/host (`AppState` / `DriveFlow` / small presentation helper).
- `SpeedDial` parameter shape and ~1 s easing.
- Wire mint at successful Manual Start outcome only (and a future allow-listed sure path if one already exists — audit at implement time; do not invent one).
- Spec update in `docs/specs/drive-recording.md` when shipping; tests for mint allow-list, freshness both sides, Reduce Motion, one-shot consume, early abort to real speed, no mint on auto/connected/shortcut/recovery.
