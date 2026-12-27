# Build Journal — AI Market Simulator

I kept this as I went, mostly at night after homework. The dates are real. The
timestamps are when I actually sat down to write, which is not always the day
I'm writing about. The first couple of entries I reconstructed from git and my
notes, because I hadn't started a journal yet. Everything else is same-day.

This is a paper-trading simulator. Four AI agents and a manual account trade the
same historical market, one day at a time, starting from $10,000 each. I built it
because I wanted to know whether my backtests were lying to me, and because
"trust me, it backtests well" is not a thing you can hand to anyone.

Thanksgiving break was 11/23/26 to 11/29/26. I did nothing that week, on
purpose. The empty days below are the point, not an accident. The last entry
before the fair is 12/02/26. I picked the log back up on 12/27/26 for the
post-fair deployment fixes, the risk changes and the start-screen design.

![Four AI agents racing along equity curves](design/hero-illustration.png)

## Timeline at a glance

| Date | What happened | What I remember |
| --- | --- | --- |
| 11/09/26 | Figma and wireframes | The first dashboard tried to show everything |
| 11/10/26 | Design system and sign-off | "Done" design, unfinished handoff |
| 11/11/26 | Backend skeleton | Health check running, no repo yet |
| 11/12/26 | First commits, engine | The short that doubled the account |
| 11/13/26 | Forecasts, docs, replay ranges | Four commits and a badly named journal entry |
| 11/14/26 | Experiments and Neural AI | Six commits, cold pizza, one deleted model |
| 11/15/26 | Storage recovery, autotraining | The deploy that wiped the database |
| 11/16/26 | Live mode and websockets | Two workers, one very confused leaderboard |
| 11/17/26 | Production origin and cleanup | The last build commit |
| 11/18/26 | Render deployment | Python 3.14 was not my friend |
| 11/19/26 | Static hosting and launch | Black screen, 404, then four users |
| 11/20/26 | Mobile and stale data | Friday's forecast on Saturday |
| 11/21/26 | Performance and persistence | Learning what WAL means at midnight |
| 11/22/26 | Forecast accuracy and security | "So it's not making money?" |
| 11/23–11/29 | Thanksgiving break | Nothing. Deliberately. |
| 11/30/26 | Docs and clean-room check | Three missing settings |
| 12/01/26 | Numbers and write-up | Rewriting the abstract four times |
| 12/02/26 | Freeze | The last bug was a wording bug |
| 12/27/26 | Post-fair fixes and design | Always-on live, aggressive risk, Figma start screen |

## Day 1 — 11/09/26 (Monday)

I started in Figma instead of a code editor. A blank editor is the scariest
thing in this project. A blank Figma file is only embarrassing.

The idea was already in my head: four agents, same data, same money, same
rules, one leaderboard. I wrote it down as a question instead of a feature list.

> If four strategies trade the same market under the same rules, which one
> actually holds up, and how would I know?

Then I drew the dashboard. It had six tabs, three panels per tab, and about
twenty columns in the leaderboard. I spent an hour on a font, picked one, and
liked the other one more. That is the whole first day.

At 11:40 I had a wireframe of the leaderboard that I still mostly like: rank,
agent, return, equity, trades, drawdown, cash, positions. The rest of the
dashboard was too much. I kept it anyway, because deleting it felt like giving
up before I started.

The start-screen design I rebuilt later from this wireframe is in
`docs/design/`; the desktop and mobile previews are in the 12/27 entry below.

No code. I went to bed at 1:10.

## Day 2 — 11/10/26 (Tuesday)

Design system day. Colors, type scale, spacing, badges, tables, the order
ticket, the chart frame. I wrote the rule I keep breaking:

> A design isn't done until someone can build from it without asking me what
> something means.

I cut a "market pulse" panel and a streak feature. The streak would have been
fun and would also have made trading feel like a game, which is the last thing
I want in a project where a leaderboard already exists. I wrote that down so I
wouldn't add it back later.

The data model got decided on a sticky note: 120 stocks, 8 ETFs, 13 sectors,
8 exposure tags. The ETF number mattered. I didn't want someone to "win" by
hiding in an index, so ETFs became benchmarks only, visible and chartable but
not tradable by the agents.

I felt behind before I'd written a single line of backend code. I did my
problem sets and went to bed.

