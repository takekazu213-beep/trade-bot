import pandas as pd
import numpy as np
from data.fetcher import fetch_multiple
from config import SECTOR_ETFS, SECTOR_VOLUME_RATIO, RS_LOOKBACK


def compute_rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff().dropna()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1]) if not rsi.empty else float("nan")


def compute_volume_ratio(df: pd.DataFrame) -> float:
    """5-day avg volume / 20-day avg volume."""
    if len(df) < 20:
        return float("nan")
    vol = df["volume"]
    return float(vol.iloc[-5:].mean() / vol.iloc[-20:].mean())


def compute_rs(df_sector: pd.DataFrame, df_spy: pd.DataFrame, lookback: int = RS_LOOKBACK) -> float:
    """Relative strength: sector return / SPY return over lookback days."""
    if len(df_sector) < lookback or len(df_spy) < lookback:
        return float("nan")
    sector_ret = df_sector["close"].iloc[-1] / df_sector["close"].iloc[-lookback] - 1
    spy_ret = df_spy["close"].iloc[-1] / df_spy["close"].iloc[-lookback] - 1
    if spy_ret == 0:
        return float("nan")
    return float(sector_ret / abs(spy_ret))


def compute_rs_trend(df_sector: pd.DataFrame, df_spy: pd.DataFrame) -> bool:
    """True if RS line is in uptrend (5-day MA of RS > 10-day MA of RS)."""
    if len(df_sector) < 30 or len(df_spy) < 30:
        return False
    spy_close = df_spy["close"].reindex(df_sector.index, method="nearest")
    rs_line = df_sector["close"] / spy_close
    rs_5 = rs_line.rolling(5).mean()
    rs_10 = rs_line.rolling(10).mean()
    return bool(rs_5.iloc[-1] > rs_10.iloc[-1])


def score_sector(df: pd.DataFrame, df_spy: pd.DataFrame) -> dict:
    vol_ratio = compute_volume_ratio(df)
    rs = compute_rs(df, df_spy)
    rs_trend = compute_rs_trend(df, df_spy)
    rsi = compute_rsi(df["close"])

    price = float(df["close"].iloc[-1])
    high_52w = float(df["close"].iloc[-252:].max()) if len(df) >= 252 else float(df["close"].max())
    pct_from_high = (high_52w - price) / high_52w

    # Inflow score (0-100)
    score = 0
    reasons = []
    if not np.isnan(vol_ratio) and vol_ratio >= SECTOR_VOLUME_RATIO:
        score += 35
        reasons.append(f"出来高急増({vol_ratio:.2f}x)")
    elif not np.isnan(vol_ratio) and vol_ratio >= 1.2:
        score += 15
        reasons.append(f"出来高増加({vol_ratio:.2f}x)")

    if not np.isnan(rs) and rs > 1.0:
        score += 30
        reasons.append(f"RS強({rs:.2f})")
    elif not np.isnan(rs) and rs > 0.5:
        score += 15
        reasons.append(f"RS普通({rs:.2f})")

    if rs_trend:
        score += 20
        reasons.append("RSトレンド上昇")

    if 45 <= rsi <= 72:
        score += 15
        reasons.append(f"RSI適正({rsi:.0f})")

    if pct_from_high <= 0.10:
        score += 10
        reasons.append(f"52W高値付近(-{pct_from_high*100:.1f}%)")

    return {
        "volume_ratio": vol_ratio,
        "rs": rs,
        "rs_trend": rs_trend,
        "rsi": rsi,
        "pct_from_52w_high": pct_from_high,
        "score": score,
        "reasons": reasons,
    }


def scan_sectors() -> list[dict]:
    """Scan all sector ETFs and return ranked list by inflow score."""
    tickers = list(SECTOR_ETFS.keys()) + ["SPY"]
    print(f"セクターETFデータ取得中: {tickers}")
    data = fetch_multiple(tickers, days=270)

    if "SPY" not in data:
        print("警告: SPYデータ取得失敗")
        return []

    df_spy = data["SPY"]
    results = []

    for etf, name in SECTOR_ETFS.items():
        if etf not in data:
            print(f"  スキップ: {etf} (データなし)")
            continue
        metrics = score_sector(data[etf], df_spy)
        results.append({
            "etf": etf,
            "name": name,
            **metrics,
        })

    return sorted(results, key=lambda x: x["score"], reverse=True)
