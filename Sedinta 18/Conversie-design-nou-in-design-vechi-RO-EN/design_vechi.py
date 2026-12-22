"""Transferă conținutul site-ului în șabloanele din Principal."""

import argparse
from html import escape
from pathlib import Path
import posixpath
import re
from shutil import copyfile
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup


SITE = Path("E:/Carte/BB/17 - Site Leadership")
HTML_EXTENSIONS = {".htm", ".html"}
HOME = {"ro": "https://neculaifantanaru.com/", "en": "https://neculaifantanaru.com/en/"}
HEAD = re.compile(r"<head\b[^>]*>(.*?)</head\s*>", re.I | re.S)
HEAD_TOKEN = re.compile(
    r"<!--.*?-->|<(?:script|style|noscript)\b[^>]*>.*?</(?:script|style|noscript)\s*>"
    r"|<title\b[^>]*>.*?</title\s*>"
    r"""|<(?:meta|link)\b(?:[^'"<>]|"[^"]*"|'[^']*')*>""",
    re.I | re.S,
)
PAGE_META_NAMES = {
    "description", "keywords", "abstract", "subject", "title", "author",
    "thumbnail", "robots", "googlebot",
}


def parse(html):
    return BeautifulSoup(html, "html.parser")


def read_html(path):
    # newline="" păstrează delimitatorii din șablon și ai fragmentelor sursă.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return stream.read()


def section(html, start, end, required=True):
    pattern = rf"<!--\s*{re.escape(start)}\s*-->(.*?)<!--\s*{re.escape(end)}\s*-->"
    match = re.search(pattern, html, re.I | re.S)
    if match is None and required:
        raise ValueError(f"Lipsește secțiunea {start} / {end}")
    return match


def replace_contents(html, match, content):
    start, end = match.span(1)
    return html[:start] + content + html[end:]


def replace_section(html, start, end, content):
    return replace_contents(html, section(html, start, end), content)


def replace_once(html, pattern, replacement, label):
    result, count = re.subn(pattern, replacement, html, count=1, flags=re.I | re.S)
    if not count:
        raise ValueError(f"Lipsește {label} în șablon")
    return result


def copy_schema(source, template):
    schema = section(source, "Schema Org Start", "Schema Org Final", required=False)
    if schema is None:
        return template
    old_schema = section(template, "Schema Org Start", "Schema Org Final", required=False)
    if old_schema:
        return replace_contents(template, old_schema, schema[1])
    return replace_once(template, r"</head\s*>",
                        lambda m: "<!-- Schema Org Start -->" + schema[1]
                        + "<!-- Schema Org Final -->\n" + m[0], "finalul antetului")


def metadata_key(token):
    if token.lower().startswith("<title"):
        return ("title",)
    if re.match(r"<(?:meta|link)\b", token, re.I) is None:
        return None
    tag = parse(token).find(["meta", "link"])
    if tag.name == "link":
        relations = {value.lower() for value in tag.get("rel", [])}
        if relations & {"canonical", "image_src"}:
            return ("link", "canonical" if "canonical" in relations else "image_src")
        if "alternate" in relations and tag.get("hreflang"):
            return ("alternate", tag["hreflang"].lower())
        return None
    for attribute in ("name", "property", "itemprop"):
        key = tag.get(attribute, "").lower()
        if key in PAGE_META_NAMES or key.startswith(("og:", "twitter:", "article:")):
            return ("meta", attribute, key)
        if attribute == "itemprop" and key in {"image", "datepublished", "datemodified"}:
            return ("meta", attribute, key)
    return None


def copy_metadata(source, template, newline):
    source_head = HEAD.search(source)
    template_head = HEAD.search(template)
    if source_head is None or template_head is None:
        raise ValueError("Lipsește elementul head")

    tags = {}
    for match in HEAD_TOKEN.finditer(source_head[1]):
        key = metadata_key(match[0])
        if key is not None:
            tags.setdefault(key, []).append(match[0])

    copied = set()

    def update_tag(match):
        key = metadata_key(match[0])
        if key not in tags:
            return match[0]
        if key in copied:
            return ""
        copied.add(key)
        return newline.join(tags[key])

    updated = HEAD_TOKEN.sub(update_tag, template_head[1])
    missing = [tag for key, group in tags.items() if key not in copied for tag in group]
    if missing:
        updated += "    " + (newline + "    ").join(missing) + newline
    return copy_schema(source, replace_contents(template, template_head, updated))


