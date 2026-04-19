import numpy as np
import pandas as pd
from data.fetcher import fetch_multiple, fetch_info
from config import (
    SECTOR_STOCKS,
    VOLUME_SPIKE_RATIO,
    PRICE_FROM_52W_HIGH,
    RSI_MIN,
    RSI_MAX,
)
from strategy.sector_scanner import compute_rsi, compute_volume_ratio


def compute_momentum(df: pd.DataFrame, period: int = 10) -> float:
    """Price momentum: % change over last N days."""
    if len(df) < period:
        return float("nan")
    return float(df["close"].iloc[-1] / df["close"].iloc[-period] - 1) * 100


def compute_avg_dollar_volume(df: pd.DataFrame, days: int = 20) -> float:
    if len(df) < days:
        return float("nan")
    return float((df["close"] * df["volume"]).iloc[-days:].mean())


def screen_stock(ticker: str, df: pd.DataFrame) -> dict | None:
    """
    Screen a single stock. Returns metrics dict if it passes, None otherwise.
    """
    if len(df) < 20:
        return None

    vol_ratio = compute_volume_ratio(df)
    rsi = compute_rsi(df["close"])
    momentum_10d = compute_momentum(df, 10)
    momentum_5d = compute_momentum(df, 5)

    price = float(df["close"].iloc[-1])
    lookback = min(252, len(df))
    high_52w = float(df["close"].iloc[-lookback:].max())
    pct_from_high = (high_52w - price) / high_52w

    avg_dv = compute_avg_dollar_volume(df)

    # Hard filters
    if np.isnan(vol_ratio) or np.isnan(rsi):
        return None
    if vol_ratio < 1.0:
        return None
    if not (RSI_MIN <= rsi <= RSI_MAX):
        return None
    if pct_from_high > PRICE_FROM_52W_HIGH:
        return None

    # Score
    score = 0
    reasons = []

    if vol_ratio >= VOLUME_SPIKE_RATIO:
        score += 40
        reasons.append(f"出来高急増({vol_ratio:.2f}x)")
    elif vol_ratio >= 1.2:
        score += 20
        reasons.append(f"出来高増加({vol_ratio:.2f}x)")

    if pct_from_high <= 0.05:
        score += 20
        reasons.append(f"52W高値直下(-{pct_from_high*100:.1f}%)")
    elif pct_from_high <= 0.10:
        score += 10
        reasons.append(f"52W高値付近(-{pct_from_high*100:.1f}%)")

    if not np.isnan(momentum_10d) and momentum_10d > 5:
        score += 20
        reasons.append(f"10日+{momentum_10d:.1f}%")
    elif not np.isnan(momentum_10d) and momentum_10d > 2:
        score += 10
        reasons.append(f"10日+{momentum_10d:.1f}%")

    if not np.isnan(momentum_5d) and 1 < momentum_5d < 8:
        score += 10
        reasons.append(f"5日+{momentum_5d:.1f}%")

    if 55 <= rsi <= 68:
        score += 10
        reasons.append(f"RSI良好({rsi:.0f})")

    return {
        "ticker": ticker,
        "price": price,
        "vol_ratio": vol_ratio,
        "rsi": rsi,
        "momentum_10d": momentum_10d,
        "momentum_5d": momentum_5d,
        "pct_from_52w_high": pct_from_high,
        "avg_dollar_volume": avg_dv,
        "score": score,
        "reasons": reasons,
    }


def screen_sector_stocks(hot_sectors: list[str], top_n: int = 5) -> dict[str, list[dict]]:
    """
    For each hot sector, screen stocks in all subsectors.
    Returns dict: subsector_label -> list of screened stocks (sorted by score).
    """
    # Collect all tickers needed
    subsector_map: dict[str, list[str]] = {}
    for etf in hot_sectors:
        if etf in SECTOR_STOCKS:
            for subsector, tickers in SECTOR_STOCKS[etf].items():
                label = f"{etf}:{subsector}"
                subsector_map[label] = tickers

    all_tickers = list({t for tickers in subsector_map.values() for t in tickers})
    print(f"銘柄データ取得中: {len(all_tickers)}銘柄")
    data = fetch_multiple(all_tickers, days=270)

    results: dict[str, list[dict]] = {}
    for label, tickers in subsector_map.items():
        screened = []
        for ticker in tickers:
            if ticker not in data:
                continue
            result = screen_stock(ticker, data[ticker])
            if result:
                screened.append(result)
        if screened:
            screened.sort(key=lambda x: x["score"], reverse=True)
            results[label] = screened[:top_n]

    return results
