"""One-month burst test of the aggressive live strategy over five years.

Each calendar month is an independent burst: the account starts at $10,000,
trades the aggressive live rules (thresholds, sizing, shorting, fees, borrow)
on that month's sessions, and liquidates at the last close. Scores use only
data at or before each session's close; entries fill at the next open.

Run from the backend directory:
    python -m tools.aggressive_bursts --db data/simulation.db \
        --output ../artifacts/experiments/aggressive-bursts.json
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import statistics
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.ai.features import clamp
from app.config import FORECAST_HORIZON_SESSIONS
from app.market.universe import is_stock
from tools.experiment import _rank_targets, build_feature_rows

HORIZON = FORECAST_HORIZON_SESSIONS
START_CAPITAL = 10_000.0
FEE_RATE = 0.0005
BORROW_RATE = 0.08
MAX_LONG_POSITION_PCT = 1.00
MAX_SHORT_POSITION_PCT = 0.20
MAX_TOTAL_SHORT_PCT = 0.50

# Same values as AGGRESSIVE_STRATEGIES in app/ai/base_agent.py.
AGGRESSIVE = {
    "Price AI": {
        "entry": 0.30,
        "exit": -0.05,
        "max_entries": 4,
        "long_pct": 0.25,
        "short_pct": 0.20,
        "allow_short": True,
        "retrain_bars": 0,
    },
    "News AI": {
        "entry": 0.25,
        "exit": -0.05,
        "max_entries": 4,
        "long_pct": 0.25,
        "short_pct": 0.20,
        "allow_short": True,
        "retrain_bars": 0,
    },
    "Combined AI": {
        "entry": 0.30,
        "exit": -0.05,
        "max_entries": 5,
        "long_pct": 0.20,
        "short_pct": 0.15,
        "allow_short": True,
        "retrain_bars": 0,
    },
    "Neural AI": {
        "entry": 0.30,
        "exit": -0.20,
        "max_entries": 5,
        "long_pct": 0.20,
        "short_pct": 0.15,
        "allow_short": True,
        "retrain_bars": 60,
    },
}


def load_dataset(db_path: Path):
    con = sqlite3.connect(db_path)
    timeline = con.execute(
        "SELECT bar_index, session_date FROM market_data GROUP BY bar_index ORDER BY bar_index"
    ).fetchall()
    dates = [row[1] for row in timeline]
    offset_for_bar = {row[0]: index for index, row in enumerate(timeline)}
    count = len(dates)

    bars: dict[str, dict[int, dict]] = defaultdict(dict)
    tickers: set[str] = set()
    for ticker, bar_index, open_, high, low, close, volume in con.execute(
        "SELECT ticker, bar_index, open, high, low, close, volume FROM market_data"
    ):
        offset = offset_for_bar.get(bar_index)
        if offset is None:
            continue
        tickers.add(ticker)
        bars[ticker][offset] = {
            "session_date": dates[offset],
            "bar_index": bar_index,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }

    news_by_offset: list[dict[str, tuple[float, int]]] = [
        defaultdict(lambda: (0.0, 0)) for _ in range(count)
    ]
    for ticker, sentiment, bar_index in con.execute(
        "SELECT ticker, sentiment, bar_index FROM news"
    ):
        offset = offset_for_bar.get(bar_index)
        if offset is None:
            continue
        key = ticker or "__MARKET__"
        score, items = news_by_offset[offset][key]
        news_by_offset[offset][key] = (score + float(sentiment), items + 1)
    con.close()
    news_by_offset = [
        {key: (value[0], value[1]) for key, value in cell.items()}
        for cell in news_by_offset
    ]
    stock_tickers = tuple(sorted(ticker for ticker in tickers if is_stock(ticker)))
    return dates, bars, news_by_offset, stock_tickers


def _percentile_to_score(values: dict[str, float]) -> dict[str, float]:
    """Map raw predictions to the live agent's percentile-based [-1, 1] score."""
    ordered = sorted(values.items(), key=lambda item: (item[1], item[0]))
    denominator = max(1, len(ordered) - 1)
    return {
        ticker: (rank / denominator) * 2.0 - 1.0
        for rank, (ticker, _value) in enumerate(ordered)
    }