## Day 3 — 11/11/26 (Wednesday)

First backend code. FastAPI, a settings file, `/api/health`, and a SQLite
schema I drew on paper first.

```
$ curl -s localhost:8000/api/health
{"status":"ok","simulation":"idle","data":"sample"}
```

I ran that five times and screenshotted it, which is embarrassing in
retrospect. It's a JSON object that says ok.

The schema: bars, sessions, orders, trades, positions, equity snapshots,
forecasts, model artifacts, simulation runs. I wrote two tests before writing
the second endpoint, because the last project I did without tests is the reason
I don't trust myself.

```
pytest -q
..                                                                 [100%]
```

That's two tests. I told myself it counted.

I didn't make a git repo until the next day, which is the most nervous I've
been about a laptop. Everything was on one machine and one folder.

## Day 4 — 11/12/26 (Thursday)

Two commits today: `1928c07 Initial commit` and `e246f68 Ship
deployment-ready backend and frontend folders.` The second one was optimistic.
"Deployment-ready" meant "there are folders."

Most of the day went into the trading engine: market orders, fills at the next
open, 5 basis points per side, 8% annual borrow on short market value, and
position limits checked before the fill instead of after.

Then I found two bugs that made me feel sick, in a good way.

**The look-ahead bug.** My first engine filled a decision at the close that
produced the decision. The equity curve was a staircase. Real markets don't do
staircases. I sat there for a while thinking I was a genius and then realized
the code was reading the same bar twice. Fix: an order created from a
completed close fills at the next open, or at the next live poll. The decision
price and the fill price can never be the same price.

**The short bug.** A short sale counted the proceeds as cash and the position
as a positive asset, so the first short doubled the account in an hour. That's
not a strategy, that's an accounting error. Fix: positions are signed, short
proceeds are a liability, and borrow accrues daily.

I deleted the database twice and started over. Not proud of it, but the tests
that came out of it are the only reason I trust the leaderboard now.

## Day 5 — 11/13/26 (Friday)

Forecasts today, plus a commit named `5c9bc8a Add the Day 55 journal entry for
the forecast lookbacks.` It was day five. I have no idea why I typed 55. I
didn't fix it because force-pushing to rewrite a commit message felt worse than
the number.

I added forecasts on a five-session horizon: direction, confidence, and a
scorecard that settles them later. A forecast is a claim. If I don't grade it,
it's decoration.

Replay ranges came with it: 1w, 1m, 3m, ytd, 1y, 5y, all. The clock holds a
cursor and every read an agent makes is limited to that cursor, for prices and
headlines. I wrote the API docs before the UI existed, which turned out to be
the only reason I could rebuild the frontend later.

Four commits total, none after dinner. The keepalive workflow
(`d0e7b9e`) exists so the free Render instance doesn't sleep through the
market day. It's a hack, and I wrote "this is a hack" in the workflow comment.

## Day 6 — 11/14/26 (Saturday)

Six commits today:

```
dd2d041 Expand the simulator with replay ranges and walk-forward experiments
453464c Add live Neural AI and active model training
3992c8c Optimize snapshot and replay hot paths
cc4790e Cache reference closes across snapshot reads
b247a96 Add optional Render deploy-hook workflow
146f385 Record the pending Render deploy state
```

Six commits on a Saturday tells you how the day went.

The morning was the walk-forward experiment. Ten years of daily bars, five
expanding-window folds, a five-session label horizon, and a purge so that no
training label ends inside the validation window. Identical entry rule for every
model: at or above the 82nd percentile, exit below the 50th, ten positions at
10% each, next-open fills, 5 bps per side. 2,514 sessions, 316,738 feature rows, 645,952 simulated headlines. One
pass takes about 30 seconds, which is the best thing I can say about it.

My first version leaked. I computed features on the same pass as the labels and
fold one's validation numbers overlapped its training rows. The return was
absurd and the rank correlation was around 0.8. I deleted the model, deleted
the result, and wrote a test that asserts no training label crosses into
validation. It's the test I'd point to first if someone asked whether this
project is honest.

The real numbers, out of sample from 11/15/21 to 11/13/26:

