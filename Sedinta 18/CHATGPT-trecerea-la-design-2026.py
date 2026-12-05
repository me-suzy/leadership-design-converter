"""Optimizează HTML-ul produs de pasul 12 al fluxului RO/EN."""

from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
SITE_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_SITE_ROOT", str(SCRIPT_DIR.parent / "site")))
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import argparse
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import re
from shutil import copyfile
import tempfile
from urllib.parse import unquote, urlsplit

from PIL import Image

DOMAIN = "neculaifantanaru.com"
SCRIPT_DIR = Path(__file__).resolve().parent
SITE = Path(str(SITE_ROOT / 'Principal 2022'))
FLAGS = re.compile(r"<!--\s*FLAGS_1\s*-->.*?<!--\s*FLAGS\s*-->", re.S)
JSON_LD = re.compile(
    r"""<script\b(?=[^>]*\btype\s*=\s*["']application/ld\+json["'])[^>]*>.*?</script\s*>""",
    re.I | re.S,
)
CARD = re.compile(
    r'(?m)^([ \t]*)<!-- Layout DESKTOP -->[ \t]*\n'
    r'\1<div class="desktop-layout d-none d-md-block">[ \t]*\n'
    r'([\s\S]*?)^\1</div>[ \t]*\n'
    r'\1<!-- Layout MOBIL -->[ \t]*\n'
    r'\1<div class="mobile-layout d-block d-md-none">[ \t]*\n'
    r'([\s\S]*?)^\1</div>[ \t]*(?:\n|$)'
)
OLD_CARD_CSS = re.compile(r'(?ms)^[ \t]*<style\b[^>]*>(?:(?!</style>).)*\.desktop-layout \.article-header(?:(?!</style>).)*</style>[ \t]*\n')
GENERATED_FORM = re.compile(
    r'<div class="bebe-child blue" data-upgrade-form data-form-script="'
    r'(?P<script>https://fs2\.formsite\.com/include/form/embedManager\.js\?(?P<id>\d+))">'
    r'(?P<space>\r?\n(?P<indent>[ \t]*))'
    r'(?P<anchor><a\b[^>]*\bid="formAnchor(?P=id)"[^>]*></a>)'
    r'\r?\n[ \t]*<a class="upgrade-form-link" '
    r'href="(?P<url>https://fs2\.formsite\.com/res/showFormEmbed\?[^"<>\s]+)" '
    r'target="_blank" rel="noopener">[^<]*</a>',
)
INLINE_FORM = re.compile(
    r'(?m)^(?P<indent>[ \t]+)(?P<anchor><a\b[^>]*\bid="formAnchor(?P<id>\d+)"[^>]*></a>)'
    r'\s*<script\s+src="(?P<script>https://fs2\.formsite\.com/include/form/embedManager\.js\?(?P=id))">'
    r'\s*</script>\s*<script>\s*(?P<embed>EmbedManager\.embed\((?:(?!</script>).)*?\);)'
    r'\s*</script>',
    re.S,
)
CSS = (
    "vendor/css/bundle.min.css", "creative-studio/css/menu.css", "creative-studio/css/country-dropdown.css",
    "creative-studio/css/footer.css", "creative-studio/css/style.css", "creative-studio/css/custom.css",
    "creative-studio/css/booksSection.css", "creative-studio/css/upgrade.css",
)
JS = (
    "vendor/js/bundle.min.js", "vendor/js/wow.min.js", "creative-studio/js/menu.js",
    "creative-studio/js/country-dropdown.js", "creative-studio/js/upgrade.js",
)
MARKER = '<!-- CHATGPT-DESIGN-2026 -->'
OPTIMIZED_HEAD = re.compile(
    rf'(?ms)^    {re.escape(MARKER)}\r?\n(?:(?!</head>).)*?'
    r'^    <script src="creative-studio/js/upgrade\.js" defer></script>(?=\r?$)'
)
GENERATED_VARIANT = r"images/responsive/[^/,\"\r\n]+-[0-9a-f]{12}-\d+\.webp \d+w"
GENERATED_PICTURE = re.compile(
    r'(?m)^([ \t]*)<picture>\r?\n'
    r'\1    <source type="image/webp"\r?\n'
    rf'\1            srcset="{GENERATED_VARIANT}(?:, {GENERATED_VARIANT})*"\r?\n'
    r'\1            sizes="[^"\r\n]+">\r?\n'
    r'\1    (<img [^\r\n]*>)\r?\n'
    r'\1</picture>(?=\r?$)',
)
FONTS = "https://fonts.googleapis.com/css2?family=Montserrat:wght@100..900&family=Source+Sans+Pro:wght@300;400;600;700;900&display=swap"
UNSUPPORTED = re.compile(r'(?i)(?:data-fancybox\s*=|[\s"\'](?:swiper(?:-container)?|slick-slider|rev_slider|parallaxie|numscroller|testimonial-two|owl-split|js-grid-mosaic(?:-flat)?|blog-masonry|js-rotating|animated-cursor)[\s"\'])')


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.offsets = [0, *(match.end() for match in re.finditer("\n", source))]
        self.items = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        row, col = self.getpos()
        self.items.append((tag, self.offsets[row - 1] + col, self.get_starttag_text(), dict(attrs)))