def copy_flags(source, template):
    new_flags = section(source, "FLAGS_1", "FLAGS", required=False)
    old_flags = section(template, "FLAGS_1", "FLAGS", required=False)
    if not new_flags or not old_flags:
        return template
    codes = {"+40": "ro", "+1": "en"}
    urls = {
        codes[anchor["cunt_code"]]: anchor["href"]
        for anchor in parse(new_flags[1]).select("a[cunt_code][href]")
        if anchor["cunt_code"] in codes
    }

    def update_anchor(match):
        flag = re.search(r"flag_lang_(ro|en)\.", match[0], re.I)
        url = urls.get(flag[1].lower()) if flag else None
        if url is None:
            return match[0]
        return re.sub(r"""\bhref\s*=\s*(["']).*?\1""",
                      lambda _m: f'href="{escape(url, quote=True)}"', match[0], count=1)

    updated = re.sub(r"<a\b[^>]*>.*?</a\s*>", update_anchor, old_flags[1], flags=re.I | re.S)
    return replace_contents(template, old_flags, updated)


def category_link(anchor, lang):
    if not anchor:
        return ""
    name = anchor.get_text(" ", strip=True)
    prefix = "Vezi toate articolele din " if lang == "ro" else "View all articles from "
    href = escape(anchor["href"], quote=True)
    title = escape(anchor.get("title") or prefix + name, quote=True)
    return f'<a href="{href}" title="{title}" class="external" rel="category tag">{escape(name)}</a>'


def byline(date, category, author, lang):
    date = date.rstrip(" ,")
    if date and not date.lower().startswith("on "):
        date = "On " + date
    category = category_link(category, lang)
    value = escape(date)
    if category:
        value += (", in " if value else "") + category
    if author:
        value += (", " if value else "") + escape(author)
    return value


def article_in_legacy(source, template, lang):
    body = section(source, "SASA-1", "SASA-2")
    date_block = section(source, "STARTDATES", "FINNISHDATES")
    title_matches = list(re.finditer(
        r"<h1\b[^>]*>(.*?)</h1\s*>", source[:date_block.start()], re.I | re.S
    ))
    if not title_matches:
        raise ValueError("Lipsește titlul articolului în pagina nouă")
    title = title_matches[-1][1]

    dates = parse(date_block[1])
    anchors = dates.select("a[href]")
    date = next((a.get_text(" ", strip=True) for a in anchors
                 if a.get_text(" ", strip=True).lower().startswith("on ")), "")
    category = next((a for a in anchors if a["href"]
                     and not a["href"].lower().startswith(("javascript:", "#"))), None)
    author = next((a.get_text(" ", strip=True) for a in anchors
                   if a.get_text(" ", strip=True).lower().startswith("by ")), "")
    if not date:
        raise ValueError("Lipsește data vizibilă a articolului în pagina nouă")

    old_header = section(template, "ARTICOL START", "SASA-1")
    header = replace_once(old_header[1], r"(<h1\b[^>]*>).*?(</h1\s*>)",
                          lambda m: m[1] + title + m[2], "titlul articolului")
    header = replace_once(
        header, r"""(<td\b[^>]*\bclass=["']text_dreapta["'][^>]*>).*?(</td\s*>)""",
        lambda m: m[1] + byline(date, category, author, lang) + m[2], "linia cu dată și autor",
    )
    result = replace_contents(template, old_header, header)
    return replace_section(result, "SASA-1", "SASA-2", body[1])


