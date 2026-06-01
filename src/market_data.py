"""
market_data.py
Fetches daily market data: top movers, technicals (RSI/MACD), and news headlines.
Uses yfinance (free) + Alpha Vantage free tier.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import json
import requests
import ta


# --------------------------------------------------------------------------- #
# Watchlist – a curated pool of liquid, high-attention stocks
# --------------------------------------------------------------------------- #
WATCHLIST = [
    "AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "META", "GOOGL", "AMD",
    "NFLX", "PLTR", "SOFI", "RIVN", "LCID", "MARA", "COIN", "SMCI",
    "ARM",  "INTC", "MU",   "AVGO", "CRM",  "SHOP", "SQ",   "HOOD",
    "GME",  "AMC",  "BBBY", "SNDL", "TLRY", "BYND",
]


def fetch_ticker_data(ticker: str, period: str = "3mo") -> dict | None:
    """Download OHLCV + compute technical indicators for one ticker."""
    try:
        tk = yf.Ticker(ticker)
        hist = tk.history(period=period)
        if hist.empty or len(hist) < 20:
            return None

        info = tk.info

        close = hist["Close"]
        volume = hist["Volume"]

        # --- technicals via `ta` library ---
        rsi = ta.momentum.RSIIndicator(close, window=14).rsi().iloc[-1]
        macd_obj = ta.trend.MACD(close)
        macd_val  = macd_obj.macd().iloc[-1]
        macd_sig  = macd_obj.macd_signal().iloc[-1]
        macd_diff = macd_val - macd_sig          # positive = bullish crossover

        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None

        price_now   = close.iloc[-1]
        price_prev  = close.iloc[-2]
        pct_change  = (price_now - price_prev) / price_prev * 100

        vol_avg = volume.rolling(20).mean().iloc[-1]
        vol_ratio = volume.iloc[-1] / vol_avg if vol_avg else 1.0

        week_ago_price = close.iloc[-6] if len(close) >= 6 else close.iloc[0]
        week_change    = (price_now - week_ago_price) / week_ago_price * 100

        return {
            "ticker": ticker,
            "name": info.get("longName", ticker),
            "sector": info.get("sector", "Unknown"),
            "price": round(price_now, 2),
            "pct_change_1d": round(pct_change, 2),
            "pct_change_1w": round(week_change, 2),
            "volume": int(volume.iloc[-1]),
            "volume_ratio": round(vol_ratio, 2),
            "rsi": round(rsi, 1),
            "macd_diff": round(macd_diff, 4),
            "sma20": round(sma20, 2),
            "sma50": round(sma50, 2) if sma50 else None,
            "above_sma20": price_now > sma20,
            "above_sma50": price_now > sma50 if sma50 else None,
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "52w_high": info.get("fiftyTwoWeekHigh"),
            "52w_low": info.get("fiftyTwoWeekLow"),
            "analyst_target": info.get("targetMeanPrice"),
            "hist_close": list(close.tail(30).round(2)),          # last 30 days for chart
            "hist_dates": [d.strftime("%m/%d") for d in close.tail(30).index],
        }
    except Exception as e:
        print(f"  [WARN] {ticker}: {e}")
        return None


def fetch_news_headlines(ticker: str) -> list[str]:
    """Grab recent news headlines from Alpha Vantage (free tier, 25 calls/day)."""
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "demo")
    url = (
        f"https://www.alphavantage.co/query"
        f"?function=NEWS_SENTIMENT&tickers={ticker}&limit=5&apikey={api_key}"
    )
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        headlines = []
        for item in data.get("feed", [])[:5]:
            sentiment = item.get("overall_sentiment_label", "Neutral")
            headlines.append(f"{item['title']} [{sentiment}]")
        return headlines
    except Exception:
        return []


def score_stock(d: dict) -> float:
    """
    Composite score to rank stocks.
    Higher = more interesting signal for today's post.
    """
    score = 0.0

    # RSI signal
    if d["rsi"] < 35:
        score += 2.0    # oversold → potential bounce
    elif d["rsi"] > 65:
        score += 1.5    # momentum
    else:
        score += 0.5

    # MACD crossover
    if d["macd_diff"] > 0:
        score += 1.5
    else:
        score -= 0.5

    # Volume spike (unusual activity)
    if d["volume_ratio"] >= 2.0:
        score += 2.0
    elif d["volume_ratio"] >= 1.5:
        score += 1.0

    # Moving average position
    if d["above_sma20"]:
        score += 0.5
    if d.get("above_sma50"):
        score += 0.5

    # Strong day move (but not a meme-pump)
    abs_move = abs(d["pct_change_1d"])
    if 2.0 <= abs_move <= 8.0:
        score += 1.0

    # Analyst upside
    if d["analyst_target"] and d["price"]:
        upside = (d["analyst_target"] - d["price"]) / d["price"]
        if upside > 0.15:
            score += 1.5
        elif upside > 0.05:
            score += 0.5

    return round(score, 2)


def get_top_pick() -> dict:
    """
    Main entry: scan the watchlist, score each stock,
    return the top pick with full data + news.
    """
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Scanning {len(WATCHLIST)} stocks …")
    results = []

    for ticker in WATCHLIST:
        print(f"  → {ticker}", end=" ", flush=True)
        data = fetch_ticker_data(ticker)
        if data:
            data["score"] = score_stock(data)
            data["news"]  = fetch_news_headlines(ticker)
            results.append(data)
            print(f"✓  (score={data['score']})")
        else:
            print("✗")

    if not results:
        raise RuntimeError("No stock data fetched. Check network / API keys.")

    results.sort(key=lambda x: x["score"], reverse=True)
    top = results[0]
    print(f"\n🏆  Top pick: {top['ticker']}  (score={top['score']})")
    return top


if __name__ == "__main__":
    pick = get_top_pick()
    print(json.dumps(pick, indent=2, default=str))