def public_asset(url, lang):
    address = urlsplit(url)
    if address.netloc and address.netloc.lower() not in {DOMAIN, "www." + DOMAIN}:
        return None
    if not address.netloc and address.scheme:
        return None
    path = PurePosixPath(unquote(address.path).lstrip("/"))
    if not path.parts or ".." in path.parts or any("\\" in part or ":" in part for part in path.parts):
        return None
    if address.netloc and path.parts[0] == "en":
        return Path(*path.parts[1:]), "en"
    return Path(*path.parts), "ro" if address.netloc or address.path.startswith("/") else lang


def install_assets(output):
    assets = SCRIPT_DIR / "design-2026-assets"
    if assets.is_dir():
        for source in assets.rglob("*"):
            if source.is_file() and source.name.lower() not in {"loader.html.txt", "design-2026-assets.zip"}:
                target = output / source.relative_to(assets)
                if target.is_file() and sha256(target.read_bytes()).digest() == sha256(source.read_bytes()).digest():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                atomic_write(target, source.read_bytes())
    required = (*CSS, *JS, "creative-studio/img/bg-768.webp", "creative-studio/img/bg-1440.webp",
                "creative-studio/img/bg-1920.webp", "creative-studio/img/flags-upgrade.png")
    missing = [name for name in required if not (output / name).is_file()]
    if missing:
        raise ValueError("Resursele pilotului lipsesc: " + ", ".join(missing))


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".design-2026-", delete=False) as sink:
        scratch = Path(sink.name)
        try:
            sink.write(data)
        except BaseException:
            sink.close()
            scratch.unlink(missing_ok=True)
            raise
    try:
        os.replace(scratch, path)
    finally:
        scratch.unlink(missing_ok=True)


def rewrite_card(match):
    body = re.sub(r'(?m)^    (?=[ \t]*\S)', '', match[2])
    body = re.sub(r'(<h2 class="[^"]*)"', r'\1 upgrade-card-title"', body, count=1)
    body = re.sub(r'(<p class="[^"]*)"', r'\1 upgrade-card-lead"', body, count=1)
    return re.sub(r'(<a [^\n]*class="[^"]*btn-setting[^"]*)"', r'\1 upgrade-card-link"', body, count=1)


def rewrite_images(text, output, site, lang, flag_sections):
    patches = []
    warnings = []
    card_count = 0
    for tag, pos, raw, attrs in Tags(text).items:
        if tag != "img" or not attrs.get("src") or any(m.start() <= pos < m.end() for m in flag_sections):
            continue
        src = attrs["src"]
        resolved = public_asset(src, lang)
        if resolved is None:
            continue
        path, asset_lang = resolved
        classes = set((attrs.get("class") or "").split())
        card = "article-card-img" in classes
        featured = "img-responsive" in classes and path.parts[0].lower() == "images"
        if card:
            card_count += 1
        # Canonical language folder wins over residual images from earlier RO/EN runs.
        candidates = (site / asset_lang / path, site / "ro" / path, output / path)
        original = next((candidate for candidate in candidates if candidate.is_file()), None)
        if original is None:
            if card or featured:
                warnings.append(f"imagine fără sursă locală: {src}")
            continue
        try:
            with Image.open(original) as image:
                attrs.setdefault("width", str(image.width))
                attrs.setdefault("height", str(image.height))
                # Keep the JPEG URL if it already points to the website. Relative originals
                # used by the template are copied to the staging directory for local tests.
                if not urlsplit(src).netloc and not src.startswith("/"):
                    target = output / path
                    if not target.is_file():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        copyfile(original, target)
                if card and card_count > 2:
                    attrs.setdefault("loading", "lazy")
                    attrs.setdefault("decoding", "async")
                img = "<img " + " ".join(key if value is None else key + '="' + escape(value, quote=True) + '"'
                                         for key, value in attrs.items()) + (" />" if raw.endswith("/>") else ">")
                patches.append((pos, len(raw), img))
        except (OSError, ValueError) as error:
            warnings.append(f"imagine ignorată {src}: {error}")
    for pos, length, replacement in reversed(patches):
        text = text[:pos] + replacement + text[pos + length:]
    return text, warnings


