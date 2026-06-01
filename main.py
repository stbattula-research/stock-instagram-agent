"""
main.py
Daily orchestrator for MarketEdge Daily Instagram agent.

Flow:
  1. Fetch market data → pick top stock
  2. AI analysis (Claude)
  3. Generate 5-slide carousel
  4. Post to Instagram
  5. Notify via Telegram (optional)
  6. Save run log

Run via:  python main.py
Or via GitHub Actions cron at 9:15 AM ET on trading days.
"""

import os
import sys
import json
import traceback
import requests
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Local modules
sys.path.insert(0, str(Path(__file__).parent / "src"))
from market_data    import get_top_pick
from ai_analyst     import analyze_stock
from slide_generator import generate_carousel
from instagram_poster import post_carousel

LOG_DIR  = Path(__file__).parent / "logs"
SLIDE_DIR = "/tmp/slides"


# --------------------------------------------------------------------------- #
# Telegram notifier (optional – set TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID)
# --------------------------------------------------------------------------- #
def notify_telegram(message: str) -> None:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id   = os.getenv("TELEGRAM_CHAT_ID")
    if not (bot_token and chat_id):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": message, "parse_mode": "Markdown"},
            timeout=10,
        )
    except Exception as e:
        print(f"[telegram] Failed to notify: {e}")


# --------------------------------------------------------------------------- #
# Run log
# --------------------------------------------------------------------------- #
def save_log(entry: dict) -> None:
    LOG_DIR.mkdir(exist_ok=True)
    log_file = LOG_DIR / f"{datetime.now().strftime('%Y-%m')}.jsonl"
    with open(log_file, "a") as f:
        f.write(json.dumps(entry, default=str) + "\n")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def run():
    start_ts = datetime.now()
    print(f"\n{'='*60}")
    print(f"  MarketEdge Daily Agent  —  {start_ts.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    log_entry = {
        "run_at": start_ts.isoformat(),
        "status": "started",
        "ticker": None,
        "signal": None,
        "media_id": None,
        "error": None,
    }

    try:
        # ------------------------------------------------------------------
        # 1. Market data
        # ------------------------------------------------------------------
        print("── STEP 1: Market data fetch ──")
        stock_data = get_top_pick()
        log_entry["ticker"] = stock_data["ticker"]
        print(f"   Top pick: {stock_data['ticker']} (score={stock_data['score']})\n")

        # ------------------------------------------------------------------
        # 2. AI analysis
        # ------------------------------------------------------------------
        print("── STEP 2: AI analysis ──")
        analysis = analyze_stock(stock_data)
        log_entry["signal"]       = analysis["signal"]
        log_entry["target_price"] = analysis["target_price"]
        print(f"   Signal: {analysis['signal']}  Target: ${analysis['target_price']}\n")

        # ------------------------------------------------------------------
        # 3. Generate slides
        # ------------------------------------------------------------------
        print("── STEP 3: Generating carousel slides ──")
        slide_paths = generate_carousel(analysis, output_dir=SLIDE_DIR)
        print(f"   {len(slide_paths)} slides generated\n")

        # ------------------------------------------------------------------
        # 4. Post to Instagram
        # ------------------------------------------------------------------
        print("── STEP 4: Posting to Instagram ──")
        media_id = post_carousel(slide_paths, analysis)
        log_entry["media_id"] = media_id
        print(f"   Posted! Media ID: {media_id}\n")

        # ------------------------------------------------------------------
        # 5. Notify
        # ------------------------------------------------------------------
        elapsed = (datetime.now() - start_ts).seconds
        msg = (
            f"✅ *MarketEdge Daily posted!*\n"
            f"📈 *{analysis['ticker']}* — {analysis['signal']}\n"
            f"Target: ${analysis['target_price']:.2f} | "
            f"Upside: {analysis['upside_pct']:.1f}%\n"
            f"⏱ Completed in {elapsed}s"
        )
        notify_telegram(msg)

        log_entry["status"]  = "success"
        log_entry["elapsed"] = elapsed

        print(f"\n{'='*60}")
        print(f"  ✅  Done in {elapsed}s")
        print(f"{'='*60}\n")

    except Exception as e:
        tb = traceback.format_exc()
        print(f"\n❌ FAILED: {e}\n{tb}")
        log_entry["status"] = "error"
        log_entry["error"]  = str(e)
        notify_telegram(f"❌ *MarketEdge Daily FAILED*\n`{e}`")
        sys.exit(1)

    finally:
        save_log(log_entry)


if __name__ == "__main__":
    run()
