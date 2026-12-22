"""Aliniază imaginile articolelor și miniaturile din Principal 2022/ro la JPG-urile publicate."""

import argparse
from html import unescape
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote, unquote, urljoin, urlsplit


SITE = Path(r"E:\Carte\BB\17 - Site Leadership")
HTML_DIR = SITE / "Principal 2022" / "ro"
IMAGE_DIR = HTML_DIR / "images"
ORIGIN = "https://neculaifantanaru.com"
HOSTS = {"neculaifantanaru.com", "www.neculaifantanaru.com"}
ARTICLE = re.compile(r"<!--\s*ARTICOL\s+START\s*-->", re.IGNORECASE)
CATEGORY = re.compile(r"<!--\s*ARTICOL\s+CATEGORIE\s+START\s*-->", re.IGNORECASE)
LISTING = re.compile(
    r"""\bclass\s*=\s*(["'])[^"']*\barticle-card-new\b[^"']*\1"""
    r'|"@type"\s*:\s*"CollectionPage"',
    re.IGNORECASE,
)
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
ARTICLE_PATH = re.compile(r"/([^/\\]+)\.html?", re.IGNORECASE)
THUMBNAIL_CLASSES = {"article-card-img", "mobile-article-img"}
META_TAG = re.compile(r"""<(meta|link)\b(?:[^"'<>]|"[^"]*"|'[^']*')*>""", re.IGNORECASE)
ATTRIBUTE = re.compile(r"""\s([^\s=<>]+)\s*=\s*(["'])(.*?)\2""", re.DOTALL)
QUOTED_IMAGE = re.compile(
    r"""(?P<quote>["'])(?P<url>(?:https?://(?:www\.)?neculaifantanaru\.com/|/)?images/"""
    r"""[^"'<>\r\n]+?\.(?:jpg|jpeg|png|webp)(?:[?#][^"'<>\r\n]*)?)(?P=quote)""",
    re.IGNORECASE,
)


def image_path(value):
    """Obține aceeași cale pentru un URL scris cu spații sau codificat."""
    address = urlsplit(unescape(value))
    if address.scheme and address.scheme.lower() not in {"http", "https"}:
        return None
    if address.netloc and address.netloc.lower() not in HOSTS:
        return None
    path = unquote(address.path).lstrip("/")
    if path.startswith("images/") or path == "icon-facebook.jpg":
        return path
    return None


def cover_fields(head):
    """Găsește valorile imaginilor sociale, păstrând pozițiile din HTML."""
    for tag in META_TAG.finditer(head):
        attrs = {a[1].lower(): a for a in ATTRIBUTE.finditer(tag[0])}
        values = {key: attr[3].strip().lower() for key, attr in attrs.items()}
        if tag[1].lower() == "link" and "image_src" in values.get("rel", "").split():
            field = attrs.get("href")
        elif tag[1].lower() == "meta" and (
            values.get("property") in {"og:image", "og:image:url", "og:image:secure_url"}
            or values.get("name") in {"thumbnail", "twitter:image", "twitter:image:src"}
            or "image" in values.get("itemprop", "").split()
        ):
            field = attrs.get("content")
        else:
            continue
        if field and (path := image_path(field[3])):
            yield tag.start() + field.start(3), tag.start() + field.end(3), path


def repair_article(text, image):
    end = HEAD_END.search(text)
    if not end:
        return text
    fields = list(cover_fields(text[:end.start()]))
    if not fields:
        return text
    url = f"{ORIGIN}/images/{quote(image)}"
    cover_paths = {path for _, _, path in fields if path.startswith("images/")}

    # Înlocuiește doar URL-urile care fac trimitere la aceeași imagine principală.
    # Linkurile către alte ilustrații din articol își păstrează adresa.
    for start, finish, _ in reversed(fields):
        text = text[:start] + url + text[finish:]

    def replace_reference(match):
        if image_path(match["url"]) in cover_paths:
            return f'{match["quote"]}{url}{match["quote"]}'
        return match[0]

    return QUOTED_IMAGE.sub(replace_reference, text)


