# System notifications: the first kind, a new Feed report reaches the operator (TD-8)

Status: **built and deployed (carodo-app `945da9a`, `0533c59`, `abda56e`, 2026-11-29); TD-8 closed by the owner.** D1–D7 as
approved. The first delivery waits for a report (technical-debt PV-58). Section 8 is later. Repository: `carodo-app` (`apps/api`).

## Brief

```text
Outcome:        Within 15 minutes of a new Feed report, the operator gets a short notification by
                email and/or Telegram, and a reminder when an open report nears 24 hours.
User story:     "I promise reporters a review within 24 hours; I want to hear about a report
                without remembering to run `task reports` every day."
Existing behaviour (files read):
  apps/api/src/services/feed/moderation.ts   report(): one row per App Attest key in `reports`,
                                             3 open reports hide the item; writes only an
                                             Analytics Engine event (`item.reported`, `item.hidden`)
  apps/api/src/routes/feed.ts                POST /v1/feed/items/{itemId}/report
  apps/api/src/jobs/scheduled.ts             jobs on HOURLY_CRON and FEED_CRON (*/15) under a lease
                                             in `job_states` (row upserted by the lease, cursor in
                                             `job_states.cursor`), `Promise.allSettled`: one failing
                                             job never stops another
  apps/api/migrations/0001_baseline.sql      `reports` (created_at, resolved_at, reason, …) and
                                             `reports_on_open` ON reports(created_at) WHERE resolved_at IS NULL
  apps/api/wrangler.jsonc                    three environments, no outbound service today
  docs/operations/moderation.md              the daily check; "notification by email is planned"
  linkto (~/code/linkto-so/linkto)           `lib/observability/telegram.ts` (one client, typed
                                             result, 5 s timeout, never throws),
                                             `shared/lib/webhooks/notify-url.ts`
                                             (`telegram://<token>@telegram?chats=<id>`),
                                             `founder-signal.ts` (fail-safe: never fails the request)
  Cloudflare Email Service docs (read 2026-11-29): `send_email` binding; Workers Free sends only
                                             to verified destination addresses (free, outside the
                                             quota); `destination_address` locks a binding to one
                                             recipient; errors thrown with a `code`
                                             (E_RATE_LIMIT_EXCEEDED, E_DAILY_LIMIT_EXCEEDED,
                                             E_EMAIL_SENDING_NOT_READY, …); `wrangler dev` simulates
                                             the binding (logs, sends nothing) unless `remote: true`
Owner decisions needed: D1–D6 below
Acceptance criteria: section 4
Non-goals:      notifications to members or reporters; an admin dashboard; acting on a report from the
                notification (keep/remove stay `task reports`); a contract or iOS change
Constraints:    P5, P9, Workers hygiene (AGENTS.md 7), C1, C10, C13, C14
Validation:     `task app:check`; staging: a report from a TestFlight build → notification on both
                channels within one quarter hour; a channel misconfigured → the other still
                arrives, the report request unaffected
Allowed scope:  apps/api (services/notifications/, jobs/scheduled.ts, wrangler.jsonc, env types,
                .dev.vars.example), docs/operations/{moderation,deploy,configuration}.md
Do not:         call a channel from the request path; put a username, vehicle name, note, item,
                account or key id in a notification; add a D1 migration
```

## 1. What the code does today

A report is a row in `reports` and an Analytics Engine data point. Nothing leaves the Worker; the
operator learns of it only by running `task reports ENV=production`. The app tells the reporter "We'll
review it within 24 hours" (`docs/operations/moderation.md`).

## 2. Proposal

### 2.1 The model: kind, actor, channel (general, not tied to reports)

One notifications module for every message the system sends about itself (owner, 2026-11-29):
the Feed's reports are its first kinds; later kinds (a job that keeps failing, an account erase
stuck, a backup quota near its limit) are a new `kind` and a new source, never a new module.
`Notification` is free in the backend (no DOM lib: `tsconfig.base.json` `lib: ["ES2024"]`; no
other use in `apps/` or `packages/`).

```ts
/** What happened, `<area>_<event>`; a persisted id (logs, `job_states.job`), never renamed. */
type NotificationKind = "feed_report" | "feed_item_hidden" | "feed_report_overdue";
/** Who caused it, as a class, never an identity. */
type NotificationActor = "guest" | "member" | "system";
/**
 * Who reads it, each with its own Telegram URL (one bot may serve both, two chats):
 * `ops` what must be acted on (moderation, health, the daily digest), `founder` product signals
 * (a username claimed, feedback), no kind yet. A user-facing audience (a push) is its own decision.
 */
type NotificationAudience = "ops" | "founder";
/** Where it goes; one module per channel, one client each. */
type NotificationChannel = "email" | "telegram";

interface Notification {
  kind: NotificationKind;
  actor: NotificationActor;   // feed_report: guest | member; feed_item_hidden, feed_report_overdue: system
  audience: NotificationAudience;
  count: number;              // events of this kind and actor in this digest
  facts: Record<string, number>;  // per kind, counts only (feed_report: one count per REPORT_REASONS value)
}

