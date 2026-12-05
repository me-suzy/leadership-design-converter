"""PIPELINE - rescrie Schema.org (Article curat, fara Product), fisierul curent.

Clona lui fix_schema_org.py, adaptata pentru .bat: lucreaza DOAR pe
C:\\Folder1\\fisiere_gata, adica pe fisierul aflat in lucru, nu pe tot site-ul.

Diferente fata de original:
  - un singur folder de lucru, cel al pipeline-ului;
  - limba se ia din <html lang="..."> al fiecarui fisier, deci acelasi script
    merge si in .bat-ul romanesc, si in cel englezesc;
  - scrie intotdeauna (nu are mod preview);
  - backupul si raportul ies din fisiere_gata;
  - intoarce cod de iesire 1 daca a dat vreo eroare;
  - scoate caseta Facebook Fan Page (iframe likebox), oricum ar fi ajuns in fisier.

Ruleaza dupa sync_article_dates_fisier_curent.py, ultimul din lant.
Python 3.10+, doar biblioteca standard.
"""

from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import csv
import datetime as dt
import html as htmllib
import json
from pathlib import Path
import re
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# ============================== CONFIGURARE ==============================
WORK_FOLDER = str(WORK_ROOT / 'fisiere_gata')
BACKUP_ROOT = str(WORK_ROOT / '_backup_pipeline')
REPORT_FOLDER = str(WORK_ROOT / '_rapoarte')

# Limba dupa <html lang>. Daca lipseste, se foloseste prima din lista.
LANGUAGES = {'ro': 'ro-RO', 'en': 'en-US'}
DEFAULT_LANGUAGE = 'ro-RO'

AUTHOR_NAME = 'Neculai Fantanaru'
AUTHOR_URL = 'https://neculaifantanaru.com/despre.html'
AUTHOR_URL_EN = 'https://neculaifantanaru.com/en/about.html'
PUBLISHER_NAME = 'Neculai Fantanaru'
PUBLISHER_URL = 'https://neculaifantanaru.com/'
PUBLISHER_LOGO = 'https://neculaifantanaru.com/creative-studio/img/logo2.png'

STRIP_SITE_FROM_HEADLINE = True
# =========================================================================

START = re.compile(r'<!--\s*Schema\s+Org\s+Start\s*-->', re.I)
FINAL = re.compile(r'<!--\s*Schema\s+Org\s+(?:Final|End|Finish)\s*-->', re.I)
SCRIPT = re.compile(r'<script\b[^>]*\btype\s*=\s*[\'"]application/ld\+json[\'"][^>]*>(.*?)</script\s*>', re.I | re.S)
ARTICLE_TYPES = ('Article', 'BlogPosting', 'NewsArticle')
CANONICAL = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', re.I)
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.I | re.S)
METADESC = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', re.I)
IMAGESRC = re.compile(r'<link[^>]+rel=["\']image_src["\'][^>]*href=["\']([^"\']+)', re.I)
METADATE = re.compile(r'itemprop=["\']datePublished["\'][^>]*content=["\']([^"\']+)', re.I)
HTMLLANG = re.compile(r'<html[^>]*\blang=["\']([^"\']+)', re.I)
ISO_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
BRAND_SUFFIX = re.compile(r'\s*\|\s*' + re.escape(PUBLISHER_NAME) + r'\s*$', re.I)
STARTDATES = re.compile(r'<!--\s*STARTDATES\s*-->(.*?)<!--\s*(?:FINNISH|FINISH|END)DATES\s*-->', re.I | re.S)
VISIBLE_DATE = re.compile(r'\bOn\s+([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b', re.I)
MONTHS = {name: i for i, names in enumerate([
    ('ianuarie', 'january'), ('februarie', 'february'), ('martie', 'march'),
    ('aprilie', 'april'), ('mai', 'may'), ('iunie', 'june'), ('iulie', 'july'),
    ('august',), ('septembrie', 'september'), ('octombrie', 'october'),
    ('noiembrie', 'november'), ('decembrie', 'december')], 1) for name in names}


