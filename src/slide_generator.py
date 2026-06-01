"""
slide_generator.py
Creates a 5-slide Instagram carousel (1080x1080 each) using Pillow.
Branded dark-finance aesthetic: deep navy background, accent colors per signal.
"""

from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os
import io
from datetime import datetime

# --------------------------------------------------------------------------- #
# Design constants
# --------------------------------------------------------------------------- #
W, H = 1080, 1080
FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")

# Colors
BG        = (10, 14, 26)        # deep navy
BG2       = (18, 24, 40)        # card surface
ACCENT_G  = (0, 200, 120)       # BUY green
ACCENT_R  = (220, 60, 60)       # SELL red
ACCENT_O  = (240, 150, 40)      # HOLD orange
ACCENT_B  = (60, 140, 240)      # WATCH blue
WHITE     = (255, 255, 255)
GRAY      = (140, 150, 170)
GRAY_DIM  = (60, 70, 90)
GOLD      = (255, 195, 60)

SIGNAL_COLOR_MAP = {
    "green": ACCENT_G,
    "red":   ACCENT_R,
    "orange": ACCENT_O,
    "blue":  ACCENT_B,
}

RISK_COLOR_MAP = {
    "Low":      ACCENT_G,
    "Medium":   ACCENT_O,
    "High":     ACCENT_R,
    "Very High": (200, 40, 40),
}

PAGE_NAME = "MarketEdge Daily"
HANDLE    = "@marketedgedaily"


# --------------------------------------------------------------------------- #
# Font helpers (falls back to default if custom fonts not present)
# --------------------------------------------------------------------------- #
def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    try:
        fname = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        path = os.path.join(FONT_DIR, fname)
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _text_w(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]