| Model | Return | Final equity | Sharpe | Max drawdown |
| --- | ---: | ---: | ---: | ---: |
| Price AI | +101.45% | $20,144.92 | 0.922 | 17.49% |
| News AI | +22.57% | $12,257.18 | 0.356 | 28.37% |
| Combined AI | +133.46% | $23,345.91 | 1.145 | 16.40% |
| Random Forest | +80.61% | $18,061.24 | 0.712 | 20.39% |
| Gradient Boosting | +94.84% | $19,483.94 | 0.856 | 19.96% |
| Neural Network | +64.48% | $16,448.30 | 0.680 | 25.80% |
| SPY, buy and hold | +61.29% | — | — | — |

The best result came from a heuristic I wrote in about forty lines. That's
either humbling or exactly what you'd expect.

The afternoon was Neural AI. Twenty-six features, `MLPRegressor`, ranks instead
of raw returns, entry at the 82nd percentile, ten names at 10%. First rank IC
was around 0.01 and I pretended not to see it. Model artifacts are written
atomically, and a model trained through bar N is never allowed to score bar N or
anything earlier. After a reset or a deploy the agent sits idle until the
replay reaches ground it trained on. An idle agent is better than a flattering
one.

The evening was performance. The leaderboard was doing a query per position and
the snapshot was enormous. I cached reference closes, removed the N+1, and got
the snapshot from seconds to a blink. Then I shipped a deploy hook and a
"pending deploy" state at 23:40, pushed at 01:10, and skipped the full test
suite. I regretted that at 01:15 and ran it anyway.

I ate cold pizza and told myself I'd sleep at midnight. I did not.

## Day 7 — 11/15/26 (Sunday)

```
32fc5b1 Recover when DB or model storage is not writable
933cf82 Retrain Neural AI automatically as the replay advances
```

The deploy wiped everything. I opened the dashboard and every account was back
at $10,000 and Neural AI said `untrained`, and for about a minute I thought I
had deleted production data. It was the ephemeral filesystem. The database and
the model files were gone, which is expected on free hosting and still feels
like a bug when it happens to you.

The fix started as a crash and became a fallback: if `DB_PATH` or `MODEL_DIR`
isn't writable, use the app's data directory and log the substitution instead
of dying. Not a persistence story, but an honest failure.

Autotraining came next. Every 60 bars, in a background thread, so the clock
keeps moving while the model trains. Validation is chronological, the refit
uses everything up to the cursor, and a failed run leaves the old artifact in
place instead of replacing it with something broken. On a fresh deploy it
starts untrained and kicks off its own first run.

11/15 was supposed to be a rest day. I broke my own rule, made two commits,
and did homework until 11.

## Day 8 — 11/16/26 (Monday)

No commits today. Live mode is the part I understand least, so I spent the day
in it and didn't commit anything because I wasn't sure it was right.

Live mode has a second clock. During US market hours it polls quotes, keeps
one forming bar per session, and throws the unfinished bar away until the
close. Missing sessions are forward-filled, not interpolated. Replay uses
completed sessions only.

I ran two workers by accident. Two engines, two clocks, one leaderboard that
flickered between two truths. The fix was one process, one engine, and a note
in the docs about why scaling this horizontally would be a different project.
The note was longer than the fix.

The websocket sends a full snapshot, then the client reconnects every 2.5
seconds if the stream dies and falls back to polling. React StrictMode
double-connects in development, so my first test showed two sockets and I
thought I'd written a leak. I hadn't. I left a comment so future me doesn't
spend another hour on it.

Live testing happened at 9:31 ET, which is 6:31 my time. My first "live" test
ran on a Saturday, the market was closed, and nothing happened for twenty
minutes while I watched a page not change.

## Day 9 — 11/17/26 (Tuesday)

```
b89b1e4 Allow the moved production dashboard origin
```

A one-line change and a lot of cleanup: exact CORS origins for both production
and local, the moved dashboard URL, a test for the preflight, and a pass over
the README. Last build commit.

`git status` was clean at 12:40. I wanted to deploy that night and didn't,
because I knew I'd break something and then stay up fixing it. That's the most
responsible thing I did all week.

## Day 10 — 11/18/26 (Wednesday)

Render chose Python 3.14. `pydantic-core==2.27.2` had no wheel for it, so pip
tried to build from source, installed `maturin`, tried to compile Rust, and
died because `/usr/local/cargo` was read-only. The visible error was a wall of
Cargo output. The actual problem was one version number.