def say(text=''):
    print(text, flush=True)


def language_of(source):
    found = HTMLLANG.search(source)
    if found:
        code = found[1].strip().lower().split('-')[0]
        if code in LANGUAGES:
            return LANGUAGES[code]
    canonical = CANONICAL.search(source)
    if canonical and '/en/' in canonical[1]:
        return LANGUAGES.get('en', DEFAULT_LANGUAGE)
    return DEFAULT_LANGUAGE


def visible_date(source):
    sections = STARTDATES.findall(source)
    if len(sections) != 1:
        return ''
    text = htmllib.unescape(re.sub(r'<[^>]*>', ' ', sections[0]))
    found = VISIBLE_DATE.findall(text)
    if len(found) != 1:
        return ''
    month, day, year = found[0]
    if month.casefold() not in MONTHS:
        return ''
    try:
        return dt.date(int(year), MONTHS[month.casefold()], int(day)).isoformat()
    except ValueError:
        return ''


def is_listing(source):
    """Pagina de categorie/index: dupa ARTICOL START incepe o lista de <article>.

    Acolo nu exista un articol si o data de publicare, deci tipul corect e
    CollectionPage, nu Article. Acelasi test ca in sincronizarea datelor.
    """
    marker = re.search(r'<!--\s*ARTICOL START\s*-->', source, re.I)
    if not marker:
        return False
    opening = re.sub(r'<!--.*?-->', '', source[marker.end():], flags=re.S).lstrip()
    tag = re.match(r'<[^>]+>', opening)
    return bool(tag and re.search(r'<article\b', tag.group(), re.I))


def clean_url(value):
    value = (value or '').strip()
    value = re.sub(r'^(?:href|src)\s*=\s*', '', value, flags=re.I).strip()
    value = value.strip('"\'').strip()
    value = re.split(r'["\']', value)[0].strip()
    return value if value.lower().startswith(('http://', 'https://', '//')) else ''


def loose_field(block, key):
    pattern = re.compile(r'^\s*"' + re.escape(key) + r'"\s*:\s*"(.*)"\s*,?\s*$', re.M)
    match = pattern.search(block)
    return match[1].strip() if match else ''


def read_article(zone):
    blocks = SCRIPT.findall(zone)
    raw_article = ''
    for block in blocks:
        try:
            data = json.loads(block)
        except Exception:
            if '"@type"' in block and any(t in block for t in ARTICLE_TYPES):
                raw_article = raw_article or block
            continue
        if not isinstance(data, dict):
            continue
        types = data.get('@type', [])
        types = [types] if isinstance(types, str) else types
        if not any(t in ARTICLE_TYPES for t in types):
            continue
        entity = data.get('mainEntityOfPage') or {}
        url = entity.get('@id') if isinstance(entity, dict) else ''
        image = data.get('image')
        if isinstance(image, dict):
            image = image.get('url', '')
        elif isinstance(image, list):
            image = image[0] if image else ''
        return {
            'url': url or data.get('url', ''),
            'headline': data.get('headline', ''),
            'description': data.get('description', ''),
            'image': image or '',
            'datePublished': data.get('datePublished', ''),
            'dateModified': data.get('dateModified', ''),
        }, 'json'
    if not raw_article:
        return None, ''
    return {
        'url': loose_field(raw_article, '@id') or loose_field(raw_article, 'url'),
        'headline': loose_field(raw_article, 'headline'),
        'description': loose_field(raw_article, 'description'),
        'image': loose_field(raw_article, 'image'),
        'datePublished': loose_field(raw_article, 'datePublished'),
        'dateModified': loose_field(raw_article, 'dateModified'),
    }, 'reparat'


