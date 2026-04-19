import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta


def fetch_ohlcv(ticker: str, days: int = 90) -> pd.DataFrame:
    """Fetch OHLCV data for a given ticker."""
    end = datetime.today()
    start = end - timedelta(days=days)
    df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
    df.columns = [c.lower() for c in df.columns]
    return df.dropna()


def fetch_multiple(tickers: list[str], days: int = 90) -> dict[str, pd.DataFrame]:
    """Fetch OHLCV data for multiple tickers."""
    result = {}
    for ticker in tickers:
        try:
            df = fetch_ohlcv(ticker, days)
            if len(df) >= 20:
                result[ticker] = df
        except Exception:
            pass
    return result


def fetch_info(ticker: str) -> dict:
    """Fetch basic info for a ticker."""
    try:
        info = yf.Ticker(ticker).info
        return {
            "name": info.get("longName", ticker),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "market_cap": info.get("marketCap", 0),
            "currency": info.get("currency", "USD"),
        }
    except Exception:
        return {"name": ticker, "sector": "", "industry": "", "market_cap": 0, "currency": "USD"}
