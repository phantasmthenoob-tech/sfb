# AI Market Simulator

Four AI traders and one human account, all trading the same simulated market at the same time.

I built this because I kept writing backtests that looked great and then fell apart. So instead of another strategy, I built the thing around it: a paper-trading arena where the strategies have to compete on identical data, identical costs and identical rules, and where every decision is written down so I can go back and ask why.

Nothing here touches real money. There's no broker connection, no order routing, and no promise that any of it predicts anything.

---

## What it actually does

The simulator replays real daily closes for 120 US stocks plus 8 benchmark ETFs, one finished trading day at a time. Four agents trade against each other from the same starting balance, and you can open a fifth account and trade against them by hand, including short selling.

You can speed the replay up, pause it, throw it back to a particular window (a week, a month, a year, all five years), or switch the whole thing into live mode and let it poll quotes during US market hours. Resetting starts everyone clean, so a comparison is always like for like.

Alongside the leaderboard there's a chart view, sector filters, a correlation read-out, a feed of every order and fill, and a Models tab where you can train the neural agent yourself and watch it happen.

---

## What made it hard

Getting a number out of a backtest is easy. Getting one I'd believe took most of the work.

A few rules ended up shaping the whole thing:

- An agent only ever sees data at or before the clock's cursor. Not "mostly", not "with a lookahead flag". The future is simply not in the query.
- A decision made from a completed close can never fill at that close. Fills happen at the next open, or at a later live poll.
- Costs are part of every result. Fees per side, borrow on shorts, no free lunch baked into the accounting.
- Ranking is shown next to drawdown, volatility, win rate and turnover, because a return number on its own hides how it was achieved.
- Anything I know is wrong with the experiment is written down in this file instead of left for someone else to find.

---

## The agents

**Price AI** is the boring one, and that's on purpose. It reads recent closes, a short and a medium moving average, momentum and volatility. It buys when the trend is up, sits still when it isn't, and exits when the trend turns. If a result can't be explained by this agent's inputs, the result is probably wrong.

**News AI** reads the headlines attached to each ticker plus the market-wide ones, and trades the sentiment. The interesting part is the conditioning: if a headline disagrees with a strong price trend, it gets heavily discounted, and if there's no trend to disagree with, its influence is damped too. Headline noise shouldn't be able to override a clear move.

**Combined AI** is the trend signal with a small sentiment tilt. Most of its behaviour comes from price, and news acts as a tie-breaker. In the offline study this was the best of the three heuristics, though not by a margin I'd call safe.

**Neural AI** is the one that learns. It gets a broad set of point-in-time features for every stock in the universe, scores them all, and converts the scores into a ranking. It buys the top of that ranking, holds a spread of names rather than a single bet, and exits when a name drifts back into the middle. More on how it's trained below.

**Your portfolio** is exactly what it sounds like. Buy, sell, short, cover, same fees, same risk checks. It sits in the leaderboard as its own account, not as a fifth AI.

---

## One bar at a time

```
prices and headlines  ->  history up to the cursor  ->  agent decisions  ->  pending orders
                                                                                    |
   dashboard  <-  full snapshot over the WebSocket  <-  accounting and marks  <-  next-open fills
```

1. Bars for the universe are loaded from Yahoo, aligned to one shared calendar, and stored with a running bar index. If Yahoo is unreachable, deterministic sample data keeps the interface and the accounting usable.
2. The clock holds a cursor. Every read an agent makes for a decision is limited to that cursor, for prices and headlines alike.
3. Each agent gets its own context: recent prices, its positions, its cash, the news window. It returns order intents and, if it has an opinion, a forecast.
4. The intents become pending orders and wait.
5. On the next bar (or the next live poll) the exchange fills them, after checking buying power, position limits, short exposure and fees. Rejected orders are kept with a reason.
6. Cash, positions, average entry, realised P&L, fees and borrow get updated, and equity is marked at the latest visible close.
7. A full snapshot goes out over the socket: quotes, indices, leaderboard, positions, forecasts, model state, whether the data is live or sample.

The snapshot being complete rather than incremental was a small decision with a big payoff. A client that reconnects is instantly consistent, and the frontend never has to rebuild state from a stream of deltas.

---

## Where the prices come from

Daily bars are the main input. Replay uses completed sessions only. Live mode polls quotes during market hours, keeps one forming bar per session, and throws an unfinished bar away until the session closes. Missing sessions get forward-filled rather than interpolated, and a dataset that's too sparse gets rejected instead of quietly producing nonsense.

The universe is 120 large US-listed companies across thirteen sectors, with eight ETFs carried alongside as benchmarks. The ETFs are visible and chartable but the agents don't trade them, so nobody wins by hiding in an index.

