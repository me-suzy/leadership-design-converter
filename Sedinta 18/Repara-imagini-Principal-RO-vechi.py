"""Aliniază imaginea principală a fiecărui articol RO la JPG-ul cu același slug."""

import argparse
from html import unescape
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote, unquote, urlsplit


SITE = Path(r"E:\Carte\BB\17 - Site Leadership")
HTML_DIR = SITE / "Principal" / "ro"
IMAGE_DIR = SITE / "Principal 2022" / "ro" / "images"
ORIGIN = "https://neculaifantanaru.com"
HOSTS = {"neculaifantanaru.com", "www.neculaifantanaru.com"}
ARTICLE = re.compile(r"<!--\s*ARTICOL\s+START\s*-->", re.IGNORECASE)
CATEGORY = re.compile(r"<!--\s*ARTICOL\s+CATEGORIE\s+START\s*-->", re.IGNORECASE)
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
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


def save_article(page, original, changed):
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
    parser.add_argument("--html", type=Path, default=HTML_DIR, help="Dosarul cu articolele HTML RO.")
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
    for page in sorted(options.html.iterdir()):
        if not page.is_file() or page.suffix.lower() not in {".html", ".htm"}:
            continue
        try:
            original = page.read_bytes()
            text = original.decode("utf-8-sig")
            if not ARTICLE.search(text) or CATEGORY.search(text):
                continue
            checked += 1
            expected = f"{page.stem}_image.jpg"
            image = images.get(expected.casefold())
            if not image:
                missing += 1
                print(f"[LIPSEȘTE JPG] {page.name} → {expected}")
                continue
            fixed = repair_article(text, image)
            if fixed == text:
                continue
            if options.aplica:
                bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
                save_article(page, original, bom + fixed.encode("utf-8"))
            changed += 1
            print(f"[{'REPARAT' if options.aplica else 'DE REPARAT'}] {page.name} → {image}")
        except (OSError, UnicodeError, ValueError) as error:
            errors += 1
            print(f"[EROARE] {page.name}: {error}")
    mode = "Aplicare" if options.aplica else "Previzualizare"
    print(f"{mode} — {checked} articole verificate, {changed} corecții, {missing} fără JPG local, {errors} erori.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