class ListingThumbnails(HTMLParser):
    """Localizează atributele src ale miniaturilor din linkurile către articole."""

    def __init__(self, text, images):
        super().__init__(convert_charrefs=False)
        self.images = images
        self.line_offsets = [0, *(match.end() for match in re.finditer("\n", text))]
        self.link_image = None
        self.patches = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "a":
            address = urlsplit(urljoin(ORIGIN + "/", attrs.get("href") or ""))
            slug = ARTICLE_PATH.fullmatch(unquote(address.path))
            self.link_image = None
            if slug and address.scheme in {"http", "https"} and address.netloc.lower() in HOSTS:
                self.link_image = self.images.get(f"{slug[1]}_image.jpg".casefold())
            return

        if tag != "img" or not self.link_image or not (THUMBNAIL_CLASSES & set((attrs.get("class") or "").split())):
            return
        current = attrs.get("src")
        url = f"{ORIGIN}/images/{quote(self.link_image)}"
        if not current or current == url or not image_path(current):
            return

        src = next((attr for attr in ATTRIBUTE.finditer(self.get_starttag_text()) if attr[1].lower() == "src"), None)
        if src:
            line, column = self.getpos()
            offset = self.line_offsets[line - 1] + column
            self.patches.append((offset + src.start(3), offset + src.end(3), url))

    def handle_endtag(self, tag):
        if tag == "a":
            self.link_image = None


def repair_listing(text, images):
    found = ListingThumbnails(text, images)
    for start, finish, url in reversed(found.patches):
        text = text[:start] + url + text[finish:]
    return text, len(found.patches)


def save_html(page, original, changed):
    with tempfile.NamedTemporaryFile(dir=page.parent, prefix=".repara-imagini-", delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(changed)
        except BaseException:
            output.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        if page.read_bytes() != original:
            raise OSError("fișierul a fost modificat între timp")
        os.replace(temporary, page)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--aplica", action="store_true", help="Scrie corecțiile (implicit).")
    mode.add_argument(
        "--previzualizare",
        dest="aplica",
        action="store_false",
        help="Afișează corecțiile fără să modifice fișierele.",
    )
    parser.set_defaults(aplica=True)
    parser.add_argument("--html", type=Path, default=HTML_DIR, help="Dosarul cu articolele HTML RO din Principal 2022.")
    parser.add_argument("--imagini", type=Path, default=IMAGE_DIR, help="Copia locală a dosarului cu JPG-urile publicate.")
    options = parser.parse_args()
    for folder in (options.html, options.imagini):
        if not folder.is_dir():
            parser.error(f"Dosarul nu a fost găsit: {folder}")

    images = {
        file.name.casefold(): file.name
        for file in options.imagini.iterdir()
        if file.is_file() and file.name.lower().endswith("_image.jpg")
    }
    checked = changed = missing = errors = 0
    listings = changed_listings = thumbnails = 0
    for page in sorted(options.html.iterdir()):
        if not page.is_file() or page.suffix.lower() not in {".html", ".htm"}:
            continue
        try:
            original = page.read_bytes()
            text = original.decode("utf-8-sig")
            is_listing = bool(CATEGORY.search(text) or LISTING.search(text))
            if is_listing:
                listings += 1
                fixed, count = repair_listing(text, images)
                detail = f"{count} {'miniatură' if count == 1 else 'miniaturi'}"
            elif ARTICLE.search(text):
                checked += 1
                expected = f"{page.stem}_image.jpg"
                image = images.get(expected.casefold())
                if not image:
                    missing += 1
                    print(f"[LIPSEȘTE JPG] {page.name} → {expected}")
                    continue
                fixed = repair_article(text, image)
                detail = image
            else:
                continue
            if fixed == text:
                continue
            if options.aplica:
                bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
                save_html(page, original, bom + fixed.encode("utf-8"))
            if is_listing:
                changed_listings += 1
                thumbnails += count
            else:
                changed += 1
            print(f"[{'REPARAT' if options.aplica else 'DE REPARAT'}] {page.name} → {detail}")
        except (OSError, UnicodeError, ValueError) as error:
            errors += 1
            print(f"[EROARE] {page.name}: {error}")
    mode = "Aplicare" if options.aplica else "Previzualizare"
    print(f"{mode} — {checked} articole verificate, {changed} corecții, {missing} fără JPG local.")
    print(f"Index și categorii — {listings} pagini verificate, {thumbnails} miniaturi în {changed_listings} pagini, {errors} erori în total.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