def collect(zone, source):
    found, origin = read_article(zone)
    found = found or {}
    notes = ['JSON stricat, recuperat din text'] if origin == 'reparat' else []

    canonical = (CANONICAL.search(source) or [None, ''])[1]
    title = htmllib.unescape(' '.join((TITLE.search(source) or [None, ''])[1].split()))
    metadesc = htmllib.unescape((METADESC.search(source) or [None, ''])[1])
    image_src = (IMAGESRC.search(source) or [None, ''])[1]
    meta_date = (METADATE.search(source) or [None, ''])[1]

    date = visible_date(source) or meta_date or found.get('datePublished', '')
    if date and date != found.get('datePublished') and origin:
        notes.append('data corectata din pagina')
    image = clean_url(found.get('image')) or clean_url(image_src)
    if found.get('image') and clean_url(found.get('image')) != found.get('image').strip():
        notes.append('URL imagine curatat')

    fields = {
        'url': canonical or found.get('url', ''),
        'headline': found.get('headline') or title,
        'description': found.get('description') or metadesc,
        'image': image,
        'datePublished': date,
        'dateModified': date,
    }
    if not found.get('headline') and title:
        notes.append('headline din <title>')
    if not found.get('description') and metadesc:
        notes.append('descriere din meta')
    return fields, notes


def build(fields, language, listing=False):
    """Article pentru articole, CollectionPage pentru paginile de categorie."""
    title = htmllib.unescape(fields['headline']).strip()
    if STRIP_SITE_FROM_HEADLINE:
        title = BRAND_SUFFIX.sub('', title).strip()
    publisher = {
        '@type': 'Organization',
        'name': PUBLISHER_NAME,
        'url': PUBLISHER_URL,
        'logo': {'@type': 'ImageObject', 'url': PUBLISHER_LOGO},
    }
    if listing:
        # O categorie nu are autor si nici data de publicare; are un nume.
        entity = {
            '@context': 'https://schema.org',
            '@type': 'CollectionPage',
            'mainEntityOfPage': {'@type': 'WebPage', '@id': fields['url']},
            'url': fields['url'],
            'name': title,
            'description': htmllib.unescape(fields['description']).strip(),
            'image': fields['image'],
            'inLanguage': language,
            'isAccessibleForFree': True,
            'publisher': publisher,
        }
    else:
        entity = {
            '@context': 'https://schema.org',
            '@type': 'Article',
            'mainEntityOfPage': {'@type': 'WebPage', '@id': fields['url']},
            'url': fields['url'],
            'headline': title,
            'description': htmllib.unescape(fields['description']).strip(),
            'image': fields['image'],
            'inLanguage': language,
            'isAccessibleForFree': True,
            'datePublished': fields['datePublished'],
            'dateModified': fields['dateModified'] or fields['datePublished'],
            'author': {'@type': 'Person', 'name': AUTHOR_NAME, 'url': AUTHOR_URL_EN if language.lower().startswith('en') else AUTHOR_URL},
            'publisher': publisher,
        }
    body = json.dumps(entity, ensure_ascii=False, indent=2)
    json.loads(body)
    return '<script type="application/ld+json">\n' + body + '\n</script>'


ATRIBUTE_AI = re.compile(r'\b(?:jsname|jsaction|jscontroller|jsuid|jsmodel|jslog|jsdata|data-ved)\s*=\s*["\']', re.I)
TAG_AI = re.compile(r'<(/?)(span|strong)\b([^>]*)>', re.I)


def _text_vizibil(t):
    i = t.lower().find('<body')
    t = t[i:] if i != -1 else t
    return ' '.join(htmllib.unescape(re.sub(r'<[^>]+>', '', t)).split())