I stared at the log for ten minutes before I saw it. The app ran locally. The
tests passed. The only difference was the platform's default interpreter.
`PYTHON_VERSION=3.12.3`, redeploy, wheel installs in seconds.

Then CORS, again, with feeling. The static frontend had the right API URL and
the backend had the placeholder `CORS_ORIGINS`. The browser blocked the first
request. I already "fixed" CORS locally, but the local Vite proxy made the
frontend and backend look same-origin, so the browser never sent the request
that would have failed. The deployed site was the first honest test. Scheme,
host, no path, no trailing slash. I also made the parser strip trailing
slashes so the next person doesn't have to read my capital letters.

The first page load sat on "Connecting…" long enough that I assumed it was
broken. It was the free instance waking up. Health check returned 200, the
engine was still loading data, and the UI collapsed all of that into one
loading state.

I refreshed the page eleven times. I counted.

## Day 11 — 11/19/26 (Thursday)

The static site returned 200 and showed a completely black page. The host's
status page was green. The build had succeeded. I assumed a JavaScript crash,
opened the console, and found nothing. Then I viewed the served HTML.

It was my source `index.html`, not the built `dist`. I had uploaded the source
folder. The fix was to upload the build output, and the lesson was that a 200
response can be a lie.

Then refreshing a deep link gave a 404. No SPA rewrite. Every path has to
return `index.html`, and I wrote that in the deployment notes in capital
letters.

That night I sent the link to four people. Two opened it. One asked which
number he was supposed to look at, which was fair. One refreshed while I was
redeploying and every account was back at $10,000, and he thought he'd broken
it. I explained that the database is one file on a disk that doesn't survive a
deploy. It's the least impressive feature and the most important thing to
disclose.

## Day 12 — 11/20/26 (Friday)

The bundle was stale. The API base URL is baked in at build time, so the
frontend was still calling the old backend. I rebuilt, cache-busted the
assets, and wrote the rebuild command in the README with the environment
variables in the same line, where I'd actually find it.

Timezone came next. A forecast made against Friday's close was showing as a
live forecast on Saturday, which is technically true and practically a lie. The
fix was wording: "as of the last close." Not a spinner, not a fake refresh.
Wording.

Mobile was worse than I expected. The table clipped, the type was tiny, and my
thumb covered the date column. Fixed font sizes and padding and stopped
pretending the same table works at every width.

I walked to the store for no reason and came back with cold hands.

## Day 13 — 11/21/26 (Saturday)

The leaderboard was slow because every account loaded a pile of closes one at a
time. The snapshot was bigger than it needed to be, and I was building it with
a query per position. Cached the reference closes, cut the N+1, and the
snapshot went from seconds to something I stopped noticing.

Then I made a copy of the database while it was running, which is not a backup.
I learned what WAL means on a Saturday night. The copy was a moment in time,
which was useful, but I had to stop and checkpoint to get a consistent one.

I decided the websocket would send a complete snapshot instead of deltas. A
reconnect is instantly consistent, and the client never rebuilds state from a
stream of small updates. It's the least clever decision in the project and one
of the best ones.

## Day 14 — 11/22/26 (Sunday)

Forecast accuracy versus win rate. A forecast that says "up" and is right 40%
of the time is not useful, and a win rate can look fine while the forecasts
are noise. I labeled the direction, set the five-session horizon, and made the
scorecard grade forecasts only after their horizon has actually passed.

Security review, which mostly meant admitting things. The order and control
endpoints are open, there are no accounts, and the app is a demo. I wrote that
in the README instead of pretending it's production. CORS is an allowlist.
There are no secrets in the repo. The deploy hook lives in GitHub secrets.

The clean-room check found three missing environment settings. I added them to
the README quickstart in the order they're needed.

My mom asked if the stock thing was making money. I said it's not real money.
She said "so it's not making money." I didn't have a good answer.

## Thanksgiving break — 11/23/26 to 11/29/26

**11/23** — Thanksgiving break. No work.

**11/24** — Thanksgiving break. No work.

**11/25** — Thanksgiving break. No work.

**11/26** — Thanksgiving break. No work. I thought about the leaderboard once
and closed the laptop.

**11/27** — Thanksgiving break. No work.

