import datetime
import email.utils
import html
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
    from PIL import Image, ImageDraw, ImageFont

DATA_FILE = Path("data/articles.json")
DIST = Path("dist")
SITE_URL = "https://citypaycompare.com"
ADSENSE_CLIENT = ""     # 过审后填入 ca-pub-XXXXXXXXXXXXXXXX

CANONICAL_HOST = "citypaycompare.com"
LEGACY_REDIRECTS = {}
FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="CP">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34D399"/><stop offset="1" stop-color="#38BDF8"/></linearGradient></defs>
  <rect width="64" height="64" rx="14" fill="url(#g)"/>
  <circle cx="50" cy="14" r="5" fill="#A78BFA"/>
  <text x="32" y="41" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="900" fill="#0B0F19">CP</text>
</svg>
"""


def canonical_path(path):
    """Return the extensionless URL path used as this site's canonical form."""
    path = str(path or "/")
    suffix = ""
    for marker in ("?", "#"):
        if marker in path:
            path, tail = path.split(marker, 1)
            suffix = marker + tail
            break
    if path.endswith("/index.html"):
        path = path[:-len("index.html")]
    elif path.endswith(".html"):
        path = path[:-len(".html")]
    return (path or "/") + suffix


def normalize_url(url):
    url = str(url)
    if url.startswith(SITE_URL):
        return SITE_URL + canonical_path(url[len(SITE_URL):] or "/")
    return url


def normalize_html_links(markup):
    """Normalize internal page links without rewriting external .html links."""
    pattern = re.compile(r'(href=)(["\'])((?:' + re.escape(SITE_URL) + r')?/[^"\'<>]*?\.html)((?:[?#][^"\'<>]*)?)\2')
    def repl(match):
        prefix, quote, target, suffix = match.groups()
        if target.startswith(SITE_URL):
            target = normalize_url(target)
        else:
            target = canonical_path(target)
        return f"{prefix}{quote}{target}{suffix or ''}{quote}"
    return pattern.sub(repl, markup)


# --- A5 E-E-A-T minimal set (2026-12-20): editorial byline, dates, sources ---
EDITORIAL_TEAM = "CityPayCompare Editorial Team"
PAGE_UPDATED = "2026-12-20"  # date byline/source/methodology links were added/expanded
CALCULATOR_UPDATED = "2026-12-30"  # equivalent-salary formula + break-even display revised


def article_updated_date(article):
    """Real page-updated date for a guide: never earlier than publication.

    Uses the article's own ``updated`` field when a correction is made,
    otherwise the later of its publication date and the 2026-12-20
    sourcing/byline revision.
    """
    candidates = [PAGE_UPDATED, str(article.get("date") or "")]
    if article.get("updated"):
        candidates.append(str(article["updated"]))
    return max(c for c in candidates if c)
# Official source pages, each verified reachable (HTTP 200) on 2026-12-20.
SOURCE_LINKS = {
    "Expat Taxes": [
        ("IRS: Foreign Earned Income Exclusion", "https://www.irs.gov/individuals/international-taxpayers/foreign-earned-income-exclusion"),
        ("IRS: Foreign Tax Credit", "https://www.irs.gov/individuals/international-taxpayers/foreign-tax-credit"),
        ("IRS: International taxpayers", "https://www.irs.gov/individuals/international-taxpayers"),
    ],
    "Expat Banking": [
        ("Federal Reserve H.10 daily exchange rates", "https://www.federalreserve.gov/releases/h10/"),
        ("ECB euro foreign-exchange reference rates", "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"),
    ],
    "Expat Healthcare": [
        ("HealthCare.gov (US coverage basics)", "https://www.healthcare.gov/"),
    ],
}
CITY_SOURCES = [
    ("World Bank (country economic data)", "https://www.worldbank.org/en/home"),
    ("Federal Reserve H.10 daily exchange rates", "https://www.federalreserve.gov/releases/h10/"),
    ("ECB euro foreign-exchange reference rates", "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"),
]

def byline_html(date_str, updated_str=None):
    updated_str = max(str(updated_str or PAGE_UPDATED), str(date_str))
    return (
        '<p class="text-xs sm:text-sm text-slate-400 mb-5">By '
        f'<span class="font-bold text-slate-200">{EDITORIAL_TEAM}</span> · '
        f'Published <time datetime="{html.escape(date_str)}">{html.escape(date_str)}</time> · '
        f'Page updated <time datetime="{html.escape(updated_str)}">{html.escape(updated_str)}</time> · '
        '<a href="/methodology.html" class="text-sky-400 hover:underline">Methodology &amp; data sources</a></p>'
    )

def sources_html(links):
    items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener noreferrer" class="text-sky-400 hover:underline">{html.escape(name)}</a></li>'
        for name, url in links)
    extra = (f'<ul class="list-disc ps-5 text-xs sm:text-sm space-y-1 mt-2">{items}</ul>' if items else "")
    return ('<section class="mt-10 rounded-2xl bg-slate-900 border border-slate-800 p-5">'
            '<h2 class="text-base font-extrabold text-white mb-2">Sources &amp; method</h2>'
            '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed">Salary, rent, and living-cost '
            'figures here are editorial modelled estimates for a benchmark household, not live quotes or '
            'official statistics for any individual. How the model works, what it assumes, and where it '
            'stops being reliable: <a href="/methodology.html" class="text-sky-400 hover:underline">'
            'methodology &amp; data sources</a>.</p>' + extra + '</section>')