def legacy_card(card, lang):
    title = card.select_one('h2[itemprop="name"] a[href], .article-header h2 a[href]')
    more = card.select_one(".article-body a[href]")
    time = card.select_one(".blog-post time")
    author = card.select_one(".author-info")
    category = card.select_one(".blog-post a[href]")
    lead = card.select_one(".upgrade-card-lead, .article-body p")
    if title is None or time is None:
        raise ValueError("O intrare din listă nu are titlu cu link sau dată")
    href = escape(title["href"], quote=True)
    more_href = escape(more["href"], quote=True) if more else href
    name = title.decode_contents()
    date = re.sub(r",?\s+in\s*$", "", time.get_text(" ", strip=True), flags=re.I)
    author_text = author.get_text(" ", strip=True) if author else ""
    introduction = lead.decode_contents() if lead else ""
    read_more = "citește mai departe" if lang == "ro" else "read more"
    image = card.select_one(".article-image-container img[src]")
    data = ""
    if image:
        # Designul vechi afișează numai text în listă. Păstrăm datele miniaturii în HTML.
        data = "".join(
            f' data-image-{field}="{escape(image[field], quote=True)}"'
            for field in ("src", "alt", "width", "height") if image.has_attr(field)
        )
    if time.has_attr("datetime"):
        data += f' data-datetime="{escape(time["datetime"], quote=True)}"'
    return f"""    <table width="601" border="0">
        <tbody>
            <tr>
                <td><span class="den_articol"><a href="{href}" class="linkMare"{data}>{name}</a></span></td>
            </tr>
            <tr>
                <td class="text_dreapta">{byline(date, category, author_text, lang)}</td>
            </tr>
        </tbody>
    </table>
    <p class="text_obisnuit2"><em>{introduction}</em></p>
    <table width="552" border="0">
        <tbody>
            <tr>
                <td width="552"><div align="right" id="external2"><a href="{more_href}">{read_more} </a><a href="{HOME[lang]}" title=""><img src="Arrow3_black_5x7.gif" alt="" width="5" height="7" class="arrow"></a></div></td>
            </tr>
        </tbody>
    </table>
    <p class="text_obisnuit"></p>"""


def category_in_legacy(source, template, lang, newline):
    section_html = section(source, "ARTICOL START", "ARTICOL FINAL")[1]
    cards = parse(section_html).select(".article-card-new")
    if not cards:
        raise ValueError("Lista din designul nou nu conține fișe de articol")
    rows = "\n".join(legacy_card(card, lang) for card in cards)
    listing = "\n<div align=\"justify\">\n" + rows + "\n</div>\n"
    return replace_section(template, "ARTICOL CATEGORIE START", "ARTICOL CATEGORIE FINAL",
                           listing.replace("\n", newline)), len(cards)


def convert(source, template, lang):
    newline = "\r\n" if "\r\n" in template else "\n"
    if section(source, "SASA-1", "SASA-2", required=False):
        result = article_in_legacy(source, template, lang)
        kind = "articol"
    else:
        result, count = category_in_legacy(source, template, lang, newline)
        kind = f"categorie, {count} intrări"
    return copy_flags(source, copy_metadata(source, result, newline)), kind


def write_page(path, html):
    # Fișierul final este înlocuit abia după ce rezultatul complet a fost scris.
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(html.encode("utf-8"))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def local_asset(url, parent=""):
    try:
        parts = urlsplit(url.strip().replace("\\", "/"))
    except ValueError:
        return None
    path = unquote(parts.path).replace("\\", "/")
    if parts.scheme or parts.netloc or not path or path.startswith("/") or ":" in path:
        return None
    relative = posixpath.normpath(posixpath.join(parent, path))
    if relative == ".." or relative.startswith("../"):
        return None
    return relative


def copy_preview_assets(html, template_dir, asset_dirs, output, seen):
    document = parse(html)
    urls = [tag.get("src") or tag.get("background")
            for tag in document.select("[src], [background]")]
    urls.extend(tag["href"] for tag in document.select(
        'link[rel~="stylesheet"][href], link[rel~="icon"][href], link[rel~="apple-touch-icon-precomposed"][href]'
    ))
    pending = {local_asset(url) for url in urls if url}
    pending.discard(None)
    while pending:
        relative = pending.pop()
        if relative in seen:
            continue
        seen.add(relative)
        asset = next((base / relative for base in (template_dir, *asset_dirs)
                      if (base / relative).is_file()), None)
        if asset is None:
            continue
        destination = output / relative
        if not destination.resolve().is_relative_to(output):
            raise ValueError(f"Resursa iese din directorul de rezultat: {relative}")
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            copyfile(asset, destination)
        if asset.suffix.lower() == ".css":
            css = asset.read_text(encoding="utf-8-sig", errors="replace")
            for url in re.findall(r"""url\(\s*["']?([^)"']+)["']?\s*\)""", css, re.I):
                dependency = local_asset(url, posixpath.dirname(relative))
                if dependency and dependency not in seen:
                    pending.add(dependency)