/** One source per kind family: reads what happened since a cursor, in bounded pages (C10). */
interface NotificationSource {
  name: string;               // `feed_report`: its job is `notify.<source>`, a cursor per channel inside it
  collect(env: Env, cursor: string | null, now: number): Promise<{ notifications: Notification[]; cursor: string | null }>;
}

type DeliveryResult =
  | { ok: true }
  | { ok: false; reason: "not_configured" | "network" | "refused" | "limited"; permanent: boolean };

interface NotificationSender {
  channel: NotificationChannel;
  send(digest: NotificationDigest): Promise<DeliveryResult>;  // never throws
}
```

A run builds one **digest** (a list of notifications) and gives it to each configured channel. The
formatter is shared: one plain-text body (Telegram, the email's `text`) and a minimal HTML twin (the
email's `html`), English only (operator-facing).

Example body:

```text
[Carodo production] 3 new reports
• 2 from guests, 1 from a member: spam 2, offensive_name 1
• 1 item hidden (3 reports)
• Oldest open report: 2 h
Review: task reports ENV=production
```

### 2.2 Delivery: a job, never the request

- **Why not in the request** (`waitUntil`, as linkto's founder signal): a provider outage, timeout
  or bad token would silently lose the notification, and the request would hold a subrequest it does not
  need. The report request stays exactly as it is: it never knows a channel exists.
- **Job `notify.feed_report`** on `FEED_CRON` (every quarter hour), one job per source sending to
  every configured channel; each channel keeps its own cursor (the last `(created_at, id)` it
  delivered) as JSON in the job's `job_states.cursor`. Channels in step read one page; a channel
  behind reads from its own cursor, so one failing never holds back or repeats the other. The lease
  upserts the `job_states` row and returns the cursor: **no D1 migration**. As built (carodo-app
  `945da9a`, `0533c59`, `abda56e`): reports younger than `SETTLE_MS` (1 min) wait for the next run,
  and every run's `job_runs` row and lease release are written in one batch per invocation.
- The run reads open reports with `created_at > cursor` through `reports_on_open` (C1; the partial
  index's `resolved_at IS NULL` is a literal, C5), capped at 200 rows per run (C10), grouped in
  memory by actor and reason; items hidden since the cursor are counted from those rows' items
  (an item crossing `HIDING_REPORTS`). Nothing new → nothing sent, no row written beyond the lease.
- **Cursor moves only on `ok`.** A transient failure (`network`, `limited`,
  `E_EMAIL_SENDING_NOT_READY`, Telegram 429/5xx) leaves it, and the next quarter sends the larger
  digest. A permanent refusal (bad token, `E_RECIPIENT_NOT_ALLOWED`, `E_SENDER_NOT_VERIFIED`) also
  leaves it and logs `notification.failed` with `permanent: true`, so a fix sends what was missed.
- **Overdue reminder** (`feed_report_overdue`): job `notify.feed_report_overdue` on `HOURLY_CRON`; open
  reports older than `OVERDUE_AFTER_MS` (20 h) and not yet reminded (`cursor` = the newest
  `created_at` reminded), so each report is reminded once.
- **A channel not configured** is skipped without a line (a default writes nothing, C13); a
  configured channel logs `notification.sent` or `notification.failed` with `channel`, `kind`, `count`,
  `errorKind`/`code`, never the body.

### 2.3 Channels

| Channel | Configuration | Cost |
|---|---|---|
| **Email** (Cloudflare Email Service) | binding `OPERATOR_EMAIL` in each environment with `destination_address` = the operator's verified address (the binding can mail no one else); var `NOTIFY_EMAIL_FROM` = `notify@carodo.app` (the domain onboarded in Email Sending, Cloudflare DNS); subject `[Carodo <env>] …` | $0 on Workers Free (verified destination, outside the quota) |
| **Telegram** | secret `OPS_TELEGRAM_NOTIFY_URL` for audience `ops` (later `FOUNDER_TELEGRAM_NOTIFY_URL` for `founder`) = `telegram://<bot token>@telegram?chats=<chat id>` (linkto's format and parser, copied, not imported: separate repos); `fetch` to `api.telegram.org`, 5 s timeout, `disable_web_page_preview` | free |

Locally the email binding is simulated (logged, not sent); Telegram is not configured in
`.dev.vars.example` unless the developer sets it. Staging gets its own subject prefix.

### 2.4 What a notification may carry (P5, P9)

