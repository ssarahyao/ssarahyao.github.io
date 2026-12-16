"""Pull Sarah's latest Stanford Daily articles into writing.html (all) and index.html (latest 2).

Reads the public RSS feed of her author page and rewrites the block between
<!-- DAILY:START/END --> in writing.html and <!-- DAILY-HOME:START/END --> in index.html.
Runs automatically every day via .github/workflows/update-daily.yml,
or by hand:  python3 scripts/update_daily.py
Uses only the Python standard library.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://stanforddaily.com/author/sqyao/feed/"
ROOT = Path(__file__).resolve().parent.parent
# (file, marker, how many articles)
TARGETS = [(ROOT / "writing.html", "DAILY", None), (ROOT / "index.html", "DAILY-HOME", 2)]
MAX_ITEMS = 6


def fetch_items():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (portfolio-feed-updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    items = []
    for it in root.iter("item"):
        desc = html.unescape(re.sub(r"<[^>]+>", "", it.findtext("description") or ""))
        desc = re.sub(r"\s*The post .* appeared first on The Stanford Daily\.?\s*$", "", desc, flags=re.S).strip()
        date = parsedate_to_datetime(it.findtext("pubDate"))
        items.append({
            "title": (it.findtext("title") or "").strip(),
            "link": (it.findtext("link") or "").strip(),
            "desc": desc,
            "date": date.strftime("%b %-d, %Y"),
        })
    return items[:MAX_ITEMS]


def render(items):
    out = []
    for i in items:
        e = lambda s: html.escape(s, quote=True)
        out.append(
            f'        <li><span class="when">{e(i["date"])}</span><div class="what">'
            f'<a href="{e(i["link"])}" target="_blank" rel="noopener">{e(i["title"])}</a>'
            f'<p>{e(i["desc"])}</p></div></li>'
        )
    return "\n".join(out)


def main():
    items = fetch_items()
    if not items:
        print("Feed returned no articles; leaving pages unchanged.")
        return 0
    for path, marker, limit in TARGETS:
        page = path.read_text(encoding="utf-8")
        chosen = items if limit is None else items[:limit]
        new = re.sub(
            rf"(<!-- {marker}:START -->\n).*?(\n\s*<!-- {marker}:END -->)",
            lambda m: m.group(1) + render(chosen) + m.group(2),
            page,
            flags=re.S,
        )
        if new == page:
            print(f"{path.name}: no change.")
        else:
            path.write_text(new, encoding="utf-8")
            print(f"{path.name}: updated with {len(chosen)} articles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