**11/28** — Thanksgiving break. No work.

**11/29** — Last day of break. Tomorrow: start editing the write-up, then the
demo script. No new features this week. I mean it this time.

## Day 15 — 11/30/26 (Monday)

Back. I opened the repo, read my own code like a stranger, and wrote the README
I wish I'd had three weeks ago. What it is, what it doesn't do, how to run it,
how to deploy it, what's deliberately small.

The clean-room check was humbling. A fresh clone missed three settings that
exist only in my head and my `.env`: `PYTHON_VERSION`, `CORS_ORIGINS`,
`DB_PATH`. I timed the quickstart from zero. It wasn't fast, but it worked,
and I wrote down where it didn't.

I started at 8 p.m. and closed the laptop at 11.

## Day 16 — 12/01/26 (Tuesday)

Re-ran the numbers and wrote the results section. The live leaderboard and the
walk-forward experiment don't agree, and they shouldn't: the live agents size
two or three names at 13–16%, and the experiment uses an 82nd-percentile entry
rule with ten names at 10%. Different portfolios, different returns. I wrote that
down instead of averaging the two into something that looks better.

The caveats section is longer than the results section. Simulated headlines
instead of archived news. Current constituents, so the failed companies are
missing. One walk-forward pass, so I can't rule out luck. No spread, impact or
capacity in the cost model. I'd rather hand in an honest list than a clean
number.

I rewrote the abstract four times.

## Day 17 — 12/02/26 (Wednesday)

Last day. Final check, no new features.

The last bug was a wording bug. The forecast card said "Predicted -6%," which
people read as "lost 6%," when it meant "down about 6%." I changed it to
"Drop ~6%," added a short disclaimer under the card, and stopped.

The backend suite was green. The frontend production build passed. The deploy
zip contains the built assets and the favicon, and I checked the archive before
uploading it, because the first time I didn't and shipped a page with no
JavaScript.

Freeze at 22:00. The fair is tomorrow. I'm nervous about explaining this in
three minutes, not about the code.

If I did this again: point-in-time constituents, real archived headlines, a
cost model with spread and impact, two full walk-forward passes so I could
measure run-to-run variance, and a replay that starts from a fixed date so
everyone sees the same window. Not this week.

## After the fair — 12/27/26 (Sunday)

The fair is over and I finally went back into the repo. Two things happened
after the freeze: the deployment moved to a new backend URL, and I wanted the
starting screen to look like the thing I described in my head on day one.

The backend URL move was small on paper: one constant in the frontend client,
two values in `.env.example`, the keep-alive workflow, and the README. The new
Render service accepted the deploy hook and still did not answer `/api/health`.
DNS resolved, requests timed out after 100 seconds. I could not see the build
log from where I was, so I stopped poking at it and wrote down what to check in
the Render dashboard. That is still open.

Then the cleanup. I had written a second technical overview that repeated most
of `TECHNICAL.md` and linked to nothing, so I merged the useful parts into
`TECHNICAL.md` and deleted the duplicate. I also fixed the stale wording that
had been bothering me since the numbers rewrite: the experiment is an
82nd-percentile entry rule with a ten-name cap, not "top-10 percentile", and
Price AI uses closing prices only, not volume. The rule string in
`results.json` needed the same fix. Old simulations and old results did not
change; only the text did.

Then I made the live agents riskier, on purpose. The old live agents held two
or three small long positions and sat in cash most of the time. That is safe
and boring, and it is why the live leaderboard looked like a cash-drag
contest. The aggressive profile lowers the entry thresholds, lets each agent
hold four or five names, raises position sizes, and turns short selling on.
A single long name can now use all available cash; shorts keep the 20% per
name and 50% total caps. The offline experiment stays long-only under its
shared rule, so the report numbers do not move. The trade is simple: bigger
possible wins, bigger possible losses. A 100 to 500 percent week is possible
on paper with concentration and shorting, and so is losing most of the
account. I did not write a guarantee I cannot keep.

Live mode is now always on in the Render blueprint: `SIM_MODE=live`,
`SIM_AUTOSTART=1`, `RISK_PROFILE=aggressive`. It also reloads itself once a
day with `LIVE_RELOAD_SECONDS=86400`. The daily reload turns the clock back to
running, refreshes completed daily sessions, resets the poll and decision
timers, and immediately checks prices and runs decisions so the agents can
buy, sell, short or cover. If the free instance is asleep, none of that runs
until traffic wakes it, so I am not calling it guaranteed uptime yet.