def build_neural_scores(rows, count: int, seed: int, retrain_bars: int = 60):
    """Walk-forward live neural scoring: train through bar N, score N+1 onward."""
    import numpy as np
    from sklearn.neural_network import MLPRegressor

    scores: dict[int, dict[str, float]] = {}
    first_train = 120
    trained_runs = 0
    for trained_through in range(first_train, count - 1, retrain_bars):
        train = [
            row
            for row in rows
            if row.label is not None and row.offset + HORIZON <= trained_through
        ]
        if len(train) < 200:
            continue
        matrix = np.asarray([row.features for row in train], dtype=float)
        target = np.asarray(_rank_targets(train), dtype=float)
        mean = matrix.mean(axis=0)
        scale = matrix.std(axis=0)
        scale[scale == 0] = 1.0
        model = MLPRegressor(
            hidden_layer_sizes=(48, 24),
            activation="relu",
            solver="adam",
            alpha=1e-4,
            batch_size=512,
            learning_rate_init=1e-3,
            max_iter=120,
            early_stopping=True,
            n_iter_no_change=8,
            random_state=seed,
        )
        model.fit((matrix - mean) / scale, target)
        trained_runs += 1
        start = trained_through + 1
        end = min(count, trained_through + retrain_bars + 1)
        window = [row for row in rows if start <= row.offset < end]
        if not window:
            continue
        window_matrix = np.asarray([row.features for row in window], dtype=float)
        predictions = model.predict((window_matrix - mean) / scale)
        raw_by_offset: dict[int, dict[str, float]] = defaultdict(dict)
        for row, value in zip(window, predictions):
            number = float(value)
            raw_by_offset[row.offset][row.ticker] = number if math.isfinite(number) else 0.0
        for offset, raw in raw_by_offset.items():
            scores[offset] = _percentile_to_score(raw)
        print(
            f"  neural trained through {trained_through}, scored {len(window):,} rows",
            flush=True,
        )
    return scores, trained_runs


def _equity(cash: float, positions: dict[str, list], prices: dict[str, float]) -> float:
    total = cash
    for ticker, holding in positions.items():
        price = prices.get(ticker)
        if price is not None:
            total += holding[0] * price
    return total


def _short_exposure(positions: dict[str, list], prices: dict[str, float]) -> float:
    return sum(
        abs(holding[0]) * prices.get(ticker, 0.0)
        for ticker, holding in positions.items()
        if holding[0] < 0
    )