def curata_taguri_ai(source):
    """Scoate tag-urile <span>/<strong> lipite din Google/Gemini/ChatGPT (jsname, jsaction,
    jscontroller, jsuid...) si PASTREAZA textul din interior. Intoarce (text_nou, nr_tag_uri)."""
    if not ATRIBUTE_AI.search(source):
        return source, 0
    out, poz, scoase = [], 0, 0
    stive = {'span': [], 'strong': []}
    for m in TAG_AI.finditer(source):
        out.append(source[poz:m.start()])
        poz = m.end()
        inchidere, nume, atr = m.group(1), m.group(2).lower(), m.group(3)
        if not inchidere:
            if atr.rstrip().endswith('/'):
                out.append(m.group(0))
                continue
            sterge = bool(ATRIBUTE_AI.search(atr))
            stive[nume].append(sterge)
            if sterge:
                scoase += 1
            else:
                out.append(m.group(0))
        else:
            if stive[nume] and stive[nume].pop():
                continue
            out.append(m.group(0))
    out.append(source[poz:])
    nou = ''.join(out)
    if _text_vizibil(nou) != _text_vizibil(source):
        return source, 0          # nu riscam sa stricam textul
    return nou, scoase


# Caseta "Facebook Fan Page" (iframe likebox) din coloana dreapta: incarca greu si nu ajuta.
# 1) blocul dintre comentariile FACEBOOK FAN PAGE, cu tot ce e intre ele (design nou si vechi);
# 2) plasa de siguranta: un iframe likebox/page ramas fara comentarii, cu <p> sau
#    <div align="center"> gol din jurul lui. Iconitele si meta-urile icon-facebook raman.
FB_BLOC = re.compile(r'[ \t]*<!-+\s*FACEBOOK FAN PAGE\s*-+>.*?<!-+/\s*FACEBOOK FAN PAGE\s*-+>[ \t]*(?:\r?\n)?', re.I | re.S)
FB_IFRAME = re.compile(r'[ \t]*(?:<p>\s*)?<iframe\b[^>]*facebook\.com/plugins/(?:likebox|page)\.php[^>]*>\s*</iframe\s*>(?:\s*</p>)?[ \t]*(?:\r?\n)?', re.I)
FB_DIV_GOL = re.compile(r'<div id="spatiu_dreapta">\s*<div align="center">\s*</div>\s*</div>[ \t]*(?:\r?\n)?', re.I)


def sterge_facebook(source):
    """Scoate caseta Facebook Fan Page. Intoarce (text_nou, nr_blocuri_scoase)."""
    nou, n = FB_BLOC.subn('', source)
    nou, n2 = FB_IFRAME.subn('', nou)
    if n2:
        nou = FB_DIV_GOL.sub('', nou)
    return nou, n + n2


def transform(source):
    if len(START.findall(source)) != 1 or len(FINAL.findall(source)) != 1:
        return source, 'skipped', 'Lipsesc markerele Schema Org Start/Final', ''
    begin, end = START.search(source), FINAL.search(source)
    if begin.end() > end.start():
        return source, 'skipped', 'Markerele Schema Org sunt in ordine inversa', ''

    zone = source[begin.end():end.start()]
    fields, notes = collect(zone, source)
    if fields is None:
        return source, 'manual', 'Nu s-a gasit niciun bloc Article', ''
    listing = is_listing(source)
    required = ('url', 'headline', 'image') if listing else ('url', 'headline', 'image', 'datePublished')
    missing = [k for k in required if not fields.get(k)]
    if missing:
        return source, 'manual', 'Lipsesc: ' + ', '.join(missing), ''
    if not listing:
        if not ISO_DATE.match(fields['datePublished']):
            return source, 'manual', 'Data nu e AAAA-LL-ZZ: ' + fields['datePublished'], ''
        if fields['datePublished'] > dt.date.today().isoformat():
            return source, 'manual', 'Data de publicare in viitor: ' + fields['datePublished'], ''

    products = sum(1 for b in SCRIPT.findall(zone) if '"Product"' in b.replace(' ', ''))
    block = build(fields, language_of(source), listing)
    if listing:
        notes.insert(0, 'categorie -> CollectionPage')
    result = source[:begin.end()] + '\n\n' + block + '\n\n' + source[end.start():]
    if result == source:
        return source, 'unchanged', '', fields['datePublished']
    if products:
        notes.insert(0, 'Product eliminat')
    return result, 'changed', '; '.join(notes) or 'Article rescris', fields['datePublished']