The test suite is 73 passing tests now. I rebuilt the backend deployment zip
after the changes, and I left the frontend zip alone because the frontend did
not change.

I also tested the aggressive rules in one-month bursts across the cached
five-year window (2021-11-15 to 2026-11-13, 61 calendar months). Each burst
starts at $10,000, uses the aggressive thresholds, sizing, shorting, 5 bps
fees and 8% borrow, and liquidates at the last close. Price AI won 59% of
months with an average of +0.50% and a best month of +19.18%. Neural AI won
49% with an average of +0.46% and a best month of +12.58%. News AI was about
flat (+0.06% average). Combined AI lost on average (-1.26%) and had the worst
run, down 57.72% if the monthly results were compounded. No agent had a
single month reach +100%, let alone +500%. The worst month was Price AI at
-17.61%. The script is `backend/tools/aggressive_bursts.py` and the full
month-by-month output is in `artifacts/experiments/aggressive-bursts.json`.

The last thing was the starting screen. On day one I started in Figma and drew
a leaderboard that tried to show everything. For the handoff I wanted a clean
first screen: the question, the four agents, and two buttons. I built it as an
SVG with named layers and an embedded hero image so it can be dragged straight
into Figma and edited. The desktop and mobile frames are in `docs/design/`,
with upload steps in `docs/design/README.md`.

![Desktop start screen](design/start-screen-desktop.png)

![Mobile start screen](design/start-screen-mobile.png)

I did not view the SVGs inside Figma itself, because I do not have the Figma
window in this workspace. The PNG previews were rendered from the SVGs and
checked; the real import still needs a look in Figma.

---

## Appendix: what actually shipped

- Replay and live simulation, one daily bar at a time, with a cursor that
  bounds every decision read.
- Four agents: Price AI, News AI, Combined AI, Neural AI, plus a manual
  account. The live agents use an aggressive profile that can buy, sell and
  short; the offline experiment stays long-only.
- 120 stocks, 8 benchmark ETFs, 13 sectors, 8 exposure tags. ETFs are
  benchmark-only.
- $10,000 per account, 5 bps per side, 8% annual borrow on shorts, position
  and order limits checked before the fill. The aggressive live profile allows
  one long name up to 100% of equity; shorts stay capped at 20% per name and
  50% total.
- Live mode starts on and checks itself daily: reload completed bars, poll
  quotes and run decisions.
- Start-screen design handoff in `docs/design/` with desktop and mobile SVG
  frames for Figma.
- Five-session forecasts with direction, confidence, and a scorecard that
  grades them after the horizon passes.
- A walk-forward experiment over ten years, five folds, with purged labels and
  identical rules for Price AI, News AI, Combined AI, Random Forest, Gradient
  Boosting, Neural Network, and an SPY benchmark.
- Neural AI training in a background thread, automatic retraining every 60
  bars, atomic model artifacts, and a rule that a model never scores its own
  training bars.
- SQLite storage with WAL, complete snapshots over a websocket, a 2.5-second
  reconnect, and a REST fallback.
- Tests for accounting identities, next-open fills, clock gating, pause and
  reset, replay windows, provider fallbacks, API contracts, forecast
  settlement, and the purge. The suite is 73 tests in 13 files.

The numbers from the experiment:

| Model | Return | Final equity | Sharpe | Max drawdown |
| --- | ---: | ---: | ---: | ---: |
| Price AI | +101.45% | $20,144.92 | 0.922 | 17.49% |
| News AI | +22.57% | $12,257.18 | 0.356 | 28.37% |
| Combined AI | +133.46% | $23,345.91 | 1.145 | 16.40% |
| Random Forest | +80.61% | $18,061.24 | 0.712 | 20.39% |
| Gradient Boosting | +94.84% | $19,483.94 | 0.856 | 19.96% |
| Neural Network | +64.48% | $16,448.30 | 0.680 | 25.80% |
| SPY, buy and hold | +61.29% | — | — | — |

Target was $20,000. Price AI and Combined AI reached it. No model reached
100% in two separate folds. The experiment output is in
`artifacts/experiments/results.json`.