def simulate_burst(
    *,
    offsets: list[int],
    bars: dict[str, dict[int, dict]],
    scores_by_offset: dict[int, dict[str, float]],
    config: dict,
) -> dict:
    cash = START_CAPITAL
    positions: dict[str, list] = {}  # ticker -> [signed quantity, average entry]
    pending: list[tuple[str, str, int]] = []
    equity_curve: list[float] = []
    trades = 0
    peak = START_CAPITAL
    max_drawdown = 0.0

    def price_map(offset: int, field: str) -> dict[str, float]:
        return {
            ticker: bars[ticker][offset][field]
            for ticker in bars
            if offset in bars[ticker] and bars[ticker][offset].get(field)
        }

    for index, offset in enumerate(offsets):
        opens = price_map(offset, "open")
        closes = price_map(offset, "close")
        last = index == len(offsets) - 1

        # Fill queued orders at this session's open.
        for side, ticker, quantity in pending:
            price = opens.get(ticker)
            if not price:
                continue
            notional = quantity * price
            fee = notional * FEE_RATE
            equity = _equity(cash, positions, opens)
            holding = positions.get(ticker)
            if side == "BUY":
                if holding or notional > equity * MAX_LONG_POSITION_PCT or notional > equity * 1.0:
                    continue
                if notional + fee > cash + 1e-9:
                    continue
                cash -= notional + fee
                positions[ticker] = [quantity, price]
                trades += 1
            elif side == "SELL":
                if not holding or holding[0] <= 0 or quantity > holding[0]:
                    continue
                cash += notional - fee
                holding[0] -= quantity
                if holding[0] == 0:
                    positions.pop(ticker, None)
                trades += 1
            elif side == "SHORT":
                if holding or notional > equity * 1.0:
                    continue
                if notional > equity * MAX_SHORT_POSITION_PCT + 1e-9:
                    continue
                if _short_exposure(positions, opens) + notional > equity * MAX_TOTAL_SHORT_PCT + 1e-9:
                    continue
                cash += notional - fee
                positions[ticker] = [-quantity, price]
                trades += 1
            elif side == "COVER":
                if not holding or holding[0] >= 0 or quantity > abs(holding[0]):
                    continue
                if notional + fee > cash + 1e-9:
                    continue
                cash -= notional + fee
                holding[0] += quantity
                if holding[0] == 0:
                    positions.pop(ticker, None)
                trades += 1
        pending.clear()

        # Mark at the close and charge daily short borrow.
        for ticker, holding in list(positions.items()):
            if holding[0] < 0:
                price = closes.get(ticker)
                if price:
                    cash -= abs(holding[0]) * price * BORROW_RATE / 360.0
        equity = _equity(cash, positions, closes)
        equity_curve.append(equity)
        peak = max(peak, equity)
        if peak > 0:
            max_drawdown = max(max_drawdown, (peak - equity) / peak * 100.0)

        if last:
            # Liquidate at the final close so the burst return is realized.
            for ticker, holding in list(positions.items()):
                price = closes.get(ticker)
                if not price:
                    continue
                notional = abs(holding[0]) * price
                fee = notional * FEE_RATE
                if holding[0] > 0:
                    cash += notional - fee
                else:
                    cash -= notional + fee
                trades += 1
            positions.clear()
            pending.clear()
            final_equity = cash
            peak = max(peak, final_equity)
            if peak > 0:
                max_drawdown = max(max_drawdown, (peak - final_equity) / peak * 100.0)
            equity_curve.append(final_equity)
            return {
                "return_pct": round((final_equity / START_CAPITAL - 1.0) * 100.0, 2),
                "final_equity": round(final_equity, 2),
                "trades": trades,
                "max_drawdown_pct": round(max_drawdown, 2),
            }

        # Decide from this close; fill at the next open.
        equity = _equity(cash, positions, closes)
        if equity <= 0:
            continue
        scores = scores_by_offset.get(offset)
        if not scores:
            continue
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        exiting: set[str] = set()
        for ticker, score in ranked:
            holding = positions.get(ticker)
            if not holding:
                continue
            price = closes.get(ticker)
            if not price:
                continue
            if holding[0] > 0 and score <= config["exit"]:
                pending.append(("SELL", ticker, holding[0]))
                exiting.add(ticker)
            elif holding[0] < 0 and score >= -config["exit"]:
                pending.append(("COVER", ticker, abs(holding[0])))
                exiting.add(ticker)
        # Drop positions that stopped having a score.
        for ticker, holding in positions.items():
            if ticker not in scores and ticker not in exiting:
                pending.append(("SELL" if holding[0] > 0 else "COVER", ticker, abs(holding[0])))
                exiting.add(ticker)

        available_cash = cash
        entries = 0
        for ticker, score in ranked:
            if entries >= config["max_entries"]:
                break
            if ticker in positions or ticker in exiting:
                continue
            price = closes.get(ticker)
            if not price:
                continue
            if score >= config["entry"]:
                budget = min(equity * config["long_pct"], available_cash * 0.95)
                quantity = int(budget / price)
                if quantity < 1:
                    continue
                pending.append(("BUY", ticker, quantity))
                available_cash -= quantity * price * (1.0 + FEE_RATE)
                entries += 1
            elif config["allow_short"] and score <= -config["entry"]:
                budget = equity * config["short_pct"]
                quantity = int(budget / price)
                if quantity < 1:
                    continue
                pending.append(("SHORT", ticker, quantity))
                entries += 1
    return {
        "return_pct": 0.0,
        "final_equity": START_CAPITAL,
        "trades": trades,
        "max_drawdown_pct": 0.0,
    }


def summarize(months: list[dict]) -> dict:
    returns = [item["return_pct"] for item in months]
    if not returns:
        return {}
    compounded = math.prod(1.0 + value / 100.0 for value in returns) - 1.0
    ordered = sorted(months, key=lambda item: item["return_pct"])
    return {
        "months": len(returns),
        "positive_months": sum(1 for value in returns if value > 0),
        "negative_months": sum(1 for value in returns if value < 0),
        "flat_months": sum(1 for value in returns if value == 0),
        "win_rate_pct": round(sum(1 for value in returns if value > 0) / len(returns) * 100.0, 1),
        "average_month_pct": round(statistics.mean(returns), 2),
        "median_month_pct": round(statistics.median(returns), 2),
        "stdev_month_pct": round(statistics.pstdev(returns), 2) if len(returns) > 1 else 0.0,
        "best_month": ordered[-1],
        "worst_month": ordered[0],
        "months_over_100pct": sum(1 for value in returns if value >= 100.0),
        "months_over_500pct": sum(1 for value in returns if value >= 500.0),
        "months_loss_over_50pct": sum(1 for value in returns if value <= -50.0),
        "worst_month_drawdown_pct": round(
            max((item["max_drawdown_pct"] for item in months), default=0.0), 2
        ),
        "compounded_return_pct": round(compounded * 100.0, 2),
        "compounded_multiple": round(1.0 + compounded, 3),
        "total_trades": sum(item["trades"] for item in months),
    }


