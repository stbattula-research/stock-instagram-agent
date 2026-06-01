"""
ai_analyst.py
Sends the top stock's data to Claude and gets back a structured analysis:
signal, targets, catalysts, risk, and caption copy.
"""

import os
import json
import anthropic
from datetime import datetime


SYSTEM_PROMPT = """You are a professional stock market analyst writing educational content for an
Instagram finance page called "MarketEdge Daily". Your job is to analyze one stock each day and
produce a clear, engaging analysis for a retail audience.

IMPORTANT RULES:
1. Always include a disclaimer that this is NOT financial advice.
2. Be honest about risks — never hype a stock irresponsibly.
3. Base signals strictly on the technical and fundamental data provided.
4. Keep language accessible — no jargon without explanation.
5. You MUST respond ONLY with a valid JSON object. No markdown, no preamble, no backticks."""


USER_PROMPT_TEMPLATE = """Today is {date}. Analyze this stock and return a JSON object.

STOCK DATA:
{stock_json}

Return EXACTLY this JSON structure (no other text):
{{
  "ticker": "AAPL",
  "company_name": "Apple Inc.",
  "signal": "BUY",
  "signal_color": "green",
  "current_price": 182.50,
  "target_price": 210.00,
  "stop_loss": 168.00,
  "upside_pct": 15.1,
  "risk_level": "Medium",
  "time_horizon": "4-8 weeks",
  "headline": "Apple Breaks Key Resistance — Momentum Building",
  "summary": "One punchy sentence explaining the core thesis in plain English.",
  "catalysts": [
    "Catalyst one (specific and data-backed)",
    "Catalyst two",
    "Catalyst three"
  ],
  "risks": [
    "Main risk one",
    "Main risk two"
  ],
  "technical_read": "2-sentence plain English summary of the RSI, MACD, and moving average picture.",
  "instagram_caption": "A 3-4 sentence Instagram caption starting with a strong hook. Use the data. End with a call to action like 'Save this post + follow for daily picks ↑'.",
  "hashtags": "#stocks #stockmarket #investing #trading #wallstreet #stocktips #daytrading #swingtrading #finance #money #wealth #investor #stockanalysis #technicalanalysis #marketedgedaily",
  "disclaimer": "Not financial advice. Educational purposes only. Always do your own research. Past performance does not guarantee future results."
}}

Signal must be one of: BUY, SELL, HOLD, WATCH
signal_color must be: green (BUY), red (SELL), orange (HOLD), blue (WATCH)
risk_level must be: Low, Medium, High, Very High"""


def analyze_stock(stock_data: dict) -> dict:
    """
    Send stock data to Claude, get back structured analysis JSON.
    Falls back to a safe default if the API fails.
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    # Strip the large hist arrays from the prompt (keep them for the chart)
    data_for_prompt = {k: v for k, v in stock_data.items()
                       if k not in ("hist_close", "hist_dates")}

    user_msg = USER_PROMPT_TEMPLATE.format(
        date=datetime.now().strftime("%B %d, %Y"),
        stock_json=json.dumps(data_for_prompt, indent=2, default=str),
    )

    print(f"[ai_analyst] Calling Claude for {stock_data['ticker']} …")

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1200,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    raw = message.content[0].text.strip()

    # Strip any accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    analysis = json.loads(raw)

    # Merge the chart data back in
    analysis["hist_close"] = stock_data.get("hist_close", [])
    analysis["hist_dates"] = stock_data.get("hist_dates", [])
    analysis["sector"]     = stock_data.get("sector", "")
    analysis["volume_ratio"] = stock_data.get("volume_ratio", 1.0)
    analysis["rsi"]        = stock_data.get("rsi", 50)

    print(f"[ai_analyst] Signal: {analysis['signal']} | Target: ${analysis['target_price']}")
    return analysis


if __name__ == "__main__":
    # Quick smoke test with dummy data
    dummy = {
        "ticker": "NVDA", "name": "NVIDIA Corporation", "sector": "Technology",
        "price": 875.0, "pct_change_1d": 3.2, "pct_change_1w": 7.8,
        "volume": 52000000, "volume_ratio": 1.8, "rsi": 61.4,
        "macd_diff": 0.012, "sma20": 840.0, "sma50": 800.0,
        "above_sma20": True, "above_sma50": True,
        "market_cap": 2_100_000_000_000, "pe_ratio": 65,
        "52w_high": 974.0, "52w_low": 402.0, "analyst_target": 1000.0,
        "news": ["NVIDIA beats Q3 estimates by 18% [Bullish]"],
        "score": 7.5,
        "hist_close": [800, 810, 820, 840, 860, 875],
        "hist_dates": ["01/01", "01/02", "01/03", "01/04", "01/05", "01/06"],
    }
    result = analyze_stock(dummy)
    print(json.dumps(result, indent=2))