def optimized_head(loader):
    styles = "".join(f'    <link rel="stylesheet" href="{path}">\n' for path in CSS)
    fonts = escape(FONTS, quote=True)
    font = f'    <link rel="stylesheet" href="{fonts}">\n'
    scripts = "".join(f'    <script src="{path}" defer></script>\n' for path in JS)
    return f"    {MARKER}\n{loader.rstrip()}\n{styles}{font}{scripts}"


def defer_signup_forms(text, line_end):
    """Încarcă formularul în pagină, după ce resursele inițiale sunt gata."""
    def bootstrap(form, embed):
        lines = (
            "<script>",
            "    (() => {",
            "        const anchorScript = document.currentScript;",
            "        const container = anchorScript.closest('.bebe-container') || anchorScript.parentElement;",
            "        function loadForm() {",
            "            const script = document.createElement('script');",
            f"            script.src = {json.dumps(form['script'])};",
            "            script.async = true;",
            "            script.addEventListener('load', () => {",
            "                if (!window.EmbedManager || typeof EmbedManager.embed !== 'function') return;",
            *(f"                {line}" for line in embed),
            "            }, { once: true });",
            "            anchorScript.before(script);",
            "        }",
            "        function observeForm() {",
            "            if (!('IntersectionObserver' in window)) {",
            "                loadForm();",
            "                return;",
            "            }",
            "            const observer = new IntersectionObserver(entries => {",
            "                if (!entries.some(entry => entry.isIntersecting)) return;",
            "                observer.disconnect();",
            "                loadForm();",
            "            }, { rootMargin: '350px 0px' });",
            "            observer.observe(container);",
            "        }",
            "        if (document.readyState === 'complete') {",
            "            observeForm();",
            "        } else {",
            "            window.addEventListener('load', observeForm, { once: true });",
            "        }",
            "    })();",
            "</script>",
        )
        return "".join(line_end + form["indent"] + line for line in lines)

    def replace_fallback(form):
        key = json.dumps(unescape(form["url"])).replace("<", "\\u003c")
        embed = (
            "EmbedManager.embed({",
            f"    key: {key},",
            '    width: "132%"',
            "});",
        )
        return (
            '<div class="bebe-child blue">' + form["space"] + form["anchor"]
            + bootstrap(form, embed)
        )

    def replace_inline(form):
        embed = form["embed"].splitlines()
        indent = form["indent"]
        embed[1:] = [line.removeprefix(indent).removeprefix("    ") for line in embed[1:]]
        return indent + form["anchor"] + bootstrap(form, embed)

    text = GENERATED_FORM.sub(replace_fallback, text)
    return INLINE_FORM.sub(replace_inline, text)


