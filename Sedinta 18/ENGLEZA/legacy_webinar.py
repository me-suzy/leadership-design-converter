from pathlib import PurePosixPath
from urllib.parse import urlsplit

from bs4 import BeautifulSoup


WEBINAR_STYLE = """<style>
.webinar-content { width: 100%; max-width: 700px; box-sizing: border-box; text-align: left; }
.webinar-intro { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; }
.webinar-cover { flex: 0 1 196px; margin-inline: auto; }
.webinar-summary { flex: 1 1 280px; min-width: 0; text-align: center; }
.webinar-content img { max-width: 100%; height: auto; }
.webinar-cover img, .webinar-gallery img { display: block; margin-inline: auto; }
.webinar-content .webinar-quote { margin: 0.75rem 0; }
.webinar-details { margin-top: 1.25rem; line-height: 1.55; }
.webinar-topics { padding-inline-start: 1.35em; }
.webinar-topics li { margin-bottom: 0.45em; }
.webinar-gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 135px), 1fr)); gap: 1rem; }
.webinar-gallery a { display: block; }
@media (max-width: 600px) {
    .webinar-content { max-width: calc(100vw - 32px); }
    .webinar-gallery { grid-template-columns: repeat(auto-fit, minmax(min(100%, 125px), 1fr)); }
}
</style>"""


def convert_legacy_webinar(article):
    """Convert the restored table-based webinar article to the responsive layout."""
    soup = BeautifulSoup(article, "html.parser")
    title = soup.select_one("h1.den_webinar")
    date = soup.select_one("p.alertHd")
    if title is None or date is None:
        raise ValueError("Webinar: lipsesc titlul sau data din articolul vechi.")

    intro_table = title.find_parent("table")
    cover = intro_table.select_one('a[href] > img[src*="coperta-"]') if intro_table else None
    quote = intro_table.select_one('img[src*="scris-"]') if intro_table else None
    descriptions = date.find_next_sibling("div")
    paragraphs = descriptions.find_all("p") if descriptions else []
    if cover is None or quote is None or len(paragraphs) < 2:
        raise ValueError("Webinar: lipsesc coperta, citatul sau descrierea.")

    for image in soup.select("img[src]"):
        if not image.get("alt"):
            anchor = image.find_parent("a", href=True)
            slug = PurePosixPath(urlsplit(anchor["href"]).path).stem if anchor else ""
            image["alt"] = slug.removeprefix("webinar-").replace("-", " ").capitalize()
    cover["alt"] = title.get_text(strip=True)
    if not quote.get("alt"):
        quote["alt"] = f"Quote from {cover['alt']}"
    title.attrs.pop("align", None)
    cover.parent["class"] = ["webinar-cover"]

    lead, label, *topics = paragraphs
    bullets = []
    for topic in topics:
        for check in topic.select('img[src*="check-simplu"]'):
            check.decompose()
        bullets.append(f"<li>{topic.decode_contents().strip()}</li>")

    gallery = []
    for image in soup.select('table img[src*="coperta-"], table img[src*="coming-soon"]'):
        if image is cover:
            continue
        anchor = image.find_parent("a", href=True)
        if not image.get("alt"):
            image["alt"] = "Coming soon"
        gallery.append(str(anchor or image))

    return f"""
{WEBINAR_STYLE}
<section class="webinar-content">
    <div class="webinar-intro">
        {cover.parent}
        <div class="webinar-summary">
            {title}
            <p class="webinar-quote">{quote}</p>
        </div>
    </div>
    <div class="webinar-details">
        {date}
        {lead}
        {label}
        <ul class="webinar-topics">
            {''.join(bullets)}
        </ul>
    </div>
    <hr>
    <h2 class="text_obisnuit2">Other webinars</h2>
    <div class="webinar-gallery">
        {'\n'.join(gallery)}
    </div>
</section>
"""
