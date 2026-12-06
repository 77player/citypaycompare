import datetime
import html
import json
from pathlib import Path

DATA_FILE = Path("data/articles.json")
DIST = Path("dist")
SITE_URL = "https://citypaycompare.com"
ADSENSE_CLIENT = ""  # Fill ca-pub-XXXXXXXXXXXXXXXX after AdSense approval

# 20 global relocation & remote-work hubs (benchmark monthly costs in USD, illustrative 2026 baseline)
# Fields: slug, name, country, region, rent_1br (USD/mo), living_excl_rent (USD/mo), eff_tax_100k (%), currency, fx_per_usd, note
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

# 20 high-search programmatic SEO city pairs built on Day 1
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


def calc_equivalent(c1, c2, gross_usd):
    net1 = gross_usd * (1 - c1["tax"] / 100.0)
    cost1 = (c1["rent"] + c1["living"]) * 12
    sav1 = net1 - cost1
    cost2 = (c2["rent"] + c2["living"]) * 12
    # Equivalent gross in c2 to keep the exact same annual net savings + lifestyle cost
    needed_net2 = cost2 + max(0, sav1)
    equiv_gross2 = needed_net2 / (1 - c2["tax"] / 100.0)
    # Also what happens if you keep the SAME gross_usd in c2
    same_gross_net2 = gross_usd * (1 - c2["tax"] / 100.0)
    same_gross_sav2 = same_gross_net2 - cost2
    return {
        "net1_mo": round(net1 / 12),
        "cost1_mo": c1["rent"] + c1["living"],
        "sav1_mo": round(sav1 / 12),
        "cost2_mo": c2["rent"] + c2["living"],
        "equiv_gross2": round(equiv_gross2 / 100) * 100,
        "same_gross_sav2_mo": round(same_gross_sav2 / 12),
        "sav_diff_yr": round(same_gross_sav2 - sav1),
    }


def render_page(title, desc, body_html, canonical_path="/", schema_json=None):
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense script activates once ADSENSE_CLIENT is set -->"
    )
    schema_tag = (
        f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>'
        if schema_json
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)} | CityPayCompare</title>
  <meta name="description" content="{html.escape(desc)}" />
  <meta property="og:title" content="{html.escape(title)} | CityPayCompare" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:type" content="website" />
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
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
        <a href="/tools/relocation-budget.html" class="hover:text-sky-400">Move Budget</a>
        <a href="/tools/remote-savings.html" class="hover:text-emerald-400">Geo-Arbitrage</a>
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
            <input id="c-sal" type="number" min="10000" step="5000" value="120000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white font-bold" />
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="p-4 rounded-2xl bg-slate-950 border border-emerald-500/40">
            <div class="text-xs text-emerald-300 font-bold">Equivalent Salary Needed</div>
            <div id="r-equiv" class="text-2xl sm:text-3xl font-black text-emerald-400 mt-1">$82,400</div>
            <div id="r-equiv-local" class="text-[11px] text-slate-400 mt-1">To match your current net savings</div>
          </div>
          <div class="p-4 rounded-2xl bg-slate-950 border border-sky-500/40">
            <div class="text-xs text-sky-300 font-bold">If You Keep Same Salary Abroad</div>
            <div id="r-diff" class="text-2xl sm:text-3xl font-black text-sky-400 mt-1">+$58,800/yr</div>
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
        const sal = Math.max(10000, Number(sEl.value) || 100000);
        const net1 = (sal * (1 - c1.tax / 100)) / 12;
        const cost1 = c1.rent + c1.living;
        const sav1 = net1 - cost1;

        const net2Same = (sal * (1 - c2.tax / 100)) / 12;
        const cost2 = c2.rent + c2.living;
        const sav2Same = net2Same - cost2;

        const equivGross2 = ((cost2 + Math.max(0, sav1)) * 12) / (1 - c2.tax / 100);
        const diffYr = (sav2Same - sav1) * 12;

        document.getElementById('r-equiv').textContent = fmt(Math.round(equivGross2 / 100) * 100);
        document.getElementById('r-equiv-local').textContent = `≈ ${{Math.round(equivGross2 * c2.fx).toLocaleString()}} ${{c2.cur}}/yr in ${{c2.name}}`;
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

        lastSummary = `${{fmt(sal)}} in ${{c1.name}} (Est. tax ${{c1.tax}}%) equals ~${{fmt(Math.round(equivGross2/100)*100)}} in ${{c2.name}} (Est. tax ${{c2.tax}}%). Keeping the same salary changes net savings by ${{diffYr>=0?'+':''}}${{fmt(diffYr)}}/yr. Full breakdown: {SITE_URL}/?from=${{c1.slug}}&to=${{c2.slug}}&salary=${{sal}}`;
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


