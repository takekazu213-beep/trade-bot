from dataclasses import dataclass, field
from datetime import date
import numpy as np
import pandas as pd
from data.fetcher import fetch_multiple
from config import US_TO_JP_MAP, LAG_DAYS_JP
from strategy.sector_scanner import compute_rsi, compute_volume_ratio
from strategy.stock_screener import compute_momentum


RISK_REWARD = 2.0       # target = entry + 2 * risk
STOP_LOSS_PCT = 0.04    # 4% stop loss
TARGET_PCT = STOP_LOSS_PCT * RISK_REWARD


@dataclass
class Signal:
    market: str          # "US" or "JP"
    ticker: str
    name: str
    subsector: str
    entry_price: float
    stop_loss: float
    target: float
    score: int
    reasons: list[str] = field(default_factory=list)
    triggered_by: str = ""  # US ticker that triggered JP signal


def make_us_signal(stock: dict, subsector: str) -> Signal:
    entry = stock["price"]
    stop = round(entry * (1 - STOP_LOSS_PCT), 2)
    target = round(entry * (1 + TARGET_PCT), 2)
    return Signal(
        market="US",
        ticker=stock["ticker"],
        name=stock["ticker"],
        subsector=subsector,
        entry_price=entry,
        stop_loss=stop,
        target=target,
        score=stock["score"],
        reasons=stock["reasons"],
    )


def generate_jp_signals(us_signals: list[Signal]) -> list[Signal]:
    """
    For each US signal, look up correlated JP stocks and screen them.
    JP stocks are expected to follow with LAG_DAYS_JP lag.
    """
    jp_tickers: set[str] = set()
    triggered_by: dict[str, str] = {}
    for sig in us_signals:
        for jp in US_TO_JP_MAP.get(sig.ticker, []):
            jp_tickers.add(jp)
            if jp not in triggered_by:
                triggered_by[jp] = sig.ticker

    if not jp_tickers:
        return []

    print(f"日本株データ取得中: {len(jp_tickers)}銘柄")
    data = fetch_multiple(list(jp_tickers), days=90)

    jp_signals = []
    for ticker, df in data.items():
        if len(df) < 20:
            continue

        vol_ratio = compute_volume_ratio(df)
        rsi = compute_rsi(df["close"])
        mom_5d = compute_momentum(df, 5)

        if np.isnan(vol_ratio) or np.isnan(rsi):
            continue

        price = float(df["close"].iloc[-1])
        lookback = min(252, len(df))
        high_52w = float(df["close"].iloc[-lookback:].max())
        pct_from_high = (high_52w - price) / high_52w

        reasons = []
        score = 0

        # JP stocks get bonus: lag effect means they may not yet show full signal
        # so we loosen volume threshold slightly
        if vol_ratio >= 1.3:
            score += 30
            reasons.append(f"出来高増加({vol_ratio:.2f}x)")
        elif vol_ratio >= 1.0:
            score += 10

        if 40 <= rsi <= 72:
            score += 20
            reasons.append(f"RSI({rsi:.0f})")

        if pct_from_high <= 0.15:
            score += 20
            reasons.append(f"52W高値-{pct_from_high*100:.1f}%")

        if not np.isnan(mom_5d) and mom_5d > 0:
            score += 15
            reasons.append(f"5日+{mom_5d:.1f}%")

        trig = triggered_by.get(ticker, "")
        reasons.append(f"米国{trig}に連動予測({LAG_DAYS_JP}日ラグ)")
        score += 15  # bonus for US signal correlation

        if score < 30:
            continue

        entry = price
        stop = round(entry * (1 - STOP_LOSS_PCT), 1)
        target = round(entry * (1 + TARGET_PCT), 1)

        jp_signals.append(Signal(
            market="JP",
            ticker=ticker,
            name=ticker,
            subsector="日本株(連動)",
            entry_price=entry,
            stop_loss=stop,
            target=target,
            score=score,
            reasons=reasons,
            triggered_by=trig,
        ))

    return sorted(jp_signals, key=lambda x: x.score, reverse=True)


def generate_signals(screened: dict[str, list[dict]], top_sectors: list[dict]) -> tuple[list[Signal], list[Signal]]:
    """
    Generate US and JP signals from screened stocks.
    Returns (us_signals, jp_signals).
    """
    us_signals: list[Signal] = []
    for label, stocks in screened.items():
        subsector = label.split(":", 1)[-1]
        for stock in stocks:
            us_signals.append(make_us_signal(stock, subsector))

    us_signals.sort(key=lambda x: x.score, reverse=True)
    jp_signals = generate_jp_signals(us_signals)

    return us_signals, jp_signals
