"""Pull book recs from Sarah's Goodreads "divine" shelf into books.html.

Reads the shelf's RSS feed and rewrites the block between
<!-- BOOKS:START --> and <!-- BOOKS:END --> in books.html.
Runs every day via .github/workflows/update-daily.yml, or by hand:
    python3 scripts/update_books.py

The shelf must be readable without signing in. Either:
  * set Goodreads → Settings → Privacy → "Who can view my profile" to "anyone", or
  * paste the shelf's private RSS link (it ends in ...&key=XXXX) into FEED below.
Uses only the Python standard library.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED = "https://www.goodreads.com/review/list_rss/94338001?shelf=divine"
PAGE = Path(__file__).resolve().parent.parent / "books.html"


def fetch_items():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (portfolio-books-updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    books = []
    for it in root.iter("item"):
        book_id = (it.findtext("book_id") or "").strip()
        cover = (it.findtext("book_large_image_url") or it.findtext("book_medium_image_url") or "").strip()
        if "nophoto" in cover:
            cover = ""
        books.append({
            "title": (it.findtext("title") or "").strip(),
            "author": (it.findtext("author_name") or "").strip(),
            "cover": cover,
            "link": f"https://www.goodreads.com/book/show/{book_id}" if book_id else (it.findtext("link") or "").strip(),
        })
    return books


def render(books):
    e = lambda s: html.escape(s, quote=True)
    out = []
    for b in books:
        if b["cover"]:
            media = f'<img src="{e(b["cover"])}" alt="Cover of {e(b["title"])}" loading="lazy">'
        else:
            media = f'<span class="book-blank">{e(b["title"])}</span>'
        out.append(
            f'        <li><a class="book" href="{e(b["link"])}" target="_blank" rel="noopener">'
            f'<span class="book-cover">{media}</span>'
            f'<span class="book-title">{e(b["title"])}</span>'
            f'<span class="book-author">{e(b["author"])}</span></a></li>'
        )
    return "\n".join(out)


def main():
    try:
        books = fetch_items()
    except Exception as err:  # private shelf, Goodreads hiccup, etc.
        print(f"Couldn't read the Goodreads shelf ({err}); leaving books.html unchanged.")
        return 0
    if not books:
        print("Shelf feed had no books; leaving books.html unchanged.")
        return 0
    page = PAGE.read_text(encoding="utf-8")
    new = re.sub(
        r"(<!-- BOOKS:START -->\n).*?(\n\s*<!-- BOOKS:END -->)",
        lambda m: m.group(1) + render(books) + m.group(2),
        page,
        flags=re.S,
    )
    if new == page:
        print("books.html: no change.")
    else:
        PAGE.write_text(new, encoding="utf-8")
        print(f"books.html: updated with {len(books)} books.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