def pair_page_html(c1, c2):
    rows = []
    for sal in (60000, 100000, 150000, 200000):
        res = calc_equivalent(c1, c2, sal)
        diff_sign = "+" if res["sav_diff_yr"] >= 0 else "-"
        rows.append(
            f'<tr class="border-t border-slate-800">'
            f'<td class="p-3 font-bold text-white">${sal:,}</td>'
            f'<td class="p-3 text-emerald-400 font-bold">${res["equiv_gross2"]:,}</td>'
            f'<td class="p-3 text-slate-300">${res["sav1_mo"]:,}/mo</td>'
            f'<td class="p-3 text-sky-300 font-bold">{diff_sign}${abs(res["sav_diff_yr"]):,}/yr</td></tr>'
        )
    sample = calc_equivalent(c1, c2, 100000)
    return f"""
    <article class="max-w-3xl mx-auto">
      <div class="text-xs font-bold text-emerald-400 mb-2">2026 CITY SALARY COMPARISON</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-3">{c1['name']} vs {c2['name']}: Salary Equivalent &amp; Cost of Living (2026)</h1>
      <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-6">
        If you earn <strong>$100,000</strong> in {c1['name']} (est. effective tax {c1['tax']}%), you need roughly <strong>${sample['equiv_gross2']:,}</strong> gross in {c2['name']} (est. effective tax {c2['tax']}%) to maintain the same monthly net savings after 1-bedroom rent and core living expenses.
      </p>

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
      </div>

      <div class="p-5 rounded-2xl bg-slate-900 border border-emerald-500/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
        <div>
          <div class="text-sm font-extrabold text-white">Test Your Exact Offer Amount</div>
          <div class="text-xs text-slate-400 mt-1">Open the interactive calculator pre-loaded with {c1['name']} and {c2['name']}.</div>
        </div>
        <a href="/?from={c1['slug']}&to={c2['slug']}&salary=120000" class="px-4 py-2.5 rounded-xl bg-emerald-400 text-slate-950 font-extrabold text-xs shrink-0">Customize Numbers →</a>
      </div>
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


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    for d in [DIST, DIST / "compare", DIST / "tools", DIST / "articles"]:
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

    # 20 Programmatic SEO City-vs-City pages
    for a, b in TOP_PAIRS:
        c1, c2 = CITY_MAP[a], CITY_MAP[b]
        path = f"/compare/{a}-vs-{b}.html"
        urls.append(f"{SITE_URL}{path}")
        (DIST / f"compare/{a}-vs-{b}.html").write_text(
            render_page(f"{c1['name']} vs {c2['name']} Salary & Cost of Living (2026)", f"Compare after-tax salary, rent, and monthly net savings between {c1['name']} and {c2['name']}.", pair_page_html(c1, c2), path),
            encoding="utf-8",
        )

    # Automated Deep Guides
    cards = []
    for a in articles:
        slug = a["id"]
        path = f"/articles/{slug}.html"
        urls.append(f"{SITE_URL}{path}")
        cards.append(
            f'<article class="rounded-2xl bg-slate-900 border border-slate-800 p-5 flex flex-col justify-between">'
            f'<div><div class="text-xs font-bold text-sky-400 mb-1">{html.escape(a.get("category","Relocation"))} · {html.escape(a["date"])}</div>'
            f'<h2 class="text-lg font-extrabold text-white mb-2"><a href="{path}" class="hover:text-emerald-400">{html.escape(a["title"])}</a></h2>'
            f'<p class="text-sm text-slate-400">{html.escape(a["excerpt"])}</p></div>'
            f'<a href="{path}" class="mt-4 text-xs font-extrabold text-emerald-400">Read Full Guide →</a></article>'
        )
        sections_html = "".join(
            f'<h2 class="text-lg sm:text-xl font-extrabold text-emerald-400 mt-6 mb-2">{html.escape(s["heading"])}</h2>'
            f'<p class="text-sm sm:text-base text-slate-300 leading-relaxed">{html.escape(s["body"])}</p>'
            for s in a.get("sections", [])
        )
        faqs_html = "".join(
            f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800"><div class="font-bold text-white text-sm mb-1">{html.escape(f["q"])}</div><div class="text-xs sm:text-sm text-slate-300">{html.escape(f["a"])}</div></div>'
            for f in a.get("faqs", [])
        )
        schema = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "datePublished": a["date"], "author": {"@type": "Organization", "name": "CityPayCompare"}}
        art_body = f"""
        <article class="max-w-3xl mx-auto">
          <div class="text-xs text-sky-400 font-bold mb-2">{html.escape(a.get('category','Relocation'))} · {html.escape(a['date'])}</div>
          <h1 class="text-2xl sm:text-4xl font-black text-white mb-4">{html.escape(a['title'])}</h1>
          <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(a['intro'])}</p>
          {sections_html}
          <h3 class="text-lg font-extrabold text-white mt-8 mb-3">Frequently Asked Questions</h3>
          <div class="space-y-3">{faqs_html}</div>
        </article>"""
        (DIST / f"articles/{slug}.html").write_text(render_page(a["title"], a["excerpt"], art_body, path, schema), encoding="utf-8")

    (DIST / "guides.html").write_text(
        render_page("Expat Salary & Relocation Guides", "In-depth guides on international salaries, expat taxes, and cost of living.", f'<h1 class="text-3xl font-black text-white mb-6">Relocation &amp; Expat Guides</h1><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(cards)}</div>', "/guides.html"),
        encoding="utf-8",
    )

    legal = {
        "methodology.html": ("Methodology & Data Sources", "<h1 class='text-2xl font-black mb-4'>Methodology &amp; Assumptions</h1><p class='text-slate-300 leading-relaxed'>CityPayCompare models single-earner benchmark 1-bedroom central/inner-ring rents, core monthly living costs (groceries, transit, utilities, dining), and indicative effective income tax rates for a $100,000 USD benchmark earner. All figures are planning estimates and not formal tax advice.</p>"),
        "about.html": ("About CityPayCompare", "<h1 class='text-2xl font-black mb-4'>About CityPayCompare</h1><p class='text-slate-300 leading-relaxed'>CityPayCompare helps remote workers, expats, and global job seekers evaluate real after-tax purchasing power before accepting an international offer.</p>"),
        "privacy.html": ("Privacy Policy", "<h1 class='text-2xl font-black mb-4'>Privacy Policy</h1><p class='text-slate-300 leading-relaxed'>All salary calculations run locally in your browser. We use cookies and Google AdSense to keep our calculators free. You can opt out of personalized ads via Google Ad Settings.</p>"),
        "terms.html": ("Terms of Service", "<h1 class='text-2xl font-black mb-4'>Terms of Service</h1><p class='text-slate-300 leading-relaxed'>Outputs on CityPayCompare are illustrative estimates for educational planning and do not constitute financial, immigration, or tax advice.</p>"),
        "disclaimer.html": ("Affiliate Disclosure", "<h1 class='text-2xl font-black mb-4'>Affiliate Disclosure</h1><p class='text-slate-300 leading-relaxed'>Some links to international money transfer, insurance, or eSIM providers may be affiliate links that earn us a commission at no extra cost to you.</p>"),
        "contact.html": ("Contact Us", "<h1 class='text-2xl font-black mb-4'>Contact Us</h1><p class='text-slate-300 leading-relaxed'>Suggestions or city requests? Email <strong>contact@citypaycompare.com</strong>.</p>"),
    }
    for fname, (lt, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, lt, f"<div class='max-w-3xl mx-auto'>{lb}</div>", f"/{fname}"), encoding="utf-8")

    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted(set(urls)))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built 3 calculators + {len(TOP_PAIRS)} city-pair pages + {len(articles)} guides + 6 trust/legal pages into dist/")


if __name__ == "__main__":
    build()