def write_site_infrastructure():
    """Write canonical-host redirects and brand assets into the Pages output."""
    DIST.mkdir(parents=True, exist_ok=True)
    (DIST / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    redirect_lines = ["/index.html / 301"]
    if CANONICAL_HOST == "yallaplayguide.com":
        redirect_lines.append("/en/index.html /en/ 301")
    for old, new in LEGACY_REDIRECTS.items():
        redirect_lines.append(f"{old} {new} 301")
        redirect_lines.append(f"{old}.html {new} 301")
        stale = DIST / old.lstrip("/")
        for candidate in (stale.with_suffix(".html"), DIST / "pins" / f"{stale.name}.png"):
            if candidate.exists():
                candidate.unlink()
    (DIST / "_redirects").write_text("\n".join(redirect_lines) + "\n", encoding="utf-8")
    worker = """const CANONICAL_HOST = "__CANONICAL_HOST__";
const LEGACY_REDIRECTS = __LEGACY_REDIRECTS__;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const isCanonicalHost = url.hostname === CANONICAL_HOST;
    const isWwwHost = url.hostname === `www.${CANONICAL_HOST}`;

    if (url.pathname === "/favicon.ico") {
      url.pathname = "/favicon.svg";
      if (isWwwHost) url.hostname = CANONICAL_HOST;
      return Response.redirect(url.toString(), 301);
    }

    if (isCanonicalHost || isWwwHost) {
      let path = url.pathname;
      if (path.endsWith("/index.html")) {
        path = path.slice(0, -"index.html".length) || "/";
      } else if (path.endsWith(".html")) {
        path = path.slice(0, -".html".length);
      }
      if (Object.prototype.hasOwnProperty.call(LEGACY_REDIRECTS, path)) {
        path = LEGACY_REDIRECTS[path];
      }
      if (isWwwHost || path !== url.pathname) {
        url.protocol = "https:";
        url.hostname = CANONICAL_HOST;
        url.pathname = path;
        return Response.redirect(url.toString(), 301);
      }
    }

    return env.ASSETS.fetch(request);
  },
};
""".replace("__CANONICAL_HOST__", CANONICAL_HOST).replace(
        "__LEGACY_REDIRECTS__", json.dumps(LEGACY_REDIRECTS)
    )
    worker_dir = DIST.parent / "src"
    worker_dir.mkdir(exist_ok=True)
    (worker_dir / "worker.js").write_text(worker, encoding="utf-8")
    (DIST / ".assetsignore").write_text("_worker.js\n", encoding="utf-8")
    stale_worker = DIST / "_worker.js"
    if stale_worker.exists():
        stale_worker.unlink()

PINTEREST_VERIFY = ""   # 如用 HTML 标签认领域名，填入 p:domain_verify 的 content 值

GUMROAD_URL = "https://rokhjow.gumroad.com/l/shrdwd"


def gumroad_cta_html():
    return f"""
    <div class="my-8 p-5 sm:p-6 rounded-2xl bg-gradient-to-r from-emerald-950/70 via-slate-900 to-sky-950/70 border border-emerald-400/40 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 shadow-xl">
      <div>
        <div class="inline-block px-2.5 py-0.5 rounded bg-emerald-400/20 text-emerald-300 text-[10px] font-extrabold tracking-wide mb-1.5">PRO OFFLINE TOOLKIT · INSTANT DOWNLOAD</div>
        <div class="text-base sm:text-lg font-black text-white">2026 Global Relocation &amp; Offer Comparison Toolkit (Excel + PDF)</div>
        <div class="text-xs sm:text-sm text-slate-300 mt-1">Compare 3 competing offers side-by-side, model 5-year net savings across 20 cities, and use our printable 90-day negotiation checklist.</div>
      </div>
      <a href="{GUMROAD_URL}" target="_blank" rel="noopener noreferrer" class="px-5 py-3 rounded-xl bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-black text-xs sm:text-sm whitespace-nowrap shrink-0 transition-all">Get Toolkit ($15) →</a>
    </div>
    <div class="my-6 rounded-2xl bg-gradient-to-r from-sky-950/85 via-slate-900 to-indigo-950/85 border border-sky-500/35 p-5 sm:p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div>
        <div class="inline-block px-2.5 py-0.5 rounded bg-sky-400/15 text-sky-300 text-[11px] font-extrabold uppercase tracking-wider mb-2">Global Expat &amp; Nomad Medical Coverage · Partner</div>
        <h3 class="text-base sm:text-lg font-black text-white mb-1">Moving Abroad? Cover Your Health &amp; Travel in 175+ Countries</h3>
        <p class="text-xs sm:text-sm text-slate-300 max-w-2xl">SafetyWing Nomad Insurance offers flexible monthly travel &amp; emergency medical coverage you can start even after arriving abroad—ideal for remote workers, expats, and relocators.</p>
        <p class="text-[11px] text-slate-400 mt-1.5">Partner disclosure: We may earn a commission at no extra cost to you.</p>
      </div>
      <a href="https://safetywing.com/nomad-insurance?referenceID=26653489&amp;utm_source=26653489&amp;utm_medium=Ambassador" target="_blank" rel="noopener noreferrer sponsored" class="px-5 py-3 rounded-xl bg-sky-400 hover:bg-sky-300 text-slate-950 font-black text-xs sm:text-sm whitespace-nowrap shrink-0 transition-all">Check SafetyWing Rates →</a>
    </div>"""

CITIES = [
    {"slug": "new-york", "name": "New York", "country": "USA", "region": "North America", "rent": 3600, "living": 1850, "tax": 31, "cur": "USD", "fx": 1.0, "note": "Top global salaries, high federal + state + city tax and Manhattan/Brooklyn rent."},
    {"slug": "san-francisco", "name": "San Francisco", "country": "USA", "region": "North America", "rent": 3350, "living": 1750, "tax": 32, "cur": "USD", "fx": 1.0, "note": "AI and tech epicenter with high equity comp and California state income tax."},
    {"slug": "austin", "name": "Austin", "country": "USA", "region": "North America", "rent": 1850, "living": 1350, "tax": 22, "cur": "USD", "fx": 1.0, "note": "Zero Texas state income tax with a major tech hub and lower housing costs than coastal US cities."},
    {"slug": "london", "name": "London", "country": "UK", "region": "Europe", "rent": 2750, "living": 1550, "tax": 31, "cur": "GBP", "fx": 0.79, "note": "Europe's premier finance and tech hub; strong career upside paired with steep Zone 1–2 rents."},
    {"slug": "dubai", "name": "Dubai", "country": "UAE", "region": "Middle East", "rent": 2250, "living": 1350, "tax": 0, "cur": "AED", "fx": 3.67, "note": "0% personal income tax, fast-growing remote & expat ecosystem, and high savings rate potential."},
    {"slug": "riyadh", "name": "Riyadh", "country": "Saudi Arabia", "region": "Middle East", "rent": 1450, "living": 1050, "tax": 0, "cur": "SAR", "fx": 3.75, "note": "0% personal income tax with surging Vision 2030 expat demand and competitive housing packages."},
    {"slug": "singapore", "name": "Singapore", "country": "Singapore", "region": "Asia", "rent": 2850, "living": 1400, "tax": 11, "cur": "SGD", "fx": 1.34, "note": "Asia's premier wealth and tech hub with very low personal income tax but premium condo rents."},
    {"slug": "tokyo", "name": "Tokyo", "country": "Japan", "region": "Asia", "rent": 1150, "living": 1050, "tax": 26, "cur": "JPY", "fx": 152.0, "note": "Exceptional safety, transit, and dining value for USD/EUR earners with modest central apartment rents."},
    {"slug": "zurich", "name": "Zurich", "country": "Switzerland", "region": "Europe", "rent": 2900, "living": 2100, "tax": 19, "cur": "CHF", "fx": 0.88, "note": "Europe's highest nominal salaries and relatively low Swiss income tax offset by high everyday prices."},
    {"slug": "toronto", "name": "Toronto", "country": "Canada", "region": "North America", "rent": 1950, "living": 1300, "tax": 29, "cur": "CAD", "fx": 1.38, "note": "Major North American tech/finance center with lower USD rent than NYC and public healthcare."},
    {"slug": "sydney", "name": "Sydney", "country": "Australia", "region": "Oceania", "rent": 2350, "living": 1500, "tax": 28, "cur": "AUD", "fx": 1.53, "note": "High coastal quality of life and strong APAC salaries with tight inner-city rental supply."},
    {"slug": "berlin", "name": "Berlin", "country": "Germany", "region": "Europe", "rent": 1550, "living": 1150, "tax": 37, "cur": "EUR", "fx": 0.92, "note": "Startup capital of continental Europe with strong worker protections and higher progressive taxes."},
    {"slug": "amsterdam", "name": "Amsterdam", "country": "Netherlands", "region": "Europe", "rent": 2250, "living": 1350, "tax": 34, "cur": "EUR", "fx": 0.92, "note": "English-friendly European HQ hub; expat tax rulings can materially boost first-5-year net pay."},
    {"slug": "lisbon", "name": "Lisbon", "country": "Portugal", "region": "Europe", "rent": 1500, "living": 950, "tax": 28, "cur": "EUR", "fx": 0.92, "note": "Top European digital nomad base combining Atlantic lifestyle, mild weather, and strong community."},
    {"slug": "madrid", "name": "Madrid", "country": "Spain", "region": "Europe", "rent": 1450, "living": 1000, "tax": 27, "cur": "EUR", "fx": 0.92, "note": "Vibrant European capital with Spain's Digital Nomad Visa and Beckham Law flat-tax option for eligible movers."},
    {"slug": "dublin", "name": "Dublin", "country": "Ireland", "region": "Europe", "rent": 2350, "living": 1350, "tax": 33, "cur": "EUR", "fx": 0.92, "note": "EMEA headquarters for major US tech giants with high English-speaking tech comp."},
    {"slug": "paris", "name": "Paris", "country": "France", "region": "Europe", "rent": 1850, "living": 1350, "tax": 33, "cur": "EUR", "fx": 0.92, "note": "Growing AI research hub with strong transit and culture, balanced by French social contributions."},
    {"slug": "seoul", "name": "Seoul", "country": "South Korea", "region": "Asia", "rent": 1100, "living": 1050, "tax": 22, "cur": "KRW", "fx": 1380.0, "note": "Ultra-fast connectivity, modern infrastructure, and strong value for remote earners."},
    {"slug": "bangkok", "name": "Bangkok", "country": "Thailand", "region": "Asia", "rent": 750, "living": 750, "tax": 15, "cur": "THB", "fx": 34.5, "note": "High-luxury-per-dollar Asian hub popular with location-independent founders and remote engineers."},
    {"slug": "bali", "name": "Bali (Canggu/Ubud)", "country": "Indonesia", "region": "Asia", "rent": 900, "living": 750, "tax": 15, "cur": "IDR", "fx": 15800.0, "note": "Global remote-work magnet offering villas, coworking, and high geo-arbitrage savings."},
]

CITY_MAP = {c["slug"]: c for c in CITIES}

TOP_PAIRS = [
    ("new-york", "dubai"),
    ("london", "dubai"),
    ("new-york", "london"),
    ("san-francisco", "tokyo"),
    ("london", "singapore"),
    ("new-york", "tokyo"),
    ("new-york", "lisbon"),
    ("austin", "dubai"),
    ("london", "zurich"),
    ("new-york", "singapore"),
    ("toronto", "london"),
    ("sydney", "singapore"),
    ("berlin", "zurich"),
    ("london", "amsterdam"),
    ("new-york", "austin"),
    ("san-francisco", "dubai"),
    ("london", "madrid"),
    ("dubai", "singapore"),
    ("tokyo", "bangkok"),
    ("dubai", "riyadh"),
]


def load_font(size, bold=False):
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap_text_px(draw, text, font, max_w, max_lines):
    words = str(text or "").split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for w in words[1:]:
        test = cur + " " + w
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = kept[-1]
    while last and draw.textbbox((0, 0), last + "...", font=font)[2] > max_w:
        parts = last.rsplit(" ", 1)
        if len(parts) == 1:
            last = last[:-1]
        else:
            last = parts[0]
    kept[-1] = (last.rstrip(" ,;:-") + "...") if last else "..."
    return kept


def _fit_single_line(draw, text, max_w, start_size, min_size=18, bold=True):
    txt = str(text or "").strip()
    for sz in range(start_size, min_size - 1, -2):
        font = load_font(sz, bold=bold)
        if draw.textbbox((0, 0), txt, font=font)[2] <= max_w:
            return txt, font
    font = load_font(min_size, bold=bold)
    words = txt.split()
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test + "...", font=font)[2] <= max_w:
            cur = test
        else:
            break
    return (cur.rstrip(" ,;:-") + "...") if cur else txt[:24], font