def main():
    root = Path(WORK_FOLDER)
    now = dt.datetime.now()
    stamp = now.strftime('%Y%m%d-%H%M%S-%f')
    folder_stamp = now.strftime('%Y-%m-%d_%H-%M-%S')

    say('=' * 70)
    say('SCHEMA.ORG - Article curat, fara Product - fisierul in lucru')
    say('Folder: ' + str(root))
    say('=' * 70)

    if not root.is_dir():
        say('EROARE: folderul de lucru nu exista.')
        return 1

    files = sorted(p for p in root.iterdir()
                   if p.is_file() and p.suffix.lower() in ('.html', '.htm'))
    if not files:
        say('Niciun fisier HTML in folderul de lucru. Nimic de facut.')
        return 0

    backup_folder = Path(BACKUP_ROOT) / folder_stamp if BACKUP_ROOT else None
    rows, failures = [], 0
    for index, path in enumerate(files, 1):
        try:
            original = path.read_bytes()
            source = original.decode('utf-8', errors='surrogateescape')
            curat, n_ai = curata_taguri_ai(source)
            if n_ai:
                say(f'  [{index}/{len(files)}] TAG-URI AI SCOASE din {path.name}: {n_ai} <span>/<strong> cu jsname/jscontroller (textul pastrat)')
            elif ATRIBUTE_AI.search(source):
                say(f'EROARE - {path.name}: are tag-uri copiate din Google/Gemini/ChatGPT (jsname, jscontroller...) care nu au putut fi scoase automat - sterge-le manual, pastreaza textul')
            curat, n_fb = sterge_facebook(curat)
            if n_fb:
                say(f'  [{index}/{len(files)}] FACEBOOK SCOS din {path.name}: {n_fb} caseta/casete Fan Page')
            if re.search(r'facebook\.com/plugins/(?:likebox|page)\.php', curat, re.I):
                say(f'EROARE - {path.name}: inca are caseta Facebook (iframe likebox) intr-o forma necunoscuta - sterge-o manual')
            result, status, detail, date = transform(curat)
            extra = [s for s in (f'tag-uri AI scoase: {n_ai}' if n_ai else '',
                                 f'Facebook scos: {n_fb}' if n_fb else '') if s]
            if extra:
                if status != 'changed':
                    result, status = curat, 'changed'
                    detail = '; '.join(extra) + (f' ({detail})' if detail else '')
                else:
                    detail = '; '.join(extra) + '; ' + detail
            if status == 'changed':
                if backup_folder is not None:
                    backup_folder.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, backup_folder / (path.stem + '.schema' + path.suffix))
                temporary = path.with_name(path.name + '.' + stamp + '.tmp')
                try:
                    temporary.write_bytes(result.encode('utf-8', errors='surrogateescape'))
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
                say(f'  [{index}/{len(files)}] SCRIS   {path.name:<52} {language_of(source)}  {detail[:45]}')
            else:
                say(f'  [{index}/{len(files)}] {status.upper():<7} {path.name:<52} {detail[:45]}')
            rows.append((str(path), status, date, detail))
        except Exception as exc:
            failures += 1
            rows.append((str(path), 'error', '', str(exc)))
            say(f'  [{index}/{len(files)}] EROARE  {path.name:<52} {exc}')

    if REPORT_FOLDER:
        report = Path(REPORT_FOLDER) / f'schema-{folder_stamp}.csv'
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open('w', encoding='utf-8-sig', newline='') as output:
            writer = csv.writer(output)
            writer.writerow(('file', 'status', 'date', 'details'))
            writer.writerows(rows)
        say('Raport: ' + str(report))
    if backup_folder is not None and backup_folder.exists():
        say('Backup: ' + str(backup_folder))
    say('=' * 70)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