def choose_input(lang, initial_dir):
    import tkinter as tk
    from tkinter import filedialog, ttk

    window = tk.Tk()
    title = "Conversie în designul vechi"
    window.title(f"{title} · {lang.upper()}" if lang else title)
    window.resizable(False, False)
    window.attributes("-topmost", True)
    language = tk.StringVar(window, value=lang or "ro")
    selected = None

    def choose(folder):
        nonlocal selected
        current_lang = language.get()
        options = {"parent": window, "initialdir": initial_dir or SITE / "Principal 2022" / current_lang}
        if folder:
            path = filedialog.askdirectory(title="Alege dosarul cu fișiere HTML", **options)
        else:
            path = filedialog.askopenfilename(
                title="Alege un fișier HTML", filetypes=[("Fișiere HTML", ("*.html", "*.htm"))],
                **options,
            )
        if path:
            selected = (current_lang, Path(path))
            window.destroy()

    frame = ttk.Frame(window, padding=20)
    frame.pack()
    if lang is None:
        languages = ttk.LabelFrame(frame, text="Limba rezultatului", padding=8)
        languages.pack(fill="x", pady=(0, 12))
        ttk.Radiobutton(languages, text="Română (RO)", variable=language, value="ro").pack(side="left")
        ttk.Radiobutton(languages, text="Engleză (EN)", variable=language, value="en").pack(side="left")
    ttk.Label(frame, text="Ce vrei să convertești în designul vechi?").pack(pady=(0, 12))
    ttk.Button(frame, text="Un fișier HTML", command=lambda: choose(False)).pack(fill="x", pady=3)
    ttk.Button(frame, text="Toate fișierele HTML dintr-un dosar",
               command=lambda: choose(True)).pack(fill="x", pady=3)
    ttk.Button(frame, text="Anulează", command=window.destroy).pack(fill="x", pady=3)
    window.mainloop()
    return selected


def main(lang=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Conversie design nou → design vechi")
    parser.add_argument("pages", nargs="*", help="Fișiere HTML sau dosare. Fără argumente se deschide selectorul.")
    if lang is None:
        parser.add_argument("--lang", choices=("ro", "en"), help="Limba conversiei pentru rularea din terminal.")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--templates", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    lang = lang or args.lang
    selected = args.pages
    interactive = not selected
    if interactive:
        choice = choose_input(lang, args.source)
        if choice is None:
            return 0
        lang, path = choice
        selected = [path]
    elif lang is None:
        parser.error("Pentru conversie din terminal, indică --lang ro sau --lang en.")

    args.source = args.source or SITE / "Principal 2022" / lang
    args.templates = args.templates or SITE / "Principal" / lang
    args.output = args.output or Path(__file__).resolve().parent / "rezultate-design-vechi" / lang

    sources = []
    for entry in selected:
        path = Path(entry).expanduser()
        if not path.exists() and path.parent == Path("."):
            path = args.source / path
        if path.is_dir():
            pages = sorted(page for page in path.iterdir()
                           if page.is_file() and page.suffix.lower() in HTML_EXTENSIONS)
            if not pages:
                parser.error(f"Dosarul nu conține fișiere HTML: {path}")
            sources.extend(pages)
        elif path.is_file() and path.suffix.lower() in HTML_EXTENSIONS:
            sources.append(path)
        else:
            parser.error(f"Indică un fișier HTML sau un dosar existent: {path}")

    output = args.output.resolve()
    protected_dirs = (args.source.resolve(), args.templates.resolve())
    if (any(output.is_relative_to(folder) for folder in protected_dirs)
            or any((output / source.name).resolve() == source.resolve() for source in sources)):
        parser.error("--output trebuie să fie separat de sursă și de dosarul cu șabloane.")

    output.mkdir(parents=True, exist_ok=True)
    failures = 0
    assets_by_directory = {}
    for source in sources:
        name = source.name
        try:
            asset_dirs = (source.parent, args.source)
            converted, kind = convert(read_html(source), read_html(args.templates / name), lang)
            assets = assets_by_directory.setdefault(source.parent, set())
            copy_preview_assets(converted, args.templates, asset_dirs, output, assets)
            path = output / name
            write_page(path, converted)
            print(f"[OK] {name} ({kind}) → {path}")
        except (OSError, UnicodeError, ValueError) as error:
            failures += 1
            print(f"[EROARE] {name}: {error}", file=sys.stderr)
    if interactive:
        import tkinter as tk
        from tkinter import messagebox

        window = tk.Tk()
        window.withdraw()
        message = f"Fișiere convertite: {len(sources) - failures} din {len(sources)}\n\n{output}"
        if failures:
            messagebox.showwarning("Conversia s-a încheiat cu erori", message, parent=window)
        else:
            messagebox.showinfo("Conversie finalizată", message, parent=window)
        window.destroy()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
