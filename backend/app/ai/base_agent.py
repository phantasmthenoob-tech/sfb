"""Strategy interface shared by the three AI agents.

Agents produce signals and order intents only. They never touch cash, positions
or the exchange directly: the trading engine validates and fills every intent.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal

from ..config import Settings
from ..database.repositories import Repository
from ..trading.accounting import round_money
from ..trading.portfolio import PortfolioState
from .features import expected_move_pct


# Higher-risk live settings. The offline experiment keeps its own identical
# long-only rule; these values apply only to the live competition agents.
AGGRESSIVE_STRATEGIES: dict[str, dict[str, object]] = {
    "price": {
        "entry_threshold": 0.30,
        "exit_threshold": -0.05,
        "max_entries": 4,
        "target_position_pct": 0.25,
        "target_short_pct": 0.20,
        "allow_short": True,
    },
    "news": {
        "entry_threshold": 0.25,
        "exit_threshold": -0.05,
        "max_entries": 4,
        "target_position_pct": 0.25,
        "target_short_pct": 0.20,
        "allow_short": True,
    },
    "combined": {
        "entry_threshold": 0.30,
        "exit_threshold": -0.05,
        "max_entries": 5,
        "target_position_pct": 0.20,
        "target_short_pct": 0.15,
        "allow_short": True,
    },
    "neural": {
        "entry_threshold": 0.30,
        "exit_threshold": -0.20,
        "max_entries": 5,
        "target_position_pct": 0.20,
        "target_short_pct": 0.15,
        "allow_short": True,
    },
}


@dataclass(frozen=True)
class MarketContext:
    """A read-only slice of the replay, cut at the current simulated bar."""

    sim_time: str
    bar_index: int
    prices: dict[str, float]
    bars: dict[str, list[dict]]
    news: list[dict]
    sentiments: dict[str, dict] = field(default_factory=dict)
    market_bars: list[dict] = field(default_factory=list)
    technicals: dict[str, dict | None] = field(default_factory=dict)


@dataclass(frozen=True)
class OrderIntent:
    ticker: str
    side: str
    quantity: int


@dataclass
class Signal:
    ticker: str
    score: float
    confidence: float
    rationale: str


@dataclass
class BaseAgent(ABC):
    agent_id: int
    name: str
    portfolio_id: int
    repo: Repository
    settings: Settings
    model_type: str = "base"
    entry_threshold: float = 0.35
    exit_threshold: float = 0.05
    max_entries: int = 2
    target_position_pct: float = 0.15
    target_short_pct: float = 0.10
    allow_short: bool = True
    models: object | None = field(default=None, repr=False)
    _last_scores: dict[str, float] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        """Keep subclass strategy defaults from being replaced by dataclass defaults."""
        for name in (
            "model_type",
            "entry_threshold",
            "exit_threshold",
            "max_entries",
            "target_position_pct",
            "target_short_pct",
            "allow_short",
        ):
            inherited = getattr(type(self), name, None)
            if inherited is not None:
                setattr(self, name, inherited)
        if str(getattr(self.settings, "risk_profile", "standard")).lower() == "aggressive":
            for key, value in AGGRESSIVE_STRATEGIES.get(self.model_type, {}).items():
                setattr(self, key, value)

    # -------------------------------------------------------------- strategy
    @abstractmethod
    def evaluate(self, context: MarketContext, state: PortfolioState) -> list[Signal]:
        """Return one score per ticker, roughly in [-1, 1]."""

    # ------------------------------------------------------------------ loop
    def _collect_signals(
        self, context: MarketContext
    ) -> tuple[list[Signal], PortfolioState]:
        state = self.repo.load_state(self.portfolio_id)
        signals = [signal for signal in self.evaluate(context, state) if signal.ticker in context.prices]
        signals.sort(key=lambda signal: signal.score, reverse=True)
        self._last_scores = {signal.ticker: signal.score for signal in signals}
        return signals, state

    def record_forecasts(self, context: MarketContext) -> None:
        """Record a fresh top five without creating or filling any orders."""
        signals, _state = self._collect_signals(context)
        self._record_predictions(context, signals)

    def step(self, context: MarketContext) -> list[OrderIntent]:
        signals, state = self._collect_signals(context)
        self._record_predictions(context, signals)
        return self._signals_to_intents(signals, context, state)

    def _record_predictions(self, context: MarketContext, signals: list[Signal]) -> None:
        """Record this agent's top five expected moves, largest first."""
        if not signals:
            return
        ranked: list[tuple[float, Signal, float | None]] = []
        for signal in signals:
            if not signal.score:
                continue
            technical = context.technicals.get(signal.ticker)
            volatility = technical.get("volatility") if technical else None
            # The expected move is proportional to |score| x volatility, so
            # rank cheaply first and only format the five recorded calls.
            ranked.append(
                (abs(signal.score) * (volatility if volatility is not None else 1.0), signal, volatility)
            )
        ranked.sort(key=lambda item: item[0], reverse=True)
        if not ranked:
            return

        rows = []
        for _strength, signal, volatility in ranked[:5]:
            bars = context.bars.get(signal.ticker, [])
            expected = expected_move_pct(
                bars, signal.score, volatility=volatility
            )
            if expected == 0:
                continue
            price = context.prices.get(signal.ticker) or (
                bars[-1]["close"] if bars else 0.0
            )
            rows.append(
                {
                    "agent_id": self.agent_id,
                    "ticker": signal.ticker,
                    "horizon": "short",
                    "direction": "UP" if expected > 0 else "DOWN",
                    "confidence": round(signal.confidence, 3),
                    "expected_pct": expected,
                    "price": round(float(price), 2),
                    "rationale": signal.rationale,
                    "sim_time": context.sim_time,
                    "bar_index": context.bar_index,
                }
            )
        if rows:
            self.repo.replace_predictions(agent_id=self.agent_id, rows=rows)

    def _signals_to_intents(
        self, signals: list[Signal], context: MarketContext, state: PortfolioState
    ) -> list[OrderIntent]:
        equity = state.equity(context.prices)
        if equity <= 0:
            return []
        intents: list[OrderIntent] = []
        entries = 0

        for signal in signals:
            holding = state.holdings.get(signal.ticker)
            quantity = holding.quantity if holding else 0
            price = context.prices[signal.ticker]

            if quantity > 0 and signal.score <= self.exit_threshold:
                intents.append(OrderIntent(signal.ticker, "SELL", quantity))
                continue
            if quantity < 0 and signal.score >= -self.exit_threshold:
                intents.append(OrderIntent(signal.ticker, "COVER", abs(quantity)))
                continue
            if quantity != 0 or entries >= self.max_entries:
                continue

            if signal.score >= self.entry_threshold:
                budget = min(equity * self.target_position_pct, state.cash * 0.95)
                shares = self._shares_for(budget, price)
                if shares > 0:
                    intents.append(OrderIntent(signal.ticker, "BUY", shares))
                    entries += 1
            elif self.allow_short and signal.score <= -self.entry_threshold:
                shares = self._shares_for(equity * self.target_short_pct, price)
                if shares > 0:
                    intents.append(OrderIntent(signal.ticker, "SHORT", shares))
                    entries += 1
        return intents

    @staticmethod
    def _shares_for(budget: float, price: float) -> int:
        if budget <= 0 or price <= 0:
            return 0
        return max(0, int(Decimal(str(budget / price)).quantize(Decimal("1"), rounding=ROUND_FLOOR)))

    # ------------------------------------------------------------- utilities
    @staticmethod
    def position_snapshot(state: PortfolioState, prices: dict[str, float]) -> dict:
        return {
            "cash": round_money(state.cash),
            "equity": state.equity(prices),
            "realized_pnl": state.realized_pnl(),
        }
