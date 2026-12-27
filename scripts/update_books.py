"""Pull book recs from Sarah's Goodreads "divine" shelf into books.html.

Reads the shelf's public Goodreads widget and rewrites the block between
<!-- BOOKS:START --> and <!-- BOOKS:END --> in books.html.
Runs every day via .github/workflows/update-daily.yml, or by hand:
    python3 scripts/update_books.py

The Goodreads profile must stay public ("Who can view my profile: anyone").
Uses only the Python standard library.
"""
import html
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Goodreads retired RSS feeds; its embeddable shelf widget is still public.
WIDGET = "https://www.goodreads.com/review/grid_widget/94338001?shelf=divine&num_books=200"
SHELF = "https://www.goodreads.com/review/list/94338001?shelf=divine"
UA = {"User-Agent": "Mozilla/5.0 (portfolio-books-updater)"}
SITE = Path(__file__).resolve().parent.parent
PAGE = SITE / "books.html"
HOME = SITE / "index.html"
# Home page shows only these favorites (titles as they appear on Goodreads).
HOME_PICKS = ["Cloud Cuckoo Land"]


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2)


def book_details(book_id, title):
    """Public book page -> (link, author). Review links need a sign-in, book pages don't."""
    url = f"https://www.goodreads.com/book/show/{book_id}"
    try:
        page = get(url)
    except Exception:
        return url, ""
    og = re.search(r'og:title" content="([^"]*)', page)
    author = re.search(r'ContributorLink__name"[^>]*>([^<]+)', page) or re.search(
        r"<title[^>]*>.*? by (.+?) \| Goodreads", page)
    if og and html.unescape(og.group(1)).strip().lower() != title.lower():
        # Cover id wasn't the book id; fall back to a search for the title.
        return "https://www.goodreads.com/search?q=" + urllib.parse.quote(title), ""
    return url, html.unescape(author.group(1)).strip() if author else ""


def known_authors():
    """Authors already on the page, so a failed lookup never wipes one out."""
    try:
        page = PAGE.read_text(encoding="utf-8")
    except OSError:
        return {}
    return {
        html.unescape(t): html.unescape(a)
        for t, a in re.findall(r'data-title="([^"]*)" data-author="([^"]+)"', page)
    }


def fetch_items():
    cached = known_authors()
    js = get(WIDGET)
    # The widget is JS: var widget_code = '...escaped html...';
    markup = js.replace('\\"', '"').replace("\\/", "/").replace("\\n", "\n").replace("\\'", "'")
    books = []
    for m in re.finditer(r'<a title="([^"]*)"[^>]*>\s*<img[^>]*src="([^"]+)"', markup):
        title = html.unescape(m.group(1)).strip()
        cover = m.group(2)
        book_id = re.search(r"/(\d+)(?:\._S[XY]\d+_)?\.\w+$", cover)
        if "nophoto" in cover:
            cover = ""
        cover = re.sub(r"\._S[XY]\d+_(?=\.\w+$)", "", cover)  # full-size image
        if book_id and cover:
            link, author = book_details(book_id.group(1), title)
        else:
            link, author = "https://www.goodreads.com/search?q=" + urllib.parse.quote(title), ""
        author = author or cached.get(title, "")
        books.append({"title": title, "author": author, "cover": cover, "link": link})
    return books


def render(books):
    """Each book is a spine on a shelf; clicking it slides the cover out."""
    e = lambda s: html.escape(s, quote=True)
    out = []
    for i, b in enumerate(books):
        seed = sum(ord(c) for c in b["title"])
        height = 80 + seed % 19             # spines of slightly different heights
        width = 36 + min(len(b["title"]), 28) // 2
        surname = b["author"].split()[-1] if b["author"] else ""
        cover = (
            f'<img src="{e(b["cover"])}" alt="Cover of {e(b["title"])}" crossorigin="anonymous">'
            if b["cover"] else f'<span class="book-blank">{e(b["title"])}</span>'
        )
        out.append(
            f'        <li class="shelf-book{" open" if i == 0 else ""}" style="--h:{height}%;--w:{width}px"'
            f' data-title="{e(b["title"])}" data-author="{e(b["author"])}" data-link="{e(b["link"])}">'
            f'<button class="spine" type="button" aria-expanded="{"true" if i == 0 else "false"}">'
            f'<span class="spine-title">{e(b["title"])}</span><span class="spine-author">{e(surname)}</span></button>'
            f'<a class="spine-cover" href="{e(b["link"])}" target="_blank" rel="noopener" tabindex="-1">{cover}</a></li>'
        )
    return "\n".join(out)


def render_home(books):
    """The all-time favorite's title and author for the home page."""
    e = lambda s: html.escape(s, quote=True)
    picks = [b for b in books if b["title"] in HOME_PICKS] or books[:1]
    out = []
    for b in picks:
        out.append(f'          <p class="fav-title"><a href="books.html">{e(b["title"])}</a></p>')
        if b["author"]:
            out.append(f'          <p class="fav-author">{e(b["author"])}</p>')
    return "\n".join(out)


def replace_block(path, marker, body):
    page = path.read_text(encoding="utf-8")
    new = re.sub(
        rf"(<!-- {marker}:START -->)\n?.*?(\n[ \t]*<!-- {marker}:END -->)",
        lambda m: m.group(1) + "\n" + body + m.group(2),
        page,
        flags=re.S,
    )
    if new != page:
        path.write_text(new, encoding="utf-8")
        print(f"{path.name}: updated.")
    else:
        print(f"{path.name}: no change.")


def main():
    try:
        books = fetch_items()
    except Exception as err:  # private shelf, Goodreads hiccup, etc.
        print(f"Couldn't read the Goodreads shelf ({err}); leaving books.html unchanged.")
        return 0
    if not books:
        print("Shelf widget had no books; leaving books.html unchanged.")
        return 0
    replace_block(PAGE, "BOOKS", render(books))
    replace_block(HOME, "BOOKS-HOME", render_home(books))
    return 0


if __name__ == "__main__":
    sys.exit(main())