Sectors and exposure tags are separate on purpose. A sector says what a company does, and each company has exactly one. Exposure tags say what moves it, and a company can have several: policy, trade, rates, energy, defence, geopolitics, AI adoption, China. A chipmaker can carry AI and China exposure without being filed under a political heading.

One thing to be clear about: the historical headlines are generated locally, from a deterministic model. They're a controllable sentiment signal, not an archive of real news. That keeps the pipeline testable and makes the sentiment results illustrative rather than validated. It's the first thing I'd replace.

---

## The trading part

The engine is the bit that has to be dull and correct.

Orders are market orders, filled at the next available price and never at the price that produced the signal. Every fill pays a per-side cost, and open shorts accrue a borrow charge at each new session. There are caps on how much goes into one name, how much short exposure a portfolio can carry and how large a single order can be, and they're checked before the fill rather than discovered afterwards.

The live AI agents use an aggressive risk profile: they can short weak names, hold larger positions and hold more names. Set `RISK_PROFILE=standard` to keep them long-only with small positions. The offline experiment stays long-only under its shared rule. The manual account can always short.

Positions are stored signed, so a short reduces equity instead of showing up as an asset, and the cash from opening one is offset by a liability. Orders move through pending, filled, rejected or cancelled, and rejections keep their reason. Equity snapshots are written as the clock advances, which is what makes drawdown and the equity curve possible at all.

The invariant I care about most: the decision and the fill can never share a price.

---

## The neural network

Neural AI isn't bolted on at the end. It has a training life cycle, and it's retrained as the replay moves.

It sees a point-in-time feature set built from the same gated history as everything else: trend and momentum, distance from a couple of moving averages, volatility and how it's changing, short-horizon returns, how the stock is doing relative to the market and to its sector, how broad the market move is, where price sits in its recent range, and what the headlines look like.

The target isn't a raw return. It's where a stock lands in the cross-section of forward returns. Ranking strips out the market move, which is what an agent choosing between stocks actually needs.

Training reads only data already recorded in the simulator, validates on a chronological held-out slice, and then refits on everything up to the current cursor. It runs in a background thread so the clock keeps moving, and a failed run leaves the previous artefact in place rather than replacing it with something broken.

A model trained through a bar is never used to score that bar or anything earlier than it. That has a cost: after a reset or a fresh deploy the agent sits idle until the replay reaches ground it hasn't trained on. I'd rather have an idle agent than a flattering one.

Retraining happens on a fixed cadence as the replay advances, and the Models tab has a button if you don't want to wait. It shows status, sample counts, validation quality and the bar the current artefact was trained through.

Artefacts are written atomically to disk. On free hosting that disk doesn't survive a deploy, so a new instance starts untrained and kicks off its first training run on its own.

---

## The dashboard

A single React page. The header drives the simulation: replay or live, which window, which speed, start, pause, reset.

The tabs are:

- **Leaderboard** for the ranked accounts, with return, equity, trades and max drawdown, plus the selected account's cash and positions.
- **Markets** for sector-filtered tickers, a price chart with moving averages, and the correlation read-out.
- **Forecasts** for each agent's highest-conviction calls and a scorecard that grades them once their horizon has actually passed.
- **Models** for the neural agent's state, data window, validation numbers and the retrain control.
- **Trading** for the manual order ticket and the manual account's positions and orders.
- **Activity** for recent orders and fills across everything, including the rejected ones.

The client prefers the WebSocket and falls back to polling if it can't connect. On a free instance that sleeps, that turns a dead page into a slower one, which is the failure mode I wanted.

---

## Does any of it work?

The simulator reports total and annualised return, maximum drawdown, volatility, Sharpe, win rate, trade count and turnover, along with the cost assumptions that produced them. Win rate and drawdown are there because they're the quickest way to spot a strategy that's just been lucky with sizing.

There are two evaluation paths, and I keep them apart on purpose.

The **live competition** is one continuous replay with fixed rules per agent. It's good for watching behaviour, accounting and execution. It is not a walk-forward study, and I don't present it as one.

The **offline experiment** is the actual study. It runs the three heuristics plus tree ensembles and a neural baseline under one shared portfolio rule, one cost model and identical windows, walk-forward across five years of a ten-year history, with training labels purged wherever their forward horizon would have reached into the validation period. Nothing refits on the period it's about to be judged on.

The short version of the result: the cost-aware trend and hybrid strategies beat a buy-and-hold benchmark, the learned models improved on earlier attempts but didn't overtake the hybrid on risk-adjusted terms, and the year-by-year numbers swing hard enough that the headline number is not the interesting part. The bull-market slice of the best strategy looks far better than its bear-market slice, which tells you more about the strategy than the total return does.

All of it is evidence about the evaluation, not a claim about the future. Raw output is in [artifacts/experiments/results.json](artifacts/experiments/results.json), and the protocol with its caveats is in [METHODOLOGY.md](METHODOLOGY.md).