def run(db_path: Path, output: Path | None, seed: int = 20260914, skip_neural: bool = False) -> dict:
    started = time.time()
    dates, bars, news_by_offset, stock_tickers = load_dataset(db_path)
    count = len(dates)
    print(
        f"Loaded {count} sessions, {len(stock_tickers)} stocks, "
        f"{sum(map(len, bars.values())):,} bars from {db_path}",
        flush=True,
    )
    rows = build_feature_rows(
        dates=dates,
        bars=bars,
        news_by_offset=news_by_offset,
        tickers=stock_tickers,
        horizon=HORIZON,
    )
    print(f"Built {len(rows):,} feature rows in {time.time() - started:.1f}s", flush=True)

    score_maps: dict[str, dict[int, dict[str, float]]] = {
        "Price AI": defaultdict(dict),
        "News AI": defaultdict(dict),
        "Combined AI": defaultdict(dict),
    }
    for row in rows:
        score_maps["Price AI"][row.offset][row.ticker] = row.price_score
        score_maps["News AI"][row.offset][row.ticker] = row.news_score
        score_maps["Combined AI"][row.offset][row.ticker] = row.combined_score

    neural_runs = 0
    if not skip_neural:
        neural_scores, neural_runs = build_neural_scores(rows, count, seed=seed)
        score_maps["Neural AI"] = neural_scores
        print(f"Neural AI walk-forward runs: {neural_runs}", flush=True)

    month_buckets: dict[str, list[int]] = defaultdict(list)
    for offset, day in enumerate(dates):
        month_buckets[day[:7]].append(offset)
    months = sorted(month_buckets.items())

    results: dict[str, dict] = {}
    for name, config in AGGRESSIVE.items():
        if name == "Neural AI" and skip_neural:
            continue
        monthly: list[dict] = []
        for month, offsets in months:
            burst = simulate_burst(
                offsets=offsets,
                bars=bars,
                scores_by_offset=score_maps[name],
                config=config,
            )
            monthly.append(
                {
                    "month": month,
                    "start_date": dates[offsets[0]],
                    "end_date": dates[offsets[-1]],
                    **burst,
                }
            )
        results[name] = {
            "parameters": config,
            "summary": summarize(monthly),
            "months": monthly,
        }
        summary = results[name]["summary"]
        print(
            f"{name:<12} months={summary['months']} win={summary['win_rate_pct']}% "
            f"avg={summary['average_month_pct']:+.2f}% best={summary['best_month']['return_pct']:+.2f}% "
            f"worst={summary['worst_month']['return_pct']:+.2f}% "
            f">=100%={summary['months_over_100pct']} >=500%={summary['months_over_500pct']} "
            f"compounded={summary['compounded_return_pct']:+.2f}%",
            flush=True,
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "strategy": "aggressive live profile, one-month independent bursts",
        "assumptions": {
            "starting_capital_per_burst": START_CAPITAL,
            "fee_bps_per_side": FEE_RATE * 10_000,
            "borrow_rate_annual": BORROW_RATE,
            "max_long_position_pct": MAX_LONG_POSITION_PCT,
            "max_short_position_pct": MAX_SHORT_POSITION_PCT,
            "max_total_short_pct": MAX_TOTAL_SHORT_PCT,
            "next_open_fills": True,
            "liquidated_at_last_close": True,
            "scores": "Rule scores from cached bars/news; Neural AI walk-forward MLP retrained every 60 sessions after 120 sessions",
            "warmup": "Indicators use cached history before each burst; account resets each month",
        },
        "data": {
            "db": str(db_path),
            "sessions": count,
            "stocks": len(stock_tickers),
            "first_session": dates[0],
            "last_session": dates[-1],
            "feature_rows": len(rows),
            "months": len(months),
            "neural_walk_forward_runs": neural_runs,
            "seed": seed,
        },
        "models": results,
    }
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Wrote {output}", flush=True)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/simulation.db")
    parser.add_argument("--output", default="../artifacts/experiments/aggressive-bursts.json")
    parser.add_argument("--seed", type=int, default=20260914)
    parser.add_argument("--skip-neural", action="store_true")
    args = parser.parse_args()
    run(Path(args.db), Path(args.output), seed=args.seed, skip_neural=args.skip_neural)


if __name__ == "__main__":
    main()