def _centered(draw, text, y, font, color=WHITE, x_center=540):
    w = _text_w(draw, text, font)
    draw.text((x_center - w // 2, y), text, font=font, fill=color)


def _pill(draw, x, y, w, h, color, radius=20):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=color)


def _base_canvas(accent: tuple) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Subtle top accent bar
    draw.rectangle([0, 0, W, 6], fill=accent)

    # Bottom branding strip
    draw.rectangle([0, H - 70, W, H], fill=BG2)
    font_sm = _font(22)
    brand_font = _font(26, bold=True)
    lw = _text_w(draw, PAGE_NAME, brand_font)
    draw.text((540 - lw // 2, H - 50), PAGE_NAME, font=brand_font, fill=GOLD)

    return img, draw


# --------------------------------------------------------------------------- #
# SLIDE 1 – Cover: ticker + BIG signal
# --------------------------------------------------------------------------- #
def slide_cover(analysis: dict) -> Image.Image:
    accent = SIGNAL_COLOR_MAP.get(analysis["signal_color"], ACCENT_B)
    img, draw = _base_canvas(accent)

    # Date
    date_str = datetime.now().strftime("%B %d, %Y")
    _centered(draw, date_str, 60, _font(26), GRAY)

    # "STOCK OF THE DAY"
    _centered(draw, "STOCK OF THE DAY", 120, _font(32, bold=True), GRAY)

    # Ticker – huge
    _centered(draw, analysis["ticker"], 220, _font(180, bold=True), WHITE)

    # Company name
    _centered(draw, analysis["company_name"], 420, _font(34), GRAY)

    # Signal pill
    sig_text = f"  {analysis['signal']}  "
    sw = _text_w(draw, sig_text, _font(52, bold=True)) + 40
    pill_x = 540 - sw // 2
    _pill(draw, pill_x, 500, sw, 80, accent, radius=40)
    draw.text((pill_x + 20, 512), sig_text, font=_font(52, bold=True), fill=BG)

    # Price
    price_line = f"${analysis['current_price']:.2f}"
    _centered(draw, price_line, 620, _font(60, bold=True), WHITE)

    # 1-day change
    change_pct = analysis.get("pct_change_1d", 0) if "pct_change_1d" in analysis else 0
    chg_color  = ACCENT_G if change_pct >= 0 else ACCENT_R
    chg_str    = f"{'▲' if change_pct >= 0 else '▼'} {abs(change_pct):.2f}% today"
    _centered(draw, chg_str, 700, _font(36), chg_color)

    # Headline
    hl = analysis["headline"]
    if len(hl) > 45:
        mid = len(hl) // 2
        sp  = hl.rfind(" ", 0, mid)
        lines = [hl[:sp], hl[sp + 1:]]
    else:
        lines = [hl]
    for i, line in enumerate(lines):
        _centered(draw, line, 800 + i * 46, _font(34, bold=True), GOLD)

    # Slide counter
    _centered(draw, "1 / 5", H - 90, _font(22), GRAY)

    return img


# --------------------------------------------------------------------------- #
# SLIDE 2 – Key numbers
# --------------------------------------------------------------------------- #
def slide_numbers(analysis: dict) -> Image.Image:
    accent = SIGNAL_COLOR_MAP.get(analysis["signal_color"], ACCENT_B)
    img, draw = _base_canvas(accent)

    _centered(draw, "KEY NUMBERS", 60, _font(36, bold=True), WHITE)
    draw.rectangle([140, 110, 940, 113], fill=accent)

    metrics = [
        ("Current Price",  f"${analysis['current_price']:.2f}",   WHITE),
        ("Target Price",   f"${analysis['target_price']:.2f}",    accent),
        ("Stop Loss",      f"${analysis['stop_loss']:.2f}",       ACCENT_R),
        ("Upside Potential", f"+{analysis['upside_pct']:.1f}%",   accent),
        ("RSI (14)",       f"{analysis.get('rsi', 'N/A')}",       GRAY),
        ("Volume vs Avg",  f"{analysis.get('volume_ratio', 1):.1f}x", GRAY),
        ("Risk Level",     analysis["risk_level"],
            RISK_COLOR_MAP.get(analysis["risk_level"], ACCENT_O)),
        ("Time Horizon",   analysis["time_horizon"],               GOLD),
    ]

    y = 160
    for i, (label, value, color) in enumerate(metrics):
        row_bg = BG2 if i % 2 == 0 else BG
        draw.rectangle([80, y, W - 80, y + 70], fill=row_bg)
        draw.text((110, y + 18), label, font=_font(30), fill=GRAY)
        vw = _text_w(draw, value, _font(32, bold=True))
        draw.text((W - 110 - vw, y + 17), value, font=_font(32, bold=True), fill=color)
        y += 76

    _centered(draw, "2 / 5", H - 90, _font(22), GRAY)
    return img


# --------------------------------------------------------------------------- #
# SLIDE 3 – Catalysts & risks
# --------------------------------------------------------------------------- #
def slide_catalysts(analysis: dict) -> Image.Image:
    accent = SIGNAL_COLOR_MAP.get(analysis["signal_color"], ACCENT_B)
    img, draw = _base_canvas(accent)

    _centered(draw, "WHY THIS STOCK TODAY", 60, _font(34, bold=True), WHITE)
    draw.rectangle([140, 110, 940, 113], fill=accent)

    # Catalysts
    draw.text((100, 145), "CATALYSTS", font=_font(26, bold=True), fill=accent)
    y = 200
    for cat in analysis["catalysts"][:3]:
        draw.ellipse([100, y + 8, 122, y + 30], fill=accent)
        # Wrap long catalyst text
        words = cat.split()
        line, lines = "", []
        for w in words:
            test = f"{line} {w}".strip()
            if _text_w(draw, test, _font(28)) < 870:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
        for j, ln in enumerate(lines[:2]):
            draw.text((140, y + j * 36), ln, font=_font(28), fill=WHITE)
        y += max(70, 36 * len(lines[:2]) + 20)

    # Divider
    draw.rectangle([80, y + 10, W - 80, y + 13], fill=GRAY_DIM)
    y += 40

    # Risks
    draw.text((100, y), "RISKS TO WATCH", font=_font(26, bold=True), fill=ACCENT_R)
    y += 50
    for risk in analysis["risks"][:2]:
        draw.ellipse([100, y + 8, 122, y + 30], fill=ACCENT_R)
        words = risk.split()
        line, lines = "", []
        for w in words:
            test = f"{line} {w}".strip()
            if _text_w(draw, test, _font(28)) < 870:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
        for j, ln in enumerate(lines[:2]):
            draw.text((140, y + j * 36), ln, font=_font(28), fill=WHITE)
        y += max(70, 36 * len(lines[:2]) + 20)

    _centered(draw, "3 / 5", H - 90, _font(22), GRAY)
    return img


# --------------------------------------------------------------------------- #
# SLIDE 4 – 30-day price chart
# --------------------------------------------------------------------------- #
def slide_chart(analysis: dict) -> Image.Image:
    accent = SIGNAL_COLOR_MAP.get(analysis["signal_color"], ACCENT_B)

    closes = analysis.get("hist_close", [])
    dates  = analysis.get("hist_dates", [])

    if not closes:
        # Placeholder if no data
        img, draw = _base_canvas(accent)
        _centered(draw, "Chart unavailable", 500, _font(36), GRAY)
        return img

    # Build the matplotlib chart
    fig, ax = plt.subplots(figsize=(9, 6), facecolor="#0A0E1A")
    ax.set_facecolor("#0A0E1A")

    x = np.arange(len(closes))
    color_hex = "#{:02x}{:02x}{:02x}".format(*accent)

    ax.fill_between(x, closes, min(closes) * 0.995,
                    color=color_hex, alpha=0.18)
    ax.plot(x, closes, color=color_hex, linewidth=2.5)

    # SMA line
    if len(closes) >= 20:
        sma = np.convolve(closes, np.ones(10) / 10, mode="valid")
        ax.plot(np.arange(len(sma)) + 9, sma,
                color="#888FAA", linewidth=1.2, linestyle="--", alpha=0.7)

    ax.tick_params(colors="#8891AA", labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#1C2440")
    ax.xaxis.set_major_locator(plt.MaxNLocator(6))
    if dates:
        step = max(1, len(dates) // 6)
        ax.set_xticks(x[::step])
        ax.set_xticklabels(dates[::step], color="#8891AA", fontsize=9)
    ax.yaxis.set_major_formatter(plt.FormatStrFormatter("$%.0f"))

    ax.set_title(f"{analysis['ticker']} – 30 Day Price",
                 color="white", fontsize=14, pad=10, fontweight="bold")

    plt.tight_layout(pad=0.5)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)

    chart_img = Image.open(buf).convert("RGB")
    chart_img = chart_img.resize((900, 600))

    # Paste onto base canvas
    img, draw = _base_canvas(accent)
    _centered(draw, "30-DAY PRICE CHART", 60, _font(34, bold=True), WHITE)
    img.paste(chart_img, (90, 120))

    tech = analysis.get("technical_read", "")
    if tech:
        words = tech.split()
        line, lines = "", []
        for w in words:
            test = f"{line} {w}".strip()
            if _text_w(draw, test, _font(26)) < 900:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
        for i, ln in enumerate(lines[:3]):
            _centered(draw, ln, 756 + i * 36, _font(26), GRAY)

    _centered(draw, "4 / 5", H - 90, _font(22), GRAY)
    return img


# --------------------------------------------------------------------------- #
# SLIDE 5 – Disclaimer + follow CTA
# --------------------------------------------------------------------------- #
def slide_disclaimer(analysis: dict) -> Image.Image:
    accent = SIGNAL_COLOR_MAP.get(analysis["signal_color"], ACCENT_B)
    img, draw = _base_canvas(accent)

    _centered(draw, "⚠  IMPORTANT DISCLAIMER", 80, _font(34, bold=True), ACCENT_O)
    draw.rectangle([140, 130, 940, 133], fill=ACCENT_O)

    disclaimer = analysis.get("disclaimer",
        "Not financial advice. Educational purposes only. "
        "Always do your own research. Past performance does not guarantee future results.")

    words = disclaimer.split()
    line, lines = "", []
    for w in words:
        test = f"{line} {w}".strip()
        if _text_w(draw, test, _font(28)) < 880:
            line = test
        else:
            lines.append(line)
            line = w
    lines.append(line)

    y = 180
    for ln in lines:
        _centered(draw, ln, y, _font(28), WHITE)
        y += 46

    # Sector badge
    sector = analysis.get("sector", "")
    if sector:
        _centered(draw, f"Sector: {sector}", y + 30, _font(28), GRAY)

    # CTA box
    draw.rounded_rectangle([120, 640, W - 120, 800], radius=20, fill=BG2)
    _centered(draw, "💡 Follow for daily picks!", 660, _font(36, bold=True), GOLD)
    _centered(draw, HANDLE, 720, _font(30, bold=True), accent)
    _centered(draw, "Save this post + share with a fellow investor", 768, _font(26), GRAY)

    # Generated by label
    _centered(draw, "Generated by AI · MarketEdge Daily", 870, _font(22), GRAY_DIM)
    _centered(draw, datetime.now().strftime("%B %d, %Y"), 906, _font(22), GRAY_DIM)

    _centered(draw, "5 / 5", H - 90, _font(22), GRAY)
    return img


# --------------------------------------------------------------------------- #
# Main: generate all 5 slides → list of PIL Images
# --------------------------------------------------------------------------- #
def generate_carousel(analysis: dict, output_dir: str = "/tmp/slides") -> list[str]:
    """
    Returns list of file paths for the 5 carousel slides.
    """
    os.makedirs(output_dir, exist_ok=True)

    slides = [
        ("01_cover",      slide_cover(analysis)),
        ("02_numbers",    slide_numbers(analysis)),
        ("03_catalysts",  slide_catalysts(analysis)),
        ("04_chart",      slide_chart(analysis)),
        ("05_disclaimer", slide_disclaimer(analysis)),
    ]

    paths = []
    for name, img in slides:
        path = os.path.join(output_dir, f"{name}.jpg")
        img.save(path, "JPEG", quality=95)
        paths.append(path)
        print(f"[slide_generator] Saved {path}")

    return paths


if __name__ == "__main__":
    # Quick test with dummy data
    dummy_analysis = {
        "ticker": "NVDA", "company_name": "NVIDIA Corporation",
        "signal": "BUY", "signal_color": "green",
        "current_price": 875.0, "target_price": 1000.0, "stop_loss": 820.0,
        "upside_pct": 14.3, "risk_level": "Medium", "time_horizon": "4-8 weeks",
        "headline": "NVIDIA Eyes $1,000 as AI Demand Surges",
        "summary": "Strong momentum backed by AI chip demand and institutional buying.",
        "catalysts": ["AI chip demand outpacing supply", "Institutional accumulation at support", "Upcoming earnings beat anticipated"],
        "risks": ["Macro headwinds could dampen sentiment", "Valuation stretched at current PE"],
        "technical_read": "RSI at 61 signals momentum without overbought conditions. MACD shows fresh bullish crossover.",
        "instagram_caption": "NVDA is setting up beautifully...",
        "hashtags": "#nvidia #stocks",
        "disclaimer": "Not financial advice. Educational purposes only.",
        "sector": "Technology", "rsi": 61.4, "volume_ratio": 1.8,
        "pct_change_1d": 3.2,
        "hist_close": [780, 790, 800, 810, 820, 830, 840, 845, 850, 860, 870, 875],
        "hist_dates": ["01/01","01/02","01/03","01/04","01/05","01/06","01/07","01/08","01/09","01/10","01/11","01/12"],
    }
    paths = generate_carousel(dummy_analysis)
    print(f"\nGenerated {len(paths)} slides:")
    for p in paths:
        print(f"  {p}")
