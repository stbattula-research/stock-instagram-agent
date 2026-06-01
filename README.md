# 📈 MarketEdge Daily — Automated Stock Instagram Agent

> Analyzes the market every morning, picks **one stock**, generates a branded 5-slide carousel, and posts it to Instagram — fully automated, zero manual effort.

---

## How It Works

```
GitHub Actions (9:15 AM ET, Mon–Fri)
        ↓
  Fetch market data (yfinance + Alpha Vantage)
        ↓
  AI analysis (Claude API) → signal, targets, catalysts
        ↓
  Generate 5-slide carousel (Pillow + matplotlib)
        ↓
  Upload slides (Imgbb free)
        ↓
  Post carousel (Meta Graph API)
        ↓
  Telegram notification (optional)
```

---

## Setup (one-time, ~30 minutes)

### 1. Fork / clone this repo

```bash
git clone https://github.com/stbattula-research/stock-instagram-agent
cd stock-instagram-agent
```

### 2. Install dependencies (for local testing)

```bash
pip install -r requirements.txt
```

### 3. Get your API keys

| Service | Where | Cost |
|---------|-------|------|
| **Anthropic (Claude)** | https://console.anthropic.com | Pay-per-use (~$0.01/day) |
| **Alpha Vantage** | https://www.alphavantage.co/support/#api-key | Free (25 calls/day) |
| **Imgbb** | https://imgbb.com/pricing | Free (1000 uploads/day) |
| **Meta Graph API** | See section below | Free |
| **Telegram Bot** | https://t.me/BotFather | Free (optional) |

### 4. Set up Instagram Business API

1. Go to https://developers.facebook.com → Create App → Business
2. Add the **Instagram Graph API** product
3. Connect your Instagram Business/Creator account
4. Generate a **long-lived access token** (valid 60 days, can be refreshed)
5. Find your **Instagram User ID** (numeric) via:
   ```
   GET https://graph.facebook.com/v19.0/me/accounts?access_token=YOUR_TOKEN
   ```

### 5. Add secrets to GitHub

Go to your repo → **Settings → Secrets and variables → Actions → New repository secret**

Add each of these:

| Secret name | Value |
|-------------|-------|
| `ANTHROPIC_API_KEY` | Your Claude API key |
| `ALPHA_VANTAGE_API_KEY` | Your Alpha Vantage key |
| `IG_USER_ID` | Instagram numeric user ID |
| `IG_ACCESS_TOKEN` | Meta long-lived access token |
| `IMGBB_API_KEY` | Imgbb API key |
| `TELEGRAM_BOT_TOKEN` | Optional — Telegram bot token |
| `TELEGRAM_CHAT_ID` | Optional — your Telegram chat ID |

### 6. Test locally before automating

Create a `.env` file (never commit this):
```env
ANTHROPIC_API_KEY=sk-ant-...
ALPHA_VANTAGE_API_KEY=...
IG_USER_ID=...
IG_ACCESS_TOKEN=...
IMGBB_API_KEY=...
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

Run:
```bash
python main.py
```

Slides will be saved to `/tmp/slides/` — check them before your first live post.

### 7. Enable GitHub Actions

Push to GitHub. The workflow runs automatically at **9:15 AM ET every weekday**.

To trigger manually: **Actions → MarketEdge Daily → Run workflow**

---

## Slide Structure

| Slide | Content |
|-------|---------|
| 1 – Cover | Ticker, company, BUY/SELL/HOLD signal, current price |
| 2 – Numbers | Target price, stop loss, upside %, RSI, volume ratio |
| 3 – Catalysts | 3 bullish catalysts + 2 risks |
| 4 – Chart | 30-day price chart with SMA |
| 5 – Disclaimer | Legal disclaimer + follow CTA |

---

## Monetization Roadmap

- **0–1K followers**: Build content cadence, refine signal quality
- **1K–5K**: Add link-in-bio → affiliate broker sign-up (Robinhood, Webull, Tastytrade each pay $5–$50/referral)
- **5K–10K**: Launch paid "Premium Signals" tier on Gumroad ($9.99/mo)
- **10K+**: Brand sponsorships from fintech apps ($200–$2,000/post)

---

## Customization

- **Watchlist**: Edit `WATCHLIST` in `src/market_data.py`
- **Branding**: Change `PAGE_NAME` and `HANDLE` in `src/slide_generator.py`
- **Colors**: Modify `BG`, `ACCENT_*` constants in `src/slide_generator.py`
- **Schedule**: Edit the cron in `.github/workflows/daily_post.yml`
- **AI persona**: Modify `SYSTEM_PROMPT` in `src/ai_analyst.py`

---

## File Structure

```
stock-instagram-agent/
├── main.py                        # Orchestrator
├── requirements.txt
├── .env                           # Local secrets (never commit)
├── src/
│   ├── market_data.py             # yfinance + Alpha Vantage fetcher
│   ├── ai_analyst.py              # Claude API analysis
│   ├── slide_generator.py         # Pillow carousel generator
│   └── instagram_poster.py        # Meta Graph API poster
├── assets/
│   └── fonts/                     # DejaVu fonts (downloaded by CI)
├── logs/                          # Monthly JSONL run logs
└── .github/
    └── workflows/
        └── daily_post.yml         # GitHub Actions schedule
```

---

## Important Legal Note

All posts must include a disclaimer that this content is **not financial advice** and is for **educational purposes only**. This is handled automatically on slide 5 and in the caption. Do not remove it.

---

## Estimated Daily Cost

| Service | Cost |
|---------|------|
| Claude API (1 call/day) | ~$0.01–0.02 |
| Alpha Vantage | Free |
| Imgbb | Free |
| Meta Graph API | Free |
| GitHub Actions | Free |
| **Total** | **< $1/month** |