---

## Tests

The backend suite covers the things that are easy to get subtly wrong: order lifecycle and accounting identities, next-open fills, clock gating, pause and reset, replay windows, market data parsing and calendar alignment, provider failure fallbacks, live quote handling, the API contracts, forecast settlement, feature parity between training and inference, and the experiment's fold construction.

The one I'd point at first is the purge test. It proves no training label can reach into the validation window. That's the line between a backtest and a leak, and it's the test I'd want to see in any project like this.

The frontend is checked with a production TypeScript and Vite build. There's no browser end-to-end suite, so the visual side is checked by hand.

---

## Things it gets wrong

- **Survivorship bias.** The universe is companies listed today. The ones that failed aren't in it, so every historical number is flattered a little.
- **The headlines are fake.** Sentiment is exercised properly, but not validated against real archived news, and the generator can't tell a filing from background noise.
- **The names are correlated.** 120 tickers is not 120 independent trials. Sector and market exposure shrink the effective sample a lot, which is why there's a correlation read-out on the Markets tab.
- **The learned signal is weak.** Validation rank quality is modest. Neural AI is a live participant, not a demonstrated edge, and it can overfit.
- **Some choices were made while looking at the results.** Thresholds, features and portfolio rules were tuned on the same period being evaluated, so the headline is partly in-sample for those decisions.
- **Costs are optimistic.** Fees and borrow are modelled, spreads, impact and capacity aren't.
- **Returns are price returns.** Yahoo's series is used as-is, with no independent split or dividend adjustment.
- **State is temporary on free hosting.** The database and model files live on a filesystem that vanishes on redeploy. Persistence needs a disk and a configured path.
- **Idle instances sleep.** The clock and live polling stop until something wakes the process.
- **No authentication.** Order and control endpoints are open. It's a demo, not a multi-user service.

---

## Running it locally

You'll need Python 3.12, Node 20 or newer, and a network connection if you want real prices.

```bash
# backend
cd backend
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# frontend, second terminal
cd frontend
npm ci
npm run dev
```

The dev frontend proxies to the local backend, so there's nothing to configure. The API also serves interactive docs at `/docs`.

The offline study has its own dependency file, so the production install stays small:

```bash
cd backend
. .venv/bin/activate
pip install -r requirements-experiments.txt
python -m tools.experiment --range 10y --output ../artifacts/experiments/results.json
```

Configuration is all environment variables: data source and history depth, replay or live, autostart, training cadence, allowed browser origins, database path, model directory. The full list, the schema and the endpoint reference are in [TECHNICAL.md](TECHNICAL.md) and [docs/API.md](docs/API.md).

---

## Deploying it

`render.yaml` describes the two pieces: a FastAPI web service rooted at the backend with a health check, and a static site that builds the React app and publishes the bundle with the backend address baked in at build time.

The backend runs at `https://sfb-ks8z.onrender.com`. The dashboard is built for `https://stockmarketpredictionthing.lovestoblog.com`. If you build the frontend without any configuration it still points at the deployed API, so a plain static build works on an ordinary web host too.

There's a GitHub Actions workflow that fires the deploy hooks on a push to `main`, and a keepalive workflow plus the backend's own self-ping to make free-tier sleeping less likely. None of that makes it production infrastructure. The database is one SQLite file and the simulation is one process, which is the right size for what this is.

---

## What's where

| Path | Contents |
| --- | --- |
| `backend/app` | FastAPI app: clock, agents, trading, market data, analytics, storage |
| `backend/tests` | Backend test suite |
| `backend/tools` | Offline experiment, backtest and training utilities |
| `frontend` | React + TypeScript dashboard |
| `artifacts` | Experiment results, deployable bundles, checksums |
| `docs` | API reference and build journal |

---

## Further reading

- [TECHNICAL.md](TECHNICAL.md) — the single technical reference: architecture, modules, schema, endpoints, config, live agents, neural model, experiment results, known bugs and roadmap.
- [METHODOLOGY.md](METHODOLOGY.md) for the evaluation design and its statistical caveats.
- [docs/API.md](docs/API.md) for the REST and WebSocket surface.
- [docs/BUILD_JOURNAL.md](docs/BUILD_JOURNAL.md) for the decision log, including the dead ends.
- [artifacts/experiments/results.json](artifacts/experiments/results.json) for the raw output.

References I leaned on:

- Sharpe, W. F. (1966), on risk-adjusted performance measurement.
- Bailey, D. H. et al. (2014), *Pseudo-Mathematics and Financial Charlatanism*.
- Lopez de Prado, M. (2018), *Advances in Financial Machine Learning*, on purging and embargo.

---

It simulates trades. It doesn't give advice, it isn't connected to a broker, and nothing in it is a guarantee that any of this generalises past the data it was measured on.
