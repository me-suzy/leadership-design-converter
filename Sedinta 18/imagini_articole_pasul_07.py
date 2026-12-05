"""Inserează în articole imaginea publică înaintea optimizării de la pasul 13."""

from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
SITE_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_SITE_ROOT", str(SCRIPT_DIR.parent / "site")))
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))


import re
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


SITE = Path(str(SITE_ROOT))
OUTPUT = Path(str(WORK_ROOT / 'fisiere_gata'))
INPUT = Path(str(WORK_ROOT / 'fisiere_html'))
ORIGIN = "https://neculaifantanaru.com/"
HOSTS = {"neculaifantanaru.com", "www.neculaifantanaru.com"}
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
SLOT = re.compile(
    r"<!--\s*FINNISHDATES\s*-->(?P<media>.*?)<!--\s*ARTICOL START\s*-->",
    re.DOTALL,
)
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
FEATURE = re.compile(r'<div\b[^>]*\bclass=["\'][^"\']*\bfeature-img-wrap\b[^"\']*["\'][^>]*>', re.I)
IMG_SRC = re.compile(r'(<img\b[^>]*?\s+src\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
SOCIAL_IMAGES = (
    'link[rel="image_src"][href], meta[name="thumbnail"][content], '
    'meta[itemprop="image"][content], meta[property="og:image"][content], '
    'meta[property="og:image:secure_url"][content], meta[name="twitter:image"][content]'
)


def image_url(value):
    """Acceptă doar adresele imaginilor publice ale site-ului."""
    if not value:
        return None
    address = urlsplit(urljoin(ORIGIN, value.strip()))
    path = unquote(address.path)
    if (
        address.scheme in {"http", "https"}
        and address.netloc.lower() in HOSTS
        and path.startswith("/images/")
        and Path(path).suffix.lower() in IMAGE_EXTENSIONS
        and ".." not in path.split("/")
        and "\\" not in path
    ):
        return ORIGIN + quote(path.lstrip("/"), safe="/")
    return None


def article_name(value):
    address = urlsplit(urljoin(ORIGIN, value or ""))
    path = unquote(address.path).strip("/")
    if (
        address.scheme not in {"http", "https"}
        or address.netloc.lower() not in HOSTS
        or "/" in path
        or "\\" in path
        or Path(path).suffix.lower() not in {".html", ".htm"}
    ):
        return None
    return Path(path).with_suffix(".html").name


def read_html(path):
    if not path.is_file():
        return None
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Sursele vechi pot amesteca UTF-8 cu octeți Windows-1252.
        # Recuperăm numai octeții invalizi, fără să rescriem fișierul sursă.
        text = raw.decode("utf-8-sig", errors="surrogateescape")
        text = re.sub(
            r"[\udc80-\udcff]",
            lambda match: bytes([ord(match[0]) - 0xDC00]).decode("cp1252", errors="replace"),
            text,
        )
    return BeautifulSoup(text, "html.parser")


def declared_image(document, include_meta=True):
    if document is None:
        return None
    tags = document.select(".feature-img-wrap img[src]")
    if include_meta:
        tags.extend(document.select('meta[property="og:image"][content]'))
    for tag in tags:
        url = image_url(tag.get("src") or tag.get("content"))
        if url:
            return url
    return None


def by_filename(filename, folders):
    stem = Path(filename).stem
    for extension in IMAGE_EXTENSIONS:
        basename = stem + "_image" + extension
        for folder in folders:
            path = folder / "images" / basename
            if path.is_file():
                return image_url("images/" + path.resolve().name)
    return None


def find_image(page, document, current, lang, site, output, input_dir):
    published = site / "Principal 2022"
    archive = published / "----------OLD"
    original = site / "Principal"
    own_input = read_html(input_dir / page.name)
    own_original = read_html(original / lang / page.name)
    own_archive = read_html(archive / lang / page.name)

    if lang == "en":
        for source in (own_input, own_original, own_archive, document):
            if source is None:
                continue
            flag = source.select_one('a[cunt_code="+40"], a:has(img[alt="ro"]), a:has(img[src$="flag_lang_ro.jpg"])')
            ro_name = article_name(flag.get("href")) if flag else None
            if not ro_name:
                continue
            url = (
                by_filename(ro_name, (published / "ro", output, original / "ro", archive / "ro"))
                or declared_image(read_html(original / "ro" / ro_name))
                or declared_image(read_html(archive / "ro" / ro_name))
                or declared_image(read_html(published / "ro" / ro_name), include_meta=False)
            )
            if url:
                return url

    return (
        by_filename(page.name, (published / lang, output, original / lang, archive / lang))
        or image_url(current)
        or declared_image(own_input)
        or declared_image(own_original)
        or declared_image(own_archive)
    )


def sync_image_links(text, url):
    head_end = HEAD_END.search(text)
    if not head_end:
        return text
    head = text[:head_end.start()]
    tags = BeautifulSoup(head, "html.parser").select(SOCIAL_IMAGES)
    previous = {tag.get("content") or tag.get("href") for tag in tags} - {None, "", url}
    if not previous:
        return text
    # Schimbă adresa veche în antet, inclusiv în schema articolului.
    values = previous | {escape(value) for value in previous}
    alternatives = "|".join(re.escape(value) for value in sorted(values, key=len, reverse=True))
    pattern = re.compile(r'(?<=["\'])(?:' + alternatives + r')(?=["\'])')
    return pattern.sub(lambda _: url, head) + text[head_end.start():]


def patch_article(text, page, lang, site, output, input_dir):
    slot = SLOT.search(text)
    if slot is None or 'class="article-card-new"' in text:
        return text, "secțiune de imagine inexistentă"

    media = slot["media"]
    section = BeautifulSoup(media, "html.parser")
    if section.select_one("iframe, video, picture"):
        return text, "multimedia păstrată"
    image = section.select_one(".feature-img-wrap img[src]")
    if image is None and section.select_one("img"):
        return text, "imagine inserată manual"

    document = BeautifulSoup(text, "html.parser")
    current = image.get("src") if image else None
    url = find_image(page, document, current, lang, site, output, input_dir)
    if not url:
        return text, "imaginea articolului nu a fost găsită"

    opening = FEATURE.search(media)
    if image:
        if opening and url != current:
            pos = opening.end()
            media = media[:pos] + IMG_SRC.sub(
                lambda m: f"{m[1]}{m[2]}{escape(url, quote=True)}{m[2]}", media[pos:], count=1
            )
    else:
        title_tag = document.select_one("h1") or document.title
        title = title_tag.get_text(" ", strip=True).split(" | ", 1)[0] if title_tag else page.stem
        eol = "\r\n" if "\r\n" in text else "\n"
        tag = f'<img src="{escape(url, quote=True)}" alt="{escape(title, quote=True)}" class="img-responsive">'
        if opening:
            pos = opening.end()
            media = media[:pos] + eol + f"                        {tag}" + media[pos:]
        else:
            trailing = media[len(media.rstrip()):]
            media = media.rstrip() + eol + eol.join((
                '                    <div class="space-before-image"></div>',
                '                    <div class="feature-img-wrap">',
                f"                        {tag}",
                '                    </div><br>',
            )) + (trailing or eol)

    result = text[:slot.start("media")] + media + text[slot.end("media"):]
    return sync_image_links(result, url), url


def update_html_files(directory, skip_files, lang, site=SITE, input_dir=INPUT):
    output = Path(directory)
    skipped = {name.casefold() for name in skip_files}
    for page in sorted(output.glob("*.html")):
        if page.name.casefold() in skipped:
            continue
        try:
            raw = page.read_bytes()
            text = raw.decode("utf-8-sig")
            updated, note = patch_article(text, page, lang, site, output, Path(input_dir))
            if updated != text:
                bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
                page.write_bytes(bom + updated.encode("utf-8"))
                print(f"[OK] {page.name}: {note}")
            else:
                print(f"[SKIP] {page.name}: {note}")
        except (OSError, UnicodeError, ValueError) as error:
            print(f"EROARE - {page.name}: {error}")