def generate_pin_image(out_path, badge, headline, subline, cards):
    W, H = 1000, 1500
    BG = (246, 251, 249)
    CARD_BG = (255, 255, 255)
    CARD_BORDER = (203, 213, 225)
    PRIMARY = (5, 150, 105)
    PILL_BG = (209, 250, 229)
    PILL_TXT = (6, 95, 70)
    H1_COLOR = (15, 23, 42)
    SUB_COLOR = (71, 85, 105)
    VAL_COLOR = (15, 23, 42)
    NOTE_COLOR = (100, 116, 139)
    CTA_TXT_COLOR = (255, 255, 255)
    PALETTE = [(5, 150, 105), (2, 132, 199), (124, 58, 237)]
    CTA_TEXT = 'Free Calculator -> CityPayCompare.com'

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([(0, 0), (W, 20)], fill=PRIMARY)

    # Dynamic auto-sizing brand pill (never overflows border)
    badge_txt, f_pill = _fit_single_line(draw, str(badge).upper(), W - 220, start_size=26, min_size=18, bold=True)
    pb = draw.textbbox((0, 0), badge_txt, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    pill_w = min(pw + 64, W - 160)
    pill_h = max(ph + 30, 58)
    draw.rounded_rectangle([(80, 68), (80 + pill_w, 68 + pill_h)], radius=pill_h // 2, fill=PILL_BG, outline=PRIMARY, width=3)
    draw.text((80 + (pill_w - pw) // 2, 68 + (pill_h - ph) // 2 - pb[1]), badge_txt, fill=PILL_TXT, font=f_pill)

    # Dynamic word-wrapped headline (auto-scales so full title fits cleanly)
    max_text_w = W - 160
    h1_lines, f_h1, line_h = [], load_font(56, bold=True), 68
    for sz in (62, 56, 50, 44):
        f_try = load_font(sz, bold=True)
        raw_words = _wrap_text_px(draw, headline, f_try, max_text_w, max_lines=10)
        if len(raw_words) <= 3:
            h1_lines, f_h1, line_h = raw_words, f_try, int(sz * 1.24)
            break
    else:
        f_h1 = load_font(44, bold=True)
        h1_lines = _wrap_text_px(draw, headline, f_h1, max_text_w, max_lines=4)
        line_h = 56

    y = 68 + pill_h + 38
    for line in h1_lines:
        draw.text((80, y), line, fill=H1_COLOR, font=f_h1)
        y += line_h

    # Clean word-wrapped subline (max 2 lines)
    f_sub = load_font(30, bold=False)
    y += 14
    for line in _wrap_text_px(draw, subline, f_sub, max_text_w, max_lines=2):
        draw.text((80, y), line, fill=SUB_COLOR, font=f_sub)
        y += 42

    # 3 Clean Data Cards with left accent strip
    cy = max(y + 40, 550)
    card_h = 212
    card_inner_w = W - 240
    for idx, (label, val, note) in enumerate(cards[:3]):
        accent = PALETTE[idx % len(PALETTE)]
        draw.rounded_rectangle([(80, cy), (W - 80, cy + card_h)], radius=26, fill=CARD_BG, outline=CARD_BORDER, width=2)
        draw.rounded_rectangle([(80, cy), (98, cy + card_h)], radius=8, fill=accent)
        lbl_txt, f_lbl = _fit_single_line(draw, label, card_inner_w, start_size=28, min_size=20, bold=True)
        val_txt, f_val = _fit_single_line(draw, val, card_inner_w, start_size=48, min_size=28, bold=True)
        note_txt, f_note = _fit_single_line(draw, note, card_inner_w, start_size=25, min_size=18, bold=False)
        draw.text((126, cy + 26), lbl_txt, fill=accent, font=f_lbl)
        draw.text((126, cy + 74), val_txt, fill=VAL_COLOR, font=f_val)
        draw.text((126, cy + 152), note_txt, fill=NOTE_COLOR, font=f_note)
        cy += card_h + 28

    # Bottom CTA pill (centered)
    draw.rounded_rectangle([(80, H - 170), (W - 80, H - 72)], radius=24, fill=PRIMARY)
    cta_fit, f_cta = _fit_single_line(draw, CTA_TEXT, W - 220, start_size=30, min_size=22, bold=True)
    bbox = draw.textbbox((0, 0), cta_fit, font=f_cta)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, H - 121 - th // 2 - bbox[1]), cta_fit, fill=CTA_TXT_COLOR, font=f_cta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path.stat().st_size



def calc_equivalent(c1, c2, gross_usd):
    net1 = gross_usd * (1 - c1["tax"] / 100.0)
    cost1 = (c1["rent"] + c1["living"]) * 12
    sav1 = net1 - cost1
    cost2 = (c2["rent"] + c2["living"]) * 12
    # Same net savings, even when sav1 is negative: never floor it at zero.
    # Gross is back-solved through the target city's tax rate.
    needed_net2 = cost2 + sav1
    equiv_gross2 = needed_net2 / (1 - c2["tax"] / 100.0)
    # Break-even is a separate figure: gross covering target costs, $0 savings.
    break_even_gross2 = cost2 / (1 - c2["tax"] / 100.0)
    same_gross_net2 = gross_usd * (1 - c2["tax"] / 100.0)
    same_gross_sav2 = same_gross_net2 - cost2
    return {
        "net1_mo": round(net1 / 12),
        "cost1_mo": c1["rent"] + c1["living"],
        "sav1_mo": round(sav1 / 12),
        "cost2_mo": c2["rent"] + c2["living"],
        "equiv_gross2": round(equiv_gross2 / 100) * 100,
        "break_even_gross2": round(break_even_gross2 / 100) * 100,
        "same_gross_sav2_mo": round(same_gross_sav2 / 12),
        "sav_diff_yr": round(same_gross_sav2 - sav1),
    }


def render_page(title, desc, body_html, canonical_path="/", schema_json=None, og_image=None):
    canonical_path = globals()["canonical_path"](canonical_path)
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense script activates once ADSENSE_CLIENT is set -->"
    )
    pin_verify_tag = (
        f'<meta name="p:domain_verify" content="{PINTEREST_VERIFY}" />'
        if PINTEREST_VERIFY
        else ""
    )
    og_img_tag = f'<meta property="og:image" content="{og_image}" />' if og_image else ""
    schema_tag = (
        f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>'
        if schema_json
        else ""
    )
    rendered = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <title>{html.escape(title)} | CityPayCompare</title>
  <meta name="description" content="{html.escape(desc)}" />
  <meta property="og:title" content="{html.escape(title)} | CityPayCompare" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:type" content="website" />
  {og_img_tag}
  {pin_verify_tag}
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
  <link rel="alternate" type="application/rss+xml" title="CityPayCompare RSS" href="{SITE_URL}/rss.xml" />
  {adsense_tag}
  {schema_tag}
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <style>
    html, body {{ background-color: #090D16; color: #F1F5F9; overflow-x: hidden; }}
    .grad-text {{ background: linear-gradient(135deg,#34D399,#38BDF8 55%,#A78BFA); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .glass {{ background: rgba(9,13,22,0.92); backdrop-filter: blur(12px); }}
  </style>
</head>
<body class="font-sans antialiased min-h-screen flex flex-col">
  <header class="sticky top-0 z-30 glass border-b border-slate-800">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-2">
      <a href="/" class="flex items-center gap-2.5">
        <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-400 to-sky-500 flex items-center justify-center text-slate-950 font-black text-sm">CP</span>
        <span class="leading-tight">
          <span class="block font-black text-white text-sm sm:text-base">CityPayCompare</span>
          <span class="block text-[10px] text-emerald-400 font-semibold">Global Salary &amp; Cost of Living</span>
        </span>
      </a>
      <nav class="flex items-center gap-1.5 sm:gap-3 text-xs font-bold text-slate-300">
        <a href="/" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-emerald-300">Salary Calc</a>
        <a href="/tools/relocation-budget.html" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-sky-400 text-sky-300 hidden sm:inline">Move Budget</a>
        <a href="/tools/remote-savings.html" class="hover:text-white hidden md:inline">Geo-Arbitrage</a>
        <a href="/guides.html" class="px-3 py-1.5 rounded-lg bg-emerald-400 text-slate-950 font-extrabold">Guides</a>
      </nav>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 py-7 flex-1 w-full">
    {body_html}
  </main>

  <footer class="border-t border-slate-800 bg-slate-950/80 mt-12">
    <div class="max-w-5xl mx-auto px-4 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
      <div>© {datetime.date.today().year} CityPayCompare.com · Expat &amp; Remote Salary Benchmarks</div>
      <div class="flex flex-wrap items-center gap-4 font-semibold">
        <a href="/rss.xml" class="hover:text-emerald-400">RSS Feed</a>
        <a href="/methodology.html" class="hover:text-white">Methodology</a>
        <a href="/about.html" class="hover:text-white">About</a>
        <a href="/privacy.html" class="hover:text-white">Privacy</a>
        <a href="/terms.html" class="hover:text-white">Terms</a>
        <a href="/disclaimer.html" class="hover:text-white">Disclosure</a>
        <a href="/contact.html" class="hover:text-white">Contact</a>
      </div>
    </div>
  </footer>
</body>
</html>"""
    return normalize_html_links(rendered)


def home_calculator_html(articles):
    cities_json = json.dumps(CITIES, ensure_ascii=False)
    options_html = "".join(f'<option value="{c["slug"]}">{c["name"]}, {c["country"]}</option>' for c in CITIES)
    pair_links = "".join(
        f'<a href="/compare/{a}-vs-{b}.html" class="p-3.5 rounded-xl bg-slate-900 border border-slate-800 hover:border-emerald-400/60 flex items-center justify-between text-xs sm:text-sm font-bold text-slate-200 hover:text-emerald-300 transition-all">'
        f'<span>{CITY_MAP[a]["name"]} vs {CITY_MAP[b]["name"]}</span><span class="text-slate-500">→</span></a>'
        for a, b in TOP_PAIRS
    )
    art_cards = "".join(
        f'<article class="rounded-2xl bg-slate-900 border border-slate-800 hover:border-sky-400/50 p-5 flex flex-col justify-between">'
        f'<div><div class="text-[11px] font-bold text-sky-400 mb-1">{html.escape(a.get("category","Relocation"))} · {html.escape(a["date"])}</div>'
        f'<h3 class="text-base font-extrabold text-white mb-2"><a href="/articles/{a["id"]}.html" class="hover:text-emerald-400">{html.escape(a["title"])}</a></h3>'
        f'<p class="text-xs text-slate-400 leading-relaxed">{html.escape(a["excerpt"])}</p></div>'
        f'<a href="/articles/{a["id"]}.html" class="mt-3 text-xs font-extrabold text-emerald-400">Read Guide →</a></article>'
        for a in articles[:4]
    )

    return f"""
    <section class="mb-10">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">
        2026 GLOBAL PURCHASING POWER &amp; TAX CALCULATOR
      </div>
      <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">
        What Is Your Salary <span class="grad-text">Actually Worth</span> Abroad?
      </h1>
      <p class="text-sm sm:text-base text-slate-300 max-w-2xl mb-6">
        Compare real after-tax take-home pay, 1-bedroom rent, monthly living costs, and net savings across 20 top global cities—plus instant shareable results.
      </p>

      <div class="rounded-3xl bg-slate-900 border border-slate-800 p-5 sm:p-6 shadow-2xl space-y-5">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">Current City</label>
            <select id="c-from" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">{options_html}</select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">Target City</label>
            <select id="c-to" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">{options_html}</select>
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">Annual Gross Salary (USD)</label>
            <input id="c-sal" type="number" min="0" step="5000" value="120000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white font-bold" />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div class="p-4 rounded-2xl bg-slate-950 border border-emerald-500/40">
            <div class="text-xs text-emerald-300 font-bold">Equivalent Salary (Same Net Savings)</div>
            <div id="r-equiv" class="text-2xl sm:text-3xl font-black text-emerald-400 mt-1">$60,600</div>
            <div id="r-equiv-local" class="text-[11px] text-slate-400 mt-1">Matches your current net savings, even if negative</div>
          </div>
          <div class="p-4 rounded-2xl bg-slate-950 border border-amber-500/40">
            <div class="text-xs text-amber-300 font-bold">Break-Even Salary</div>
            <div id="r-breakeven" class="text-2xl sm:text-3xl font-black text-amber-400 mt-1">$43,200</div>
            <div id="r-breakeven-sub" class="text-[11px] text-slate-400 mt-1">Covers target rent + living costs; $0 net savings</div>
          </div>
          <div class="p-4 rounded-2xl bg-slate-950 border border-sky-500/40">
            <div class="text-xs text-sky-300 font-bold">If You Keep Same Salary Abroad</div>
            <div id="r-diff" class="text-2xl sm:text-3xl font-black text-sky-400 mt-1">+$59,400/yr</div>
            <div id="r-diff-sub" class="text-[11px] text-slate-400 mt-1">Annual net savings change</div>
          </div>
          <div class="p-4 rounded-2xl bg-slate-950 border border-slate-800">
            <div class="text-xs text-slate-400 font-bold">Effective Tax Comparison</div>
            <div id="r-tax" class="text-2xl sm:text-3xl font-black text-white mt-1">31% → 0%</div>
            <div id="r-rent" class="text-[11px] text-slate-400 mt-1">1BR Rent: $3,600 → $2,250/mo</div>
          </div>
        </div>

        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
          <table class="w-full text-xs sm:text-sm">
            <thead class="bg-slate-900 text-slate-300">
              <tr>
                <th class="p-3 text-left">Monthly Metric (USD)</th>
                <th id="th-from" class="p-3 text-left text-sky-300">New York</th>
                <th id="th-to" class="p-3 text-left text-emerald-400">Dubai</th>
              </tr>
            </thead>
            <tbody id="r-tbody" class="divide-y divide-slate-800"></tbody>
          </table>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div class="flex flex-wrap gap-2">
            <button id="btn-copy-link" type="button" class="px-4 py-2 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs">Copy Share Link</button>
            <button id="btn-copy-post" type="button" class="px-4 py-2 rounded-xl bg-slate-800 border border-slate-700 text-sky-300 font-bold text-xs">Copy Reddit / X Summary</button>
            <button id="btn-swap" type="button" class="px-3.5 py-2 rounded-xl bg-slate-800 border border-slate-700 text-slate-300 font-bold text-xs">Swap Cities</button>
          </div>
          <span id="c-toast" class="text-xs font-bold text-emerald-400 hidden">Copied!</span>
        </div>
      </div>
    </section>

    <section class="mb-10">
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <a href="/tools/relocation-budget.html" class="p-5 rounded-2xl bg-slate-900 border border-slate-800 hover:border-sky-400/60 transition-all">
          <div class="text-xs font-bold text-sky-400 mb-1">FREE TOOL</div>
          <div class="text-lg font-extrabold text-white mb-1">Relocation Move-In &amp; Payback Calculator</div>
          <div class="text-xs text-slate-400">Estimate visas, flights, deposits, and how many months it takes for lower taxes/rent to pay back your move.</div>
        </a>
        <a href="/tools/remote-savings.html" class="p-5 rounded-2xl bg-slate-900 border border-slate-800 hover:border-emerald-400/60 transition-all">
          <div class="text-xs font-bold text-emerald-400 mb-1">FREE TOOL</div>
          <div class="text-lg font-extrabold text-white mb-1">Geo-Arbitrage Early Retirement Simulator</div>
          <div class="text-xs text-slate-400">See how many years faster you hit Financial Independence by earning in USD/GBP while living abroad.</div>
        </a>
      </div>
    </section>

    <section class="mb-10">
      {gumroad_cta_html()}
      <h2 class="text-xl sm:text-2xl font-black text-white mb-4">Popular City-vs-City Salary Comparisons</h2>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">{pair_links}</div>
    </section>

    <section>
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl sm:text-2xl font-black text-white">Latest Expat &amp; Relocation Guides</h2>
        <a href="/guides.html" class="text-xs font-bold text-emerald-400 hover:underline">View All →</a>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">{art_cards if art_cards else '<p class="text-xs text-slate-400">Daily deep-dive city guides publish automatically every day.</p>'}</div>
    </section>

    <script>
      const CITIES = {cities_json};
      const CMAP = Object.fromEntries(CITIES.map(c => [c.slug, c]));
      const fEl = document.getElementById('c-from');
      const tEl = document.getElementById('c-to');
      const sEl = document.getElementById('c-sal');

      const params = new URLSearchParams(window.location.search);
      fEl.value = CMAP[params.get('from')] ? params.get('from') : 'new-york';
      tEl.value = CMAP[params.get('to')] ? params.get('to') : 'dubai';
      if (params.get('salary')) sEl.value = Number(params.get('salary')) || 120000;

      function fmt(n) {{ return (n < 0 ? '-$' : '$') + Math.abs(Math.round(n)).toLocaleString(); }}

      let lastSummary = '';
      function compute() {{
        const c1 = CMAP[fEl.value];
        const c2 = CMAP[tEl.value];
        const salRaw = Number(sEl.value);
        const sal = (sEl.value !== '' && Number.isFinite(salRaw)) ? Math.max(0, salRaw) : 100000;
        const net1 = (sal * (1 - c1.tax / 100)) / 12;
        const cost1 = c1.rent + c1.living;
        const sav1 = net1 - cost1;

        const net2Same = (sal * (1 - c2.tax / 100)) / 12;
        const cost2 = c2.rent + c2.living;
        const sav2Same = net2Same - cost2;

        // Same net savings, even when sav1 is negative: never floor it at zero.
        // Back-solve gross through the target city's tax rate. Break-even
        // (target costs covered, $0 savings) is shown separately.
        const equivGross2 = ((cost2 + sav1) * 12) / (1 - c2.tax / 100);
        const breakEvenGross2 = (cost2 * 12) / (1 - c2.tax / 100);
        const diffYr = (sav2Same - sav1) * 12;

        const equivRounded = Math.round(equivGross2 / 100) * 100;
        if (equivGross2 < 0) {{
          // A negative mathematical equivalent is not a salary: never headline it as one.
          document.getElementById('r-equiv').textContent = '$0 or below';
          document.getElementById('r-equiv-local').textContent =
            `No positive salary needed in ${{c2.name}} — even $0 gross there beats your current net savings ` +
            `(currently ${{fmt(sav1)}}/mo; mathematical equivalent ${{fmt(equivRounded)}}/yr, not an actual salary)`;
        }} else {{
          document.getElementById('r-equiv').textContent = fmt(equivRounded);
          document.getElementById('r-equiv-local').textContent =
            `≈ ${{Math.round(equivGross2 * c2.fx).toLocaleString()}} ${{c2.cur}}/yr in ${{c2.name}} · same net savings as now` +
            (sav1 < 0 ? ` (currently ${{fmt(sav1)}}/mo, so this sits below break-even)` : '');
        }}
        document.getElementById('r-breakeven').textContent = fmt(Math.round(breakEvenGross2 / 100) * 100);
        document.getElementById('r-breakeven-sub').textContent = `Covers ${{c2.name}} rent + living costs; $0 net savings`;
        document.getElementById('r-diff').textContent = (diffYr >= 0 ? '+' : '') + fmt(diffYr) + '/yr';
        document.getElementById('r-tax').textContent = `${{c1.tax}}% → ${{c2.tax}}%`;
        document.getElementById('r-rent').textContent = `1BR Rent: ${{fmt(c1.rent)}} → ${{fmt(c2.rent)}}/mo`;
        document.getElementById('th-from').textContent = c1.name;
        document.getElementById('th-to').textContent = c2.name;

        document.getElementById('r-tbody').innerHTML = [
          ['After-Tax Take-Home (at ' + fmt(sal) + ')', fmt(net1), fmt(net2Same)],
          ['1-Bedroom City Rent', fmt(c1.rent), fmt(c2.rent)],
          ['Other Living Costs (Food/Transit)', fmt(c1.living), fmt(c2.living)],
          ['Est. Monthly Net Savings', fmt(sav1), fmt(sav2Same)]
        ].map(([m, v1, v2], i) => `<tr class="${{i===3?'bg-slate-900/70 font-extrabold':''}}"><td class="p-3 text-slate-300">${{m}}</td><td class="p-3 text-white">${{v1}}</td><td class="p-3 text-emerald-400">${{v2}}</td></tr>`).join('');

        const equivText = equivGross2 < 0
          ? `no positive salary needed in ${{c2.name}} (even $0 gross beats current net savings; mathematical equivalent ~${{fmt(equivRounded)}}, not an actual salary)`
          : `~${{fmt(equivRounded)}} in ${{c2.name}}`;
        lastSummary = `${{fmt(sal)}} in ${{c1.name}} (Est. tax ${{c1.tax}}%) equals ${{equivText}} (Est. tax ${{c2.tax}}%) for the same net savings; break-even in ${{c2.name}} is ~${{fmt(Math.round(breakEvenGross2/100)*100)}}. Keeping the same salary changes net savings by ${{diffYr>=0?'+':''}}${{fmt(diffYr)}}/yr. Full breakdown: {SITE_URL}/?from=${{c1.slug}}&to=${{c2.slug}}&salary=${{sal}}`;
      }}

      function flashToast(msg) {{
        const t = document.getElementById('c-toast');
        t.textContent = msg;
        t.classList.remove('hidden');
        setTimeout(() => t.classList.add('hidden'), 2000);
      }}

      [fEl, tEl, sEl].forEach(el => el.addEventListener('input', compute));
      document.getElementById('btn-swap').addEventListener('click', () => {{
        const tmp = fEl.value; fEl.value = tEl.value; tEl.value = tmp; compute();
      }});
      document.getElementById('btn-copy-link').addEventListener('click', () => {{
        const url = `{SITE_URL}/?from=${{fEl.value}}&to=${{tEl.value}}&salary=${{sEl.value}}`;
        if (navigator.clipboard) navigator.clipboard.writeText(url);
        flashToast('Share link copied!');
      }});
      document.getElementById('btn-copy-post').addEventListener('click', () => {{
        if (navigator.clipboard) navigator.clipboard.writeText(lastSummary);
        flashToast('Reddit/X summary copied!');
      }});
      compute();
    </script>"""


def pair_page_html(c1, c2, pin_rel_url):
    rows = []
    neg_notes = []
    for sal in (60000, 100000, 150000, 200000):
        res = calc_equivalent(c1, c2, sal)
        diff_sign = "+" if res["sav_diff_yr"] >= 0 else "-"
        if res["equiv_gross2"] < 0:
            # Never present a negative mathematical equivalent as a salary.
            equiv_cell = "$0 or below*"
            neg_notes.append(
                f"At ${sal:,} in {c1['name']}, even $0 gross in {c2['name']} beats current net savings "
                f"(mathematical equivalent -${abs(res['equiv_gross2']):,}, not an actual salary)."
            )
        else:
            equiv_cell = f"${res['equiv_gross2']:,}"
        rows.append(
            f'<tr class="border-t border-slate-800">'
            f'<td class="p-3 font-bold text-white">${sal:,}</td>'
            f'<td class="p-3 text-emerald-400 font-bold">{equiv_cell}</td>'
            f'<td class="p-3 text-slate-300">${res["sav1_mo"]:,}/mo</td>'
            f'<td class="p-3 text-sky-300 font-bold">{diff_sign}${abs(res["sav_diff_yr"]):,}/yr</td></tr>'
        )
    sample = calc_equivalent(c1, c2, 100000)
    neg_note_html = (
        '<p class="text-xs text-slate-400 mt-2">* ' + " ".join(neg_notes) + "</p>" if neg_notes else ""
    )
    return f"""
    <article class="max-w-3xl mx-auto">
      <div class="text-xs font-bold text-emerald-400 mb-2">2026 CITY SALARY COMPARISON</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-3">{c1['name']} vs {c2['name']}: Salary Equivalent &amp; Cost of Living (2026)</h1>
      <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-6">
        If you earn <strong>$100,000</strong> in {c1['name']} (est. effective tax {c1['tax']}%), you need roughly <strong>${sample['equiv_gross2']:,}</strong> gross in {c2['name']} (est. effective tax {c2['tax']}%) to maintain the same monthly net savings after 1-bedroom rent and core living expenses. That equivalent-salary figure keeps net savings unchanged even when they are negative; separately, the break-even salary in {c2['name']} — covering benchmark rent and living costs with $0 net savings — is roughly <strong>${sample['break_even_gross2']:,}</strong> gross.
      </p>
      <p class="text-xs sm:text-sm text-slate-400 mb-6">Prepared by the {EDITORIAL_TEAM} · Page updated {CALCULATOR_UPDATED} · Modelled estimates — see <a href="/methodology.html" class="text-sky-400 hover:underline">methodology &amp; data sources</a> for assumptions and limits.</p>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
        <div class="p-4 rounded-2xl bg-slate-900 border border-slate-800">
          <div class="font-extrabold text-sky-300 text-base mb-1">{c1['name']}, {c1['country']}</div>
          <div class="text-xs text-slate-400 mb-2">{c1['note']}</div>
          <div class="text-xs text-slate-300">Est. 1BR Rent: <strong>${c1['rent']:,}/mo</strong> · Living: <strong>${c1['living']:,}/mo</strong> · Tax: <strong>{c1['tax']}%</strong></div>
        </div>
        <div class="p-4 rounded-2xl bg-slate-900 border border-slate-800">
          <div class="font-extrabold text-emerald-400 text-base mb-1">{c2['name']}, {c2['country']}</div>
          <div class="text-xs text-slate-400 mb-2">{c2['note']}</div>
          <div class="text-xs text-slate-300">Est. 1BR Rent: <strong>${c2['rent']:,}/mo</strong> · Living: <strong>${c2['living']:,}/mo</strong> · Tax: <strong>{c2['tax']}%</strong></div>
        </div>
      </div>

      <h2 class="text-lg sm:text-xl font-extrabold text-white mb-3">Salary Equivalent Lookup Table ({c1['name']} → {c2['name']})</h2>
      <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950 mb-6">
        <table class="w-full text-xs sm:text-sm">
          <thead class="bg-slate-900 text-emerald-400">
            <tr>
              <th class="p-3 text-left">{c1['name']} Gross</th>
              <th class="p-3 text-left">{c2['name']} Equivalent</th>
              <th class="p-3 text-left">{c1['name']} Est. Savings</th>
              <th class="p-3 text-left">Same-Salary Savings Impact</th>
            </tr>
          </thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
        {neg_note_html}
      </div>

      <div class="p-5 rounded-2xl bg-slate-900 border border-emerald-500/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div>
          <div class="text-sm font-extrabold text-white">Test Your Exact Offer Amount</div>
          <div class="text-xs text-slate-400 mt-1">Open the interactive calculator pre-loaded with {c1['name']} and {c2['name']}.</div>
        </div>
        <a href="/?from={c1['slug']}&to={c2['slug']}&salary=120000" class="px-4 py-2.5 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs shrink-0">Customize Numbers →</a>
      </div>
      {gumroad_cta_html()}
      <img src="{pin_rel_url}" alt="{c1['name']} vs {c2['name']} Salary Infographic" class="hidden" loading="lazy" />
    </article>"""


def relocation_budget_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold mb-3">MOVE-IN COST PLANNER</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">International Relocation Budget &amp; Payback Calculator</h1>
      <p class="text-sm text-slate-400 mb-6">Calculate your upfront move-in cash requirement and how many months it takes for lower taxes or rent abroad to pay back your move.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Flights &amp; Shipping ($)</label><input id="m-flt" type="number" value="2200" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Visa &amp; Legal Fees ($)</label><input id="m-vis" type="number" value="1500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Rent Deposit + 1st Mo ($)</label><input id="m-dep" type="number" value="4500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Setup &amp; Buffer ($)</label><input id="m-buf" type="number" value="3000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Monthly Net Gain ($/mo)</label><input id="m-gain" type="number" value="1800" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
        </div>
        <div class="grid grid-cols-2 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">Total Cash Needed</div><div id="m-tot" class="text-2xl font-black text-sky-400 mt-1">$11,200</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Break-Even Time</div><div id="m-pay" class="text-2xl font-black text-emerald-400 mt-1">6.2 months</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcM() {
        const tot = ['m-flt','m-vis','m-dep','m-buf'].reduce((s,id) => s + Math.max(0, Number(document.getElementById(id).value)||0), 0);
        const gain = Number(document.getElementById('m-gain').value) || 0;
        document.getElementById('m-tot').textContent = '$' + tot.toLocaleString();
        document.getElementById('m-pay').textContent = gain > 0 ? (tot / gain).toFixed(1) + ' months' : 'N/A';
      }
      ['m-flt','m-vis','m-dep','m-buf','m-gain'].forEach(id => document.getElementById(id).addEventListener('input', calcM));
      calcM();
    </script>"""


def remote_savings_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">GEO-ARBITRAGE SIMULATOR</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">Remote Work Geo-Arbitrage Wealth Calculator</h1>
      <p class="text-sm text-slate-400 mb-6">See how much extra wealth you build over 5 or 10 years by earning a Tier-1 remote salary while living in a lower-cost or lower-tax hub.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Extra Monthly Savings ($)</label><input id="g-sav" type="number" value="2500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Annual Return (%)</label><input id="g-ret" type="number" step="0.5" value="8" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Years Abroad</label><input id="g-yrs" type="number" value="5" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
        </div>
        <div class="grid grid-cols-2 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Extra Wealth Built</div><div id="g-tot" class="text-2xl font-black text-emerald-400 mt-1">$183,692</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">Extra Passive Income (4%)</div><div id="g-pass" class="text-2xl font-black text-sky-400 mt-1">$612/mo</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcG() {
        const m = Math.max(0, Number(document.getElementById('g-sav').value) || 0);
        const r = Math.max(0, Number(document.getElementById('g-ret').value) || 0) / 100 / 12;
        const n = Math.max(1, Number(document.getElementById('g-yrs').value) || 1) * 12;
        const tot = r > 0 ? m * ((Math.pow(1 + r, n) - 1) / r) : m * n;
        document.getElementById('g-tot').textContent = '$' + Math.round(tot).toLocaleString();
        document.getElementById('g-pass').textContent = '$' + Math.round((tot * 0.04) / 12).toLocaleString() + '/mo';
      }
      ['g-sav','g-ret','g-yrs'].forEach(id => document.getElementById(id).addEventListener('input', calcG));
      calcG();
    </script>"""


def build_rss(items):
    items = [{**it, "link": normalize_url(it["link"])} for it in items]
    now_rfc = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    item_xml = []
    for it in items:
        item_xml.append(
            f"    <item>\n"
            f"      <title>{html.escape(it['title'])}</title>\n"
            f"      <link>{it['link']}</link>\n"
            f"      <guid isPermaLink=\"true\">{it['link']}</guid>\n"
            f"      <pubDate>{it['pubDate']}</pubDate>\n"
            f"      <description>{html.escape(it['desc'])}</description>\n"
            f"      <enclosure url=\"{it['img_url']}\" length=\"{it['img_len']}\" type=\"image/png\" />\n"
            f"      <media:content url=\"{it['img_url']}\" medium=\"image\" type=\"image/png\" width=\"1000\" height=\"1500\" />\n"
            f"    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "  <channel>\n"
        "    <title>CityPayCompare — Global Salary &amp; Cost of Living Guides</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        "    <description>Compare real after-tax salaries, rent, and net savings across 20 global expat and remote-work hubs.</description>\n"
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(item_xml)
        + "\n  </channel>\n</rss>\n"
    )


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    for d in [DIST, DIST / "compare", DIST / "tools", DIST / "articles", DIST / "pins"]:
        d.mkdir(parents=True, exist_ok=True)

    urls = [
        f"{SITE_URL}/",
        f"{SITE_URL}/tools/relocation-budget.html",
        f"{SITE_URL}/tools/remote-savings.html",
        f"{SITE_URL}/guides.html",
        f"{SITE_URL}/methodology.html",
        f"{SITE_URL}/about.html",
        f"{SITE_URL}/privacy.html",
        f"{SITE_URL}/terms.html",
        f"{SITE_URL}/disclaimer.html",
        f"{SITE_URL}/contact.html",
    ]

    rss_items = []
    now_dt = datetime.datetime.now(datetime.timezone.utc)

    # Homepage + 2 companion tools
    (DIST / "index.html").write_text(
        render_page("Global Salary Equivalent & Cost of Living Calculator (2026)", "Compare after-tax salary, rent, and real net savings across 20 global cities.", home_calculator_html(articles), "/"),
        encoding="utf-8",
    )
    (DIST / "tools/relocation-budget.html").write_text(
        render_page("Relocation Budget & Payback Calculator", "Estimate international move-in costs and break-even time.", relocation_budget_html(), "/tools/relocation-budget.html"),
        encoding="utf-8",
    )
    (DIST / "tools/remote-savings.html").write_text(
        render_page("Geo-Arbitrage Remote Savings Calculator", "Project extra wealth from earning a Tier-1 remote salary abroad.", remote_savings_html(), "/tools/remote-savings.html"),
        encoding="utf-8",
    )

    # 20 Programmatic SEO City-vs-City pages + Auto-Generated 1000x1500 Pinterest Pin PNGs
    for idx, (a, b) in enumerate(TOP_PAIRS):
        c1, c2 = CITY_MAP[a], CITY_MAP[b]
        slug = f"{a}-vs-{b}"
        path = f"/compare/{slug}.html"
        pin_rel = f"/pins/{slug}.png"
        pin_url = f"{SITE_URL}{pin_rel}"
        sample = calc_equivalent(c1, c2, 100000)
        diff_sign = "+" if sample["sav_diff_yr"] >= 0 else "-"

        img_len = generate_pin_image(
            DIST / "pins" / f"{slug}.png",
            badge="CityPayCompare · 2026 Data",
            headline=f"{c1['name']} vs {c2['name']}",
            subline="Real After-Tax Salary & Monthly Net Savings Breakdown",
            cards=[
                (f"$100,000 in {c1['name']} Equals", f"${sample['equiv_gross2']:,} / yr", f"Needed in {c2['name']} to match savings"),
                ("Effective Tax Rate", f"{c1['tax']}%  ->  {c2['tax']}%", f"1BR Rent: ${c1['rent']:,} -> ${c2['rent']:,}/mo"),
                ("Keep Same $100K Abroad", f"{diff_sign}${abs(sample['sav_diff_yr']):,} / yr", "Estimated annual net savings impact"),
            ],
        )

        urls.append(f"{SITE_URL}{path}")
        page_title = f"{c1['name']} vs {c2['name']} Salary & Cost of Living (2026)"
        page_desc = f"$100,000 in {c1['name']} equals ~${sample['equiv_gross2']:,} in {c2['name']}. Compare effective tax ({c1['tax']}% vs {c2['tax']}%), 1BR rent, and monthly net savings."
        (DIST / f"compare/{slug}.html").write_text(
            render_page(page_title, page_desc, pair_page_html(c1, c2, pin_rel), path, og_image=pin_url),
            encoding="utf-8",
        )
        rss_items.append(
            {
                "title": page_title,
                "link": f"{SITE_URL}{path}",
                "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx)),
                "desc": page_desc,
                "img_url": pin_url,
                "img_len": img_len,
            }
        )

    # Automated Deep Guides + Auto-Generated Pin PNGs
    cards = []
    for a in articles:
        slug = a["id"]
        path = f"/articles/{slug}.html"
        pin_rel = f"/pins/{slug}.png"
        pin_url = f"{SITE_URL}{pin_rel}"
        img_len = generate_pin_image(
            DIST / "pins" / f"{slug}.png",
            badge=f"CityPayCompare · {a.get('category', 'Relocation')}",
            headline=a["title"],
            subline=a["excerpt"],
            cards=[
                ("2026 Expat Benchmark", a.get("category", "Global Salary"), f"Published {a['date']}"),
                ("Interactive Tool Included", "20 Global Cities", "Compare after-tax take-home & rent"),
                ("Free Net Savings Check", "Zero Login Needed", "Full breakdown at CityPayCompare.com"),
            ],
        )
        urls.append(f"{SITE_URL}{path}")
        rss_items.insert(
            0,
            {
                "title": a["title"],
                "link": f"{SITE_URL}{path}",
                "pubDate": email.utils.format_datetime(now_dt),
                "desc": a["excerpt"],
                "img_url": pin_url,
                "img_len": img_len,
            },
        )

        cards.append(
            f'<article class="rounded-2xl bg-slate-900 border border-slate-800 p-5 flex flex-col justify-between">'
            f'<div><div class="text-xs font-bold text-sky-400 mb-1">{html.escape(a.get("category","Relocation"))} · {html.escape(a["date"])}</div>'
            f'<h2 class="text-lg font-extrabold text-white mb-2"><a href="{path}" class="hover:text-emerald-400">{html.escape(a["title"])}</a></h2>'
            f'<p class="text-sm text-slate-400">{html.escape(a["excerpt"])}</p></div>'
            f'<a href="{path}" class="mt-4 text-xs font-extrabold text-emerald-400">Read Full Guide →</a></article>'
        )
        sec_parts = []
        for s in a.get("sections", []):
            if isinstance(s, dict):
                h = str(s.get("heading") or s.get("title") or "")
                b = str(s.get("body") or s.get("content") or "")
            elif isinstance(s, (list, tuple)) and len(s) >= 2:
                h, b = str(s[0]), str(s[1])
            else:
                h, b = "", str(s)
            if h:
                sec_parts.append(f'<h2 class="text-lg sm:text-xl font-extrabold text-emerald-400 mt-6 mb-2">{html.escape(h)}</h2>')
            if b:
                sec_parts.append(f'<p class="text-sm sm:text-base text-slate-300 leading-relaxed">{html.escape(b)}</p>')
        sections_html = "".join(sec_parts)

        faq_parts = []
        for f in a.get("faqs", []):
            if isinstance(f, dict):
                q = str(f.get("q") or f.get("question") or "")
                ans = str(f.get("a") or f.get("answer") or "")
            elif isinstance(f, (list, tuple)) and len(f) >= 2:
                q, ans = str(f[0]), str(f[1])
            else:
                continue
            if q and ans:
                faq_parts.append(f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800"><div class="font-bold text-white text-sm mb-1">{html.escape(q)}</div><div class="text-xs sm:text-sm text-slate-300">{html.escape(ans)}</div></div>')
        faqs_html = "".join(faq_parts)
        schema = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "datePublished": a["date"], "dateModified": article_updated_date(a), "author": {"@type": "Organization", "name": EDITORIAL_TEAM}, "publisher": {"@type": "Organization", "name": "CityPayCompare"}}
        art_body = f"""
        <article class="max-w-3xl mx-auto">
          <div class="text-xs text-sky-400 font-bold mb-2">{html.escape(a.get('category','Relocation'))} · {html.escape(a['date'])}</div>
          <h1 class="text-2xl sm:text-4xl font-black text-white mb-4">{html.escape(a['title'])}</h1>
          {byline_html(a['date'], article_updated_date(a))}
          <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(a['intro'])}</p>
          {sections_html}
          {gumroad_cta_html()}
          <h3 class="text-lg font-extrabold text-white mt-8 mb-3">Frequently Asked Questions</h3>
          <div class="space-y-3">{faqs_html}</div>
          {sources_html(SOURCE_LINKS.get(a.get('category',''), CITY_SOURCES))}
        </article>"""
        (DIST / f"articles/{slug}.html").write_text(
            render_page(a["title"], a["excerpt"], art_body, path, schema, og_image=pin_url),
            encoding="utf-8",
        )

    (DIST / "guides.html").write_text(
        render_page("Expat Salary & Relocation Guides", "In-depth guides on international salaries, expat taxes, and cost of living.", f'<h1 class="text-3xl font-black text-white mb-6">Relocation &amp; Expat Guides</h1><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(cards)}</div>', "/guides.html"),
        encoding="utf-8",
    )

    legal = {
        'methodology.html': ('Methodology & Data Sources', 'How CityPayCompare models salary, rent, living costs, tax, and relocation savings across global cities.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Methodology &amp; Assumptions</h1><p class='text-slate-300 leading-relaxed mb-4'>CityPayCompare is a planning model, not a payroll service. Its purpose is to compare the broad purchasing power of a salary across cities before a reader spends time on a detailed offer, visa, or tax calculation.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Benchmark household</h2><p class='text-slate-300 leading-relaxed mb-4'>The default comparison assumes one earner, a one-bedroom home in a central or inner-ring neighbourhood, and a core monthly basket covering groceries, local transport, utilities, communications, and a moderate amount of dining out. It does not assume school fees, a car, private health insurance, debt payments, or support for dependants. Those items can change the ranking materially and should be added to a personal budget separately.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Salary and tax treatment</h2><p class='text-slate-300 leading-relaxed mb-4'>City pages use an indicative effective income-tax rate for a benchmark earner rather than reproducing every allowance, social contribution, pension rule, and local surcharge. Actual take-home pay depends on residency, filing status, employer benefits, equity, deductions, and whether income is earned locally or remotely. The model therefore answers “which offer is broadly stronger?” rather than “what will my payslip say?”</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Rent and living-cost inputs</h2><p class='text-slate-300 leading-relaxed mb-4'>Rent and living-cost assumptions are compiled from publicly available city cost references, rental-market reporting, official statistics where available, and editorial checks for internal consistency. Figures are rounded to avoid false precision. Exchange-rate movement, neighbourhood choice, seasonality, and housing quality can all move a real budget away from the benchmark.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Relocation tools</h2><p class='text-slate-300 leading-relaxed mb-4'>The relocation-budget and geo-arbitrage tools use the figures entered by the reader. A payback period is only as reliable as the moving-cost, salary, rent, and savings assumptions supplied. Readers should obtain current quotes for flights, shipping, deposits, insurance, immigration fees, and temporary housing before committing to a move.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Updates and limitations</h2><p class='text-slate-300 leading-relaxed mb-4'>City inputs are reviewed periodically, but rents, tax rules, and exchange rates do not wait for an editorial schedule. If you spot a stale figure, send the city, the current source, and the date of that source through the contact page. CityPayCompare does not provide immigration, legal, financial, or tax advice.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>How a city-pair comparison is calculated</h2><p class='text-slate-300 leading-relaxed mb-4'>Each compare page holds monthly net savings constant. Net pay in the first city is gross salary reduced by that city’s indicative effective tax rate; subtracting twelve months of benchmark rent plus core living costs gives annual savings. The equivalent gross salary in the second city is the amount whose after-tax pay covers that city’s benchmark annual costs plus the same savings — including when those savings are negative, in which case the equivalent salary sits below the separate break-even salary (the gross amount that covers the second city’s benchmark costs with exactly $0 savings, back-solved through its tax rate). Results are rounded to the nearest hundred dollars to avoid false precision. The model deliberately excludes school fees, cars, private insurance, debt, equity, and employer benefits.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Reference sources</h2><p class='text-slate-300 leading-relaxed mb-4'>City inputs are editorial estimates compiled from publicly available cost references and checked for internal consistency; they are not a live feed and not a quote for any specific home or job. For the underlying official material readers can consult <a class='text-sky-400 hover:underline' href='https://www.worldbank.org/en/home' target='_blank' rel='noopener noreferrer'>World Bank country data</a>, <a class='text-sky-400 hover:underline' href='https://www.federalreserve.gov/releases/h10/' target='_blank' rel='noopener noreferrer'>Federal Reserve H.10 exchange rates</a>, <a class='text-sky-400 hover:underline' href='https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html' target='_blank' rel='noopener noreferrer'>ECB reference exchange rates</a>, and, for US expatriate tax topics, the <a class='text-sky-400 hover:underline' href='https://www.irs.gov/individuals/international-taxpayers' target='_blank' rel='noopener noreferrer'>IRS international taxpayers pages</a>. Tax, visa, and insurance rules must be confirmed with the responsible authority for your own situation.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Who prepares this, and dates</h2><p class='text-slate-300 leading-relaxed mb-4'>Guides and comparisons are prepared by the CityPayCompare Editorial Team; we use an editorial-team byline rather than inventing individual author credentials. Each guide shows its original publication date from our editorial records and a page-updated date that is never earlier than publication: the date of its latest correction or material revision, or its publication date if it has not been revised since (the sourcing and byline information was added across older guides on 2026-12-20, and the equivalent-salary calculation was clarified on 2026-12-30). Corrections are welcome through the <a class='text-sky-400 hover:underline' href='/contact.html'>contact page</a> — please include the city, the current source, and that source’s date.</p>"),
        'about.html': ('About CityPayCompare', 'Who operates CityPayCompare and how its salary, rent, and relocation comparisons should be used.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>About CityPayCompare</h1><p class='text-slate-300 leading-relaxed mb-4'>CityPayCompare is an independent, editor-operated site for remote workers, expatriates, and job seekers comparing offers across borders. A higher headline salary can leave less money at the end of the month once rent, tax, and everyday costs are counted; the site exists to make that trade-off visible before a move is made.</p><p class='text-slate-300 leading-relaxed mb-4'>Its main tools compare after-tax salary and monthly savings across global cities, estimate relocation payback, and model the effect of keeping a higher-cost-city income while living somewhere cheaper. City-versus-city pages and relocation guides explain the same model in a form that can be shared with a partner, employer, or family member.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Sources and editorial approach</h2><p class='text-slate-300 leading-relaxed mb-4'>The model uses a consistent one-earner benchmark so that cities are compared on the same basis: one-bedroom rent, core living costs, and an indicative effective tax rate. Inputs are drawn from public cost-of-living references, rental reporting, official statistics where available, and editorial consistency checks. The methodology page describes the assumptions and their limits in more detail.</p><p class='text-slate-300 leading-relaxed mb-4'>We round figures deliberately. A city comparison that claims precision to the last dollar would be less honest, not more useful, because neighbourhood, lifestyle, residency, and family circumstances dominate many real budgets.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Independence</h2><p class='text-slate-300 leading-relaxed mb-4'>CityPayCompare is not a recruitment agency, immigration adviser, bank, insurer, or tax firm. Some outbound links may be affiliate links to relocation-related services; those relationships do not change a city’s rent, tax, or savings inputs.</p><p class='text-slate-300 leading-relaxed mb-4'>Corrections with a current source are welcome through the contact page, especially for rent and tax changes.</p>"),
        'privacy.html': ('Privacy Policy', 'How CityPayCompare handles salary inputs, hosting logs, cookies, affiliate links, and possible future advertising.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Privacy Policy</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 30 December 2026.</strong> This policy describes the information CityPayCompare processes when you read a guide or use a salary and relocation calculator.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Salary and relocation inputs</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>The calculators run in your browser. Salary, city, rent, moving-cost, and savings figures entered into a tool are used locally to display the result and are not submitted to a CityPayCompare account or database. If you copy or share a result link containing parameters, anyone with that link may be able to see the values encoded in it, so share such links only with people you trust.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Technical information</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Our hosting and content-delivery providers may process IP address, browser and device information, requested pages, referring pages, and request times to deliver the site, prevent abuse, diagnose faults, and understand aggregate traffic. We do not sell personal information and we do not require an account for the free calculators.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Cookies and possible advertising</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>CityPayCompare may apply to display advertising, including Google AdSense, to support its free tools. If advertising is approved and enabled, third-party vendors, including Google, may use cookies or similar technologies to serve and measure advertisements, including personalised ads based on visits to this and other websites. In that case Google may collect data such as IP address, cookie or device identifiers, browser and device information, pages visited, and ad interactions. This policy does not claim that such advertising is already active.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>Visitors will be able to opt out of personalised advertising and manage Google ad personalisation at <a class="text-emerald-400 hover:underline" href="https://adssettings.google.com/" rel="noopener noreferrer">Google Ad Settings</a>. Google explains its use of information from partner sites at <a class="text-emerald-400 hover:underline" href="https://policies.google.com/technologies/partner-sites" rel="noopener noreferrer">policies.google.com/technologies/partner-sites</a>. Browser settings can block or delete cookies.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Affiliate and external links</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Links to insurance, money-transfer, eSIM, housing, or other relocation services may be affiliate links. The destination provider receives the information needed to attribute a referral and applies its own privacy policy to any quote, account, or purchase. CityPayCompare does not receive your payment-card details from those providers.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Contact and rights</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>If you email us, we use your message to reply and to record data corrections. Do not email passport copies, bank details, tax returns, or employment contracts. Where applicable law gives you rights of access, correction, or deletion, contact <a class="text-emerald-400 hover:underline" href="mailto:contact@citypaycompare.com">contact@citypaycompare.com</a>. We may revise this policy as tools, advertising, or legal duties change and will update the date above.</p>'),
        'terms.html': ('Terms of Service', 'Terms for using CityPayCompare salary comparisons, relocation tools, and guides.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Terms of Service</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 20 December 2026.</strong> By using CityPayCompare, you accept these terms.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Planning estimates only</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Salary equivalents, rent and living-cost figures, tax estimates, relocation payback periods, and geo-arbitrage projections are illustrative planning estimates. They are not financial, tax, legal, immigration, employment, or investment advice. Tax residency, work authorisation, social contributions, benefits, family size, and housing choice can produce a materially different result. Obtain advice from qualified professionals and official sources before accepting a job or moving country.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Use of the site</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>You may use the tools for personal relocation planning and internal discussion of a job offer. You must not interfere with the site’s operation, attempt unauthorised access, overload it with automated requests, or republish its city dataset as your own. Short quotations with attribution and a link are permitted.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>External services</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>CityPayCompare links to third-party relocation, insurance, finance, communications, and housing services. We do not control their eligibility rules, prices, availability, or content. An affiliate link does not guarantee that a product is suitable for your nationality, residency, health, or employment circumstances.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Accuracy and liability</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>We work to keep assumptions coherent and current, but city costs and rules change. The site is provided “as is” without a warranty that every figure is complete or current. To the extent permitted by law, we are not liable for decisions made solely from a benchmark estimate or for losses caused by third-party services.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Changes and contact</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>We may update cities, assumptions, tools, and these terms. Questions about the terms can be sent to <a class="text-emerald-400 hover:underline" href="mailto:contact@citypaycompare.com">contact@citypaycompare.com</a>.</p>'),
        'disclaimer.html': ('Affiliate Disclosure', 'How affiliate links to relocation and expatriate services work on CityPayCompare.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Affiliate Disclosure</h1><p class='text-slate-300 leading-relaxed mb-4'>Some links on CityPayCompare may be affiliate links to international insurance, money-transfer, eSIM, housing, or relocation services. If you buy or sign up through one of those links, we may receive a commission at no extra cost to you.</p><p class='text-slate-300 leading-relaxed mb-4'>A commission does not alter the rent, tax, salary, or living-cost assumptions used in a comparison. Eligibility, exclusions, exchange rates, and prices are set by the provider and should be checked before purchase, particularly for insurance and financial products.</p>"),
        'contact.html': ('Contact Us', 'Contact CityPayCompare about city data corrections, methodology, and new city requests.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Contact Us</h1><p class=\'text-slate-300 leading-relaxed mb-4\'>For a rent, tax, or living-cost correction, a methodology question, or a request for another city, email <a class="text-emerald-400 hover:underline" href="mailto:contact@citypaycompare.com"><strong>contact@citypaycompare.com</strong></a>.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>A useful correction includes the city page, the figure in question, the replacement figure, and a dated source. Screenshots without a source are difficult to verify because rents vary sharply by neighbourhood and property type.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>We cannot assess an individual visa, tax-residency, or employment case by email. Please do not send passports, contracts, bank statements, or other sensitive documents.</p>'),
    }
    for fname, (lt, ld, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, ld, f"<div class='max-w-3xl mx-auto'>{lb}</div>", f"/{fname}"), encoding="utf-8")

    write_site_infrastructure()
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")

    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted({normalize_url(u) for u in urls}))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built {len(TOP_PAIRS)} city pairs + {len(articles)} guides + {len(rss_items)} vertical Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()