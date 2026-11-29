# Ops alerts: a silent cron, a broken channel, a cron near its limits

Status: **built (owner approved D1–D6, 2026-11-29; D4: Workers Paid, shared with the owner's other
Workers).** carodo-app `f13b863`. Open: the owner picks the heartbeat provider and sets
`OPS_HEARTBEAT_URL` in production; the staging checks in the brief. As built, two changes from
section 2: no Analytics Engine event for a near limit (`EVENTS` holds product events; the log line
and the daily notice carry it), and R2 calls are counted too (`account.erase` lists and deletes).
Measured: 6 D1 queries a quiet quarter hour, 9 a quiet hour, no other subrequest. Repository:
`carodo-app` (`apps/api`). Follows `notifications.md` (built: carodo-app `945da9a`, `0533c59`,
`abda56e`) and closes the three gaps its review left: nothing told the operator when the cron
stopped, when a notification channel stopped delivering, or when an invocation neared the
platform's limits.

## Brief

```text
Outcome:        The operator hears (1) when the api's cron has not completed for two hours,
                (2) when the email or Telegram channel stops delivering, on the other channel,
                once, and once more when it recovers, (3) when one cron invocation comes near the
                Workers subrequest or D1 query limit.
User story:     "Notifications only help if I learn when they stop working."
Existing behaviour (files read):
  apps/api/src/jobs/scheduled.ts        runScheduled: jobs under a lease (`RETURNING cursor`),
                                        allSettled, then one batch of job_runs rows + lease releases
  apps/api/src/services/notifications/  run.ts notify(): a page per distinct channel cursor,
                                        per-channel cursors as JSON in job_states.cursor, a refusal
                                        logs `notification.failed` {permanent} and keeps the cursor
                                        channels.ts configuredChannels/senderFor; telegram.ts uses
                                        the global fetch; email.ts the send_email binding
  apps/api/src/lib/observability/       log.ts logEvent; analytics.ts writeEvent (Analytics Engine)
  linkto (~/code/linkto-so/linkto)      workers/cron.ts: pingHeartbeat (OPS_HEARTBEAT_URL, GET,
                                        5 s timeout, after every hourly run, production only);
                                        recordUsage: statements and subrequests per invocation,
                                        warn thresholds, an ops event and a log line when near;
                                        lib/platform/invocation-usage.ts: a Proxy over D1 and a
                                        patched global fetch, scoped by AsyncLocalStorage
  Cloudflare limits (read 2026-11-29):  Workers "Subrequests per invocation 50 (Free) / 10,000
                                        (Paid)"; "a subrequest is any request a Worker makes using
                                        the Fetch API or to Cloudflare services like R2, KV, or D1";
                                        D1 "Queries per Worker invocation 50 (Free) / 1000 (Paid)",
                                        "a db.batch() call counts as a single query"; Cron CPU
                                        10 ms (Free), 30 s default (Paid); Cron duration 15 min
Owner decisions needed: D1–D6 below
Non-goals:      a status page; paging or phone calls; alerts to anyone but the operator; CPU time
                measured inside the Worker (not observable there: the dashboard's Cron Events show it)
Constraints:    P5, P9 (alerts carry no account, item or key id, no free text from a request),
                C4, C10, C13, C14; no D1 migration
Validation:     `task app:check`; staging: break the Telegram URL → one email says so, fix it →
                one "recovered"; stop the cron (deploy without triggers) → the heartbeat provider
                alerts after its grace period
Allowed scope:  apps/api (jobs/scheduled.ts, services/notifications/, lib/platform/, wrangler.jsonc,
                env.d.ts, .dev.vars.example), docs/operations/{configuration,deploy,moderation,cost}.md
Do not:         patch the global fetch; write a row per invocation for usage; alert more than once
                per episode
```

## 1. What the code does today

- The cron runs; nothing outside the Worker notices if it stops (a broken deploy, triggers removed,
  an account problem). `job_runs` shows it only to someone who looks.
- A channel that refuses (bad token, unverified recipient) logs `notification.failed` every run and
  keeps its cursor. Nobody reads the logs; the other channel keeps working and says nothing.
- No count of D1 queries or subrequests per invocation. Today's worst quarter hour is small
  (`feed.release` pages, `notify.feed_report` ≤ 2 page reads + 1 batch + 2 sends, the lease per
  job, one final batch), but `account.erase` and `prune.*` scale with data, and on Workers Free a
  51st subrequest is refused, failing whatever job asks for it.

## 2. Proposal

### 2.1 Heartbeat (dead man's switch)

- Optional secret `OPS_HEARTBEAT_URL`, production only, declared like `OPS_TELEGRAM_NOTIFY_URL`
  (`env.d.ts`, out of `secrets.required`). Unset or empty: no ping.