Counts, reasons (the contract's enum), actor class, the environment, and the age of the oldest
open report in whole hours. **Never** a username, vehicle name, note, item id, account id or key
id: Telegram and the operator's mailbox are outside services, and the operator reads the details
with `task reports`. No time finer than the hour, and nothing ties a time to an account.

## 3. Files

| File | Change |
|---|---|
| `apps/api/src/services/notifications/notification.ts` | the types, `buildDigest(rows)` (pure), `formatDigest` (text + html) |
| `apps/api/src/services/notifications/email.ts` | `NotificationSender` over `env.OPERATOR_EMAIL.send`, mapping error `code` to `DeliveryResult` |
| `apps/api/src/services/notifications/telegram.ts` + `notify-url.ts` | the one Telegram client and the URL parser |
| `apps/api/src/services/notifications/run.ts` | `notify(env, source, sender, now)`: collect since the cursor, send, move the cursor on ok; `sources/feed-report.ts` and `sources/feed-report-overdue.ts` the first sources |
| `apps/api/src/jobs/scheduled.ts` | the jobs, added only for the channels configured |
| `apps/api/wrangler.jsonc`, env types, `.dev.vars.example` | `send_email` per environment, `NOTIFY_EMAIL_FROM`, the Telegram secret named as optional |
| `docs/operations/moderation.md`, `deploy.md`, `configuration.md` | notifications replace "planned"; setup (onboard the domain, verify the address, bot and chat id) |
| tests | `notification.test.ts` (digest grouping, nothing in → nothing out, no forbidden field in the body), `email.test.ts` / `telegram.test.ts` (each error mapped, never throws), `run.test.ts` (cursor moves only on ok, transient retried, permanent kept, two channels independent, 200-row cap, overdue once) |

## 4. Acceptance criteria

- A report creates no subrequest and no extra D1 statement in the request (the route's tests unchanged).
- With both channels configured, one new report sends one notification per channel within the next
  quarter hour; ten reports in a quarter send one digest per channel.
- A channel failing (network, refused, not ready) leaves its cursor; the next run sends what was
  missed; the other channel is unaffected; no job crash.
- An open report older than 20 h is reminded once per channel; a resolved one never.
- No notification body contains a username, vehicle, note or any id (a test builds a digest from rows
  carrying all of them and checks the body).
- Measured (C14): rows read and subrequests per run, quiet and with 200 reports; a quiet run is one
  indexed read per channel.
- Staging: a report from a TestFlight build arrives by email and Telegram.

## 5. Decisions for the owner

| ID | Decision | Recommendation |
|---|---|---|
| **D1** | New outside services (P6): Cloudflare Email Service and Telegram's Bot API | **Approve both**; email is the record, Telegram the fast nudge. Both optional per environment |
| **D2** | Latency: every quarter hour (existing `FEED_CRON`) or at once from the request | **Quarter hour**: reliable, retried, batched; 15 min is far inside the 24 h promise |
| **D3** | What a notification carries | **Counts, reasons, actor class only** (2.4); details stay in `task reports` |
| **D4** | Overdue reminder at 20 h | **Yes**, once per report, hourly job |
| **D5** | Sender and recipient | `notify@carodo.app` → the operator's own verified address; the binding locked to it (`destination_address`) |
| **D6** | Environments | **Production and staging**, staging prefixed `[Carodo staging]`; local simulated |
| **D7** | Kind ids: `feed_report` (snake, `<area>_<event>`) or `feed.report` (dots, like the Analytics Engine events `item.reported` and the log lines `job.crashed`) | **Snake** as the owner proposed; a kind is a persisted id, so chosen once |

## 6. Owner setup (outside the code)

1. Cloudflare dashboard → Email Service → Email Sending → Onboard `carodo.app` (adds SPF, DKIM,
   DMARC on `cf-bounce`); Email Routing → Destination addresses → verify the operator's address.
2. Telegram: a bot from BotFather, the chat id of the operator's chat;
   `wrangler secret put OPS_TELEGRAM_NOTIFY_URL --env production` (and staging).
3. After deploy, one report from a TestFlight build on staging.

## 7. Assumptions not checked

- Whether `send_email` counts as a subrequest (the docs do not say); either way a run sends at most
  one email and one Telegram message per job.
- The account's Workers plan; the plan works on Free (verified recipient) and Paid.
- `carodo.app` is on Cloudflare DNS (the API's routes suggest so).

## 8. Later, same module: a daily digest (not in TD-8)

A morning summary to the operator on Telegram (and email if wanted), as linkto's ops digest does,
reuses everything above: the senders, the formatter, the job with its lease and cursor. What it
adds is one source and one kind:

- Kind `system_daily_digest`, actor `system`, audience `ops`. Its source `daily_digest` is a
  snapshot of a day, not events since a cursor: its cursor is the last day sent (`2026-11-29`), so
  it sends once a day and a missed day is sent late, never twice.
- **No new cron trigger:** it runs on `HOURLY_CRON` and sends when the day it would report is
  finished and the operator's morning hour (`DIGEST_HOUR`, `Asia/Ho_Chi_Minh` 08:00) has passed.
- Facts, counts only, from indexed D1 ranges over the finished day (C1) and `job_runs`: accounts
  claimed and deleted, drives published, share links made and revoked, reports open / new / over
  24 h, items hidden, job failures by job name (`errorKind` only). Telegram's 4,096-character limit
  is cut at a code point, as linkto's formatter does; nothing in it is free text from a request.
- Which facts, and whether email gets it too, are decided when it is planned.