def optimize(raw, output, site, lang, loader):
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text = raw.decode("utf-8-sig")
    line_end = "\r\n" if "\r\n" in text else "\n"
    head = optimized_head(loader)
    if MARKER in text:
        result, count = OPTIMIZED_HEAD.subn(lambda _: head.rstrip("\n").replace("\n", line_end), text, count=1)
        if not count:
            return None, "secțiune optimizată necunoscută"
        result = GENERATED_PICTURE.sub(r"\1\2", result)
        result = defer_signup_forms(result, line_end)
        if result == text:
            return None, "deja optimizat"
        return bom + result.encode("utf-8"), []
    original_flags = FLAGS.findall(text)
    original_json_ld = JSON_LD.findall(text)
    if not original_flags:
        return None, "șablon fără bloc FLAGS"
    text = text.replace("\r\n", "\n")
    sheets = list(re.finditer(r'(?m)^[ \t]*<link rel="stylesheet"[^>\n]*>\s*$', text))
    if not sheets or "vendor/css/bundle.min.css" not in text or 'id="loader-fade"' not in text:
        return None, "șablon diferit de designul 2022"
    if any(UNSUPPORTED.search(raw_tag) for tag, _, raw_tag, _ in Tags(text).items if tag not in {"script", "link", "style"}):
        return None, "folosește componente speciale din șablon"
    expected = len(re.findall(r'class="article-card-new"', text))
    if expected:
        rewritten, count = CARD.subn(rewrite_card, text)
        if expected != count:
            return None, f"carduri într-un format diferit ({count}/{expected})"
        text = OLD_CARD_CSS.sub("", rewritten)
    text, head_changes = re.subn(
        r'(?ms)^[ \t]*<!-- Bundle -->.*?^[ \t]*<link rel="stylesheet"[^>\n]*booksSection\.css"[^>]*>[ \t]*\n',
        lambda _: head, text, count=1)
    if not head_changes:
        return None, "secțiune CSS necunoscută"
    script_pattern = r'(?ms)^[ \t]*<!-- JavaScript -->.*?^[ \t]*<script>\s*\$\.sidebarMenu.*?</script>[ \t]*\n'
    text, script_changes = re.subn(script_pattern, "", text, count=1)
    if not script_changes:
        return None, "secțiune JS necunoscută"
    text = re.sub(r'(?ms)^[ \t]*<section class="text-center home-banner pt-md-0 d-none" id="home">.*?^[ \t]*</section>[ \t]*\n', "", text)
    text = defer_signup_forms(text, "\n")
    text, warnings = rewrite_images(text, output, site, lang, list(FLAGS.finditer(text)))
    result = text.replace("\n", line_end)
    for pattern, originals, label in ((FLAGS, original_flags, "FLAGS"), (JSON_LD, original_json_ld, "JSON-LD")):
        if len(pattern.findall(result)) != len(originals):
            raise ValueError(f"numărul de blocuri {label} a fost modificat")
        original_blocks = iter(originals)
        result = pattern.sub(lambda _: next(original_blocks), result)
    return bom + result.encode("utf-8"), warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(str(WORK_ROOT / 'fisiere_gata')))
    parser.add_argument("--input", type=Path, default=Path(str(WORK_ROOT / 'fisiere_html')))
    parser.add_argument("--site", type=Path, default=SITE)
    parser.add_argument("--lang", choices=("ro", "en"), default=os.environ.get("DESIGN_2026_LANG", "ro"))
    args = parser.parse_args()
    try:
        if os.environ.get("DESIGN_2026_LANG") and not args.input.is_dir():
            raise ValueError(f"Dosarul de intrare lipsește: {args.input}")
        if not args.output.is_dir():
            raise ValueError(f"Dosarul de ieșire lipsește: {args.output}")
        loader = (SCRIPT_DIR / "design-2026-assets" / "loader.html.txt").read_text(encoding="utf-8")
        if 'id="design-2026-loader-css"' not in loader:
            raise ValueError("Copiază loader.html.txt actualizat în design-2026-assets.")
        install_assets(args.output)
    except (OSError, ValueError) as error:
        print(f"EROARE - {error}")
        return 1
    pages = sorted(p for p in args.output.iterdir() if p.is_file() and p.suffix.lower() in {".html", ".htm"})
    if os.environ.get("DESIGN_2026_LANG"):
        input_names = {path.name.casefold() for path in args.input.iterdir() if path.is_file() and path.suffix.lower() in {".html", ".htm"}}
        pages = [page for page in pages if page.name.casefold() in input_names]
    if not pages:
        print("EROARE - Dosarul de ieșire nu conține fișiere HTML.")
        return 1
    changed = skipped = errors = 0
    for page in pages:
        try:
            original = page.read_bytes()
            result, info = optimize(original, args.output, args.site, args.lang, loader)
            if result is None:
                print(f"[SKIP] {page.name}: {info}")
                skipped += 1
                continue
            atomic_write(page, result)
            for warning in dict.fromkeys(info):
                print(f"[ATENȚIE] {page.name}: {warning}")
            print(f"[OK] {page.name}: {len(original)} -> {len(result)} bytes")
            changed += 1
        except (OSError, ValueError) as error:
            print(f"EROARE - {page.name}: {error}")
            errors += 1
    print(f"Design 2026: {changed} optimizate, {skipped} păstrate, {errors} erori.")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