- At the end of every **hourly** invocation, after the final batch: one `GET` with a 5 s timeout
  (linkto's `pingHeartbeat`). A failed ping logs `cron.heartbeat.failed` once, never throws.
- **Pinged only when the ops alert path works:** the invocation finished, no job crashed, and at
  least one configured notification channel is not failing (2.2). Otherwise it stays silent, so
  the provider alerts (by its own email or app) in exactly the case Carodo cannot.
- The provider is set to expect a ping every hour with a grace of one hour: two missed hourly runs
  alert. It receives a bare request: no body, no query, nothing about Carodo's data.

### 2.2 A channel stops delivering

- State in the `notify.feed_report` job's cursor JSON, beside the channel cursors (no migration):
  `{"email":"…","telegram":"…","failing":{"email":{"since":1764…,"reason":"refused","alerted":true}}}`.
- In `notify()`: a refusal sets `failing.<channel>.since` (kept if already set) and its reason; an
  ok clears it.
- **Alert once per episode,** on every other configured channel that is not failing, in the same
  run: kind `system_channel_failing` (actor `system`, audience `ops`) when the failure is
  `permanent`, or when a transient one has lasted `CHANNEL_FAILING_AFTER_MS` (1 h); then
  `alerted: true`. When the channel delivers again: one `system_channel_recovered` and the entry
  is removed.
- Body: `[Carodo production] Email is not delivering (refused, since 14:00 UTC). Reports still go
  to Telegram.` The reason is our own enum (`refused`, `limited`, `network`), never a provider's
  message; the time is in whole hours, which is all the operator needs.
- Only `notify.feed_report` keeps this state (the quarter-hour job); `notify.feed_report_overdue`
  uses the same senders and only logs. A failure is seen when there is something to send, which is
  when it matters; the heartbeat (2.1) covers both channels failing.

### 2.3 An invocation near its limits

- **Counting without patching globals:** `runScheduled` hands the jobs `{ ...env, DB: countedD1(env.DB) }`,
  a small wrapper in `lib/platform/counted-d1.ts` that counts one query per terminal call
  (`first`, `all`, `run`, `raw`) and one per `batch()` (the D1 limits page counts a batch once),
  and adds `meta.rows_read` / `rows_written`. Channel sends are counted where they happen: the
  Telegram sender takes its `fetch` from `senderFor` (a counting one in the cron), the email send
  counts one (the docs do not say whether `send_email` is a subrequest: counted, to be safe).
  The final batch and the heartbeat ping are added by the scheduler itself.
- **Limits by plan:** var `WORKERS_PLAN` (`free` | `paid`) in `wrangler.jsonc`, read by a single
  `cronBudget(env)`: subrequests 50 / 10,000, D1 queries 50 / 1,000; warn at 80 % of each
  (`CRON_BUDGET_WARN = 0.8`). On Free, D1 queries count inside the 50 subrequests too, so the warn
  test there is on their sum.
- **Near a limit:** a `cron.usage.near_limit` log line with the counts, an Analytics Engine event
  `cron.near_limit`, and one ops notification `system_cron_budget` per kind per day (throttle in
  the `notify.system` row's cursor JSON: the day last sent). Below it: nothing is written, no line
  and no row (C13).
- Measured once on staging and written in `docs/cost.md` (C14): the quiet and the busiest quarter
  hour and hourly run, by job.

### 2.4 One way to send a system notification

`notify()` is for a source read since a cursor. 2.2 and 2.3 send a single notification now; one
function `sendSystemNotification(env, senders, notification)` formats it (the same formatter, a
one-line body) and sends to the given senders, logging like `notify()`. Kinds added to
`NotificationKind`: `system_channel_failing`, `system_channel_recovered`, `system_cron_budget`.

## 3. Files

| File | Change |
|---|---|
| `src/jobs/scheduled.ts` | counted env for the jobs; usage check after the final batch; hourly heartbeat when the alert path works |
| `src/lib/platform/counted-d1.ts` (+ test) | the D1 wrapper and its tally |
| `src/services/notifications/run.ts` | `failing` state in the cursor JSON; alert and recover on the other channels |
| `src/services/notifications/system.ts` (+ test) | `sendSystemNotification`; the `notify.system` throttle |
| `src/services/notifications/notification.ts` | the three kinds and their one-line bodies |
| `src/services/notifications/channels.ts`, `telegram.ts` | `fetch` passed in, counted in the cron |
| `src/env.d.ts`, `wrangler.jsonc`, `.dev.vars.example` | `OPS_HEARTBEAT_URL` (optional secret), `WORKERS_PLAN` var per environment |
| `docs/operations/configuration.md`, `deploy.md`, `cost.md` | setup of the heartbeat, what each alert means, the measured budget |
| tests | failing → one alert, still failing → none, ok → one recovered; transient under / over 1 h; heartbeat skipped when every channel fails or a job crashed, pinged otherwise, never on the quarter hour; counted D1 counts a batch once; near-limit sends once a day |

## 4. Acceptance criteria

- Email refused permanently: within the run, one Telegram message says so; later runs send no
  second one; the first ok sends one "recovered". Same with the channels swapped.
- A transient failure under an hour sends nothing; past an hour, one alert.
- Both channels failing, or a job crashing: no heartbeat ping that hour.
- An invocation over 80 % of a limit logs once and notifies at most once a day per kind; below it,
  no line and no row.
- No new D1 row per invocation; no migration; the report request unchanged.
- Measured counts per cron in `docs/cost.md`.

## 5. Decisions for the owner

| ID | Decision | Recommendation |
|---|---|---|
| **D1** | A new outside service for the heartbeat (P6): a hosted dead man's switch with a free tier, receiving one bare GET an hour | **Approve**; the owner picks the provider and sets `OPS_HEARTBEAT_URL` in production |
| **D2** | Ping only when the alert path works (no job crashed, a channel healthy), or after every run as linkto does | **Only when it works**: silence then also covers "alerts cannot reach you" |
| **D3** | Transient failure threshold before alerting | **1 hour**; permanent failures at once |
| **D4** | Which plan the account is on (`WORKERS_PLAN`) | **Paid** (owner), shared with other Workers: per-invocation limits are this Worker's, monthly allowances are shared |
| **D5** | Near-limit warning at 80 %, notified at most once a day per kind | **Approve** |
| **D6** | Staging gets channel alerts and budget alerts, not the heartbeat | **Approve** (linkto: heartbeat production only) |

## 6. Assumptions not checked

- Whether `send_email` counts as a subrequest (counted, to be safe).
- The cron's CPU time on Free (10 ms) is not observable in the Worker; read it in the dashboard's
  Cron Events on staging when measuring (C14).
