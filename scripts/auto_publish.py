import datetime
import json
import os
import time
from pathlib import Path

from google import genai
from google.genai import types

DATA_FILE = Path("data/articles.json")
SUMMARY_FILE = Path("data/last_zh_summary.txt")

RELOCATION_TOPICS = [
    {"category": "City Comparison", "topic": "Is $120,000 in New York Better Than $90,000 Tax-Free in Dubai? Real 2026 Savings Breakdown"},
    {"category": "Expat Taxes", "topic": "London vs Singapore for Tech & Finance Workers: How Low Taxes Offset High Rent in 2026"},
    {"category": "Remote Work", "topic": "Living in Tokyo on a US Remote Salary: Real Monthly Budget, Visa Options & Yen Purchasing Power"},
    {"category": "Digital Nomad", "topic": "Lisbon vs Madrid for Remote Workers in 2026: Rent, Taxes, Digital Nomad Visas & Net Savings"},
    {"category": "Salary Negotiation", "topic": "How to Negotiate an International Relocation Package: Housing Stipend, Tax Equalization & Flights"},
    {"category": "City Comparison", "topic": "San Francisco vs Austin vs Dubai: Where Do Senior Software Engineers Save the Most Money?"},
    {"category": "Expat Finance", "topic": "Zurich vs Berlin vs Amsterdam: Comparing European Tech Salaries After Tax and Healthcare"},
    {"category": "Geo-Arbitrage", "topic": "Bangkok vs Bali for Remote Founders: Monthly Costs, Internet Reliability & 5-Year Wealth Impact"},
    {"category": "Middle East Expats", "topic": "Dubai vs Riyadh for Western Expats in 2026: Salaries, Rent, Lifestyle & Career Trajectory"},
    {"category": "Expat Banking", "topic": "Avoiding Hidden FX Fees When Paid in USD Abroad: Multi-Currency Accounts & Transfer Checklist"},
]


def load_articles():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Warning: Missing GEMINI_API_KEY; skipping new article generation.")
        return

    articles = load_articles()
    existing = {str(a.get("title", "")).lower() for a in articles if isinstance(a, dict)}
    chosen = None
    for item in RELOCATION_TOPICS:
        if not any(item["topic"].lower()[:25] in t for t in existing):
            chosen = item
            break

    today = datetime.date.today().isoformat()
    topic_hint = chosen["topic"] if chosen else f"2026 Global Expat Salary, Tax & Cost-of-Living Comparison Guide ({today})"
    category = chosen["category"] if chosen else "City Comparison"

    client = genai.Client(api_key=api_key)
    prompt = f"""
You are the Senior Economics & Expat Finance Editor of CityPayCompare.com.

Today's date: {today}
Category: {category}
Topic: {topic_hint}

Write an authoritative, balanced, data-driven English guide (800+ words total) for high-income remote workers and expats evaluating an international move. Include realistic rent, effective tax, and net-savings comparisons.
Return STRICT JSON:
{{
  "id": "relocation-slug-{today}",
  "category": "{category}",
  "date": "{today}",
  "title": "High-CTR English SEO title",
  "excerpt": "2-sentence compelling meta description",
  "intro": "120+ word data-driven introduction",
  "sections": [
    {{"heading": "H2 Section 1", "body": "180+ word detailed comparison with realistic USD numbers"}},
    {{"heading": "H2 Section 2", "body": "180+ word hidden costs, tax nuances & visa considerations"}},
    {{"heading": "H2 Section 3", "body": "150+ word practical decision framework: who wins financially"}}
  ],
  "faqs": [
    {{"q": "FAQ 1", "a": "Clear, realistic answer 1"}},
    {{"q": "FAQ 2", "a": "Clear, realistic answer 2"}},
    {{"q": "FAQ 3", "a": "Clear, realistic answer 3"}}
  ],
  "zh_summary": "120字内中文审核摘要"
}}
"""
    resp = None
    for attempt in range(1, 4):
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except Exception as exc:
            print(f"Attempt {attempt}/3 API warning: {exc}")
            if attempt < 3:
                time.sleep(6 * attempt)

    if resp is None:
        print("Gemini API temporarily busy (503). Skipping new article so build_site.py still publishes site updates.")
        return

    new_art = json.loads(resp.text)
    if any(isinstance(a, dict) and a.get("id") == new_art.get("id") for a in articles):
        print("Duplicate slug skipped.")
        return

    articles.insert(0, new_art)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    SUMMARY_FILE.write_text(f"### 新文章：{new_art.get('title','')}\n\n{new_art.get('zh_summary','')}\n", encoding="utf-8")
    print(f"Generated relocation guide: {new_art.get('id')}")


if __name__ == "__main__":
    main()