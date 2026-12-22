"""Repara blocul Schema.org din articole: pastreaza Article, elimina Product.

Site-ul are articole, nu produse. Blocul Product declara pret 0, gtin8 invalid,
SKU identic pe toate paginile si recenzii scrise de proprietar despre el insusi -
markup pe care Google il respinge. Scriptul rescrie zona dintre
<!-- Schema Org Start --> si <!-- Schema Org Final --> cu un singur bloc Article
curat, dupa modelul din Schema_Org_Start_corecta.json.

Valorile se iau din blocul Article existent. Daca acel bloc are JSON stricat,
se extrag tolerant linie cu linie; daca nici asa nu merge, din <title>,
<link rel="canonical">, <meta name="description"> si <link rel="image_src">.
Daca lipsesc date esentiale, fisierul ramane neatins si apare ca 'manual'.

Ruleaza direct din PyScripter (F9). Python 3.10+, doar biblioteca standard.
"""
import argparse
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
# False = doar raport, niciun fisier atins. True = scrie efectiv.
APPLY = False

# Folderele procesate si limba fiecaruia (ajunge in "inLanguage").
FOLDERS = [
    (r'E:\Carte\BB\17 - Site Leadership\Principal 2022\ro', 'ro-RO'),
    (r'E:\Carte\BB\17 - Site Leadership\Principal 2022\en', 'en-US'),
]

# Date constante, identice pe tot site-ul.
AUTHOR_NAME = 'Neculai Fantanaru'
AUTHOR_URL = 'https://neculaifantanaru.com/despre.html'
PUBLISHER_NAME = 'Neculai Fantanaru'
PUBLISHER_URL = 'https://neculaifantanaru.com/'
PUBLISHER_LOGO = 'https://neculaifantanaru.com/creative-studio/img/logo2.png'

# True = scoate " | Neculai Fantanaru" din headline. Google vrea titlul
# articolului, nu titlul paginii; sufixul de brand nu are ce cauta acolo.
STRIP_SITE_FROM_HEADLINE = True

# True = intra si in subfoldere.
RECURSIVE = False

# True = copiaza originalele intr-un folder cu data, inainte de scriere.
BACKUP = True

# True = afiseaza fiecare fisier pe masura ce e procesat.
VERBOSE = True

# Gol = raportul apare langa acest fisier .py.
REPORT = ''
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
ISO_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
BRAND_SUFFIX = re.compile(r'\s*\|\s*' + re.escape(PUBLISHER_NAME) + r'\s*$', re.I)
STARTDATES = re.compile(r'<!--\s*STARTDATES\s*-->(.*?)<!--\s*(?:FINNISH|FINISH|END)DATES\s*-->', re.I | re.S)
VISIBLE_DATE = re.compile(r'\bOn\s+([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b', re.I)
MONTHS = {name: i for i, names in enumerate([
    ('ianuarie', 'january'), ('februarie', 'february'), ('martie', 'march'),
    ('aprilie', 'april'), ('mai', 'may'), ('iunie', 'june'), ('iulie', 'july'),
    ('august',), ('septembrie', 'september'), ('octombrie', 'october'),
    ('noiembrie', 'november'), ('decembrie', 'december')], 1) for name in names}


def visible_date(source):
    """Data afisata cititorului, in zona STARTDATES. Sursa cea mai de incredere."""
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


def clean_url(value):
    """Curata valori de tipul  href="https://...  ramase din copy-paste."""
    value = (value or '').strip()
    value = re.sub(r'^(?:href|src)\s*=\s*', '', value, flags=re.I).strip()
    value = value.strip('"\'').strip()
    value = re.split(r'["\']', value)[0].strip()
    return value if value.lower().startswith(('http://', 'https://', '//')) else ''


def script_folder():
    try:
        return Path(__file__).resolve().parent
    except NameError:
        return Path.cwd()


def say(text=''):
    print(text, flush=True)


def loose_field(block, key):
    """Citeste "key": "valoare" chiar daca valoarea contine ghilimele neescapate.

    Schema are o cheie pe linie, deci luam tot intre primul si ultimul ghilimel
    de pe linie. Asa recuperam headline-uri de tipul: Fenomenul "Zoom-Out" si...
    """
    pattern = re.compile(r'^\s*"' + re.escape(key) + r'"\s*:\s*"(.*)"\s*,?\s*$', re.M)
    match = pattern.search(block)
    return match[1].strip() if match else ''


def read_article(zone, source):
    """Returneaza campurile articolului si de unde au fost luate."""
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
    """Alege, camp cu camp, cea mai de incredere sursa disponibila.

    Blocul JSON e ultimul la care apelam pentru data: tocmai el continea
    valorile vechi (2022-02-15) in fisierele pe care sincronizarea le-a sarit.
    """
    found, origin = read_article(zone, source)
    found = found or {}
    notes = [] if origin != 'reparat' else ['JSON stricat, recuperat din text']

    canonical = (CANONICAL.search(source) or [None, ''])[1]
    title = htmllib.unescape(' '.join((TITLE.search(source) or [None, ''])[1].split()))
    metadesc = htmllib.unescape((METADESC.search(source) or [None, ''])[1])
    image_src = (IMAGESRC.search(source) or [None, ''])[1]
    meta_date = (METADATE.search(source) or [None, ''])[1]

    date = visible_date(source) or meta_date or found.get('datePublished', '')
    if date and date != found.get('datePublished') and origin:
        notes.append('data corectata din pagina')

    image = clean_url(found.get('image')) or clean_url(image_src)
    if image and image != (found.get('image') or '').strip():
        if clean_url(found.get('image')) != (found.get('image') or '').strip():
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


def build(fields, language):
    """Construieste blocul Article curat, in ordinea din model."""
    headline = htmllib.unescape(fields['headline']).strip()
    if STRIP_SITE_FROM_HEADLINE:
        headline = BRAND_SUFFIX.sub('', headline).strip()
    article = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        'mainEntityOfPage': {'@type': 'WebPage', '@id': fields['url']},
        'url': fields['url'],
        'headline': headline,
        'description': htmllib.unescape(fields['description']).strip(),
        'image': fields['image'],
        'inLanguage': language,
        'isAccessibleForFree': True,
        'datePublished': fields['datePublished'],
        'dateModified': fields['dateModified'] or fields['datePublished'],
        'author': {'@type': 'Person', 'name': AUTHOR_NAME, 'url': AUTHOR_URL},
        'publisher': {
            '@type': 'Organization',
            'name': PUBLISHER_NAME,
            'url': PUBLISHER_URL,
            'logo': {'@type': 'ImageObject', 'url': PUBLISHER_LOGO},
        },
    }
    body = json.dumps(article, ensure_ascii=False, indent=2)
    json.loads(body)  # plasa de siguranta: nu scriem niciodata JSON stricat
    return '<script type="application/ld+json">\n' + body + '\n</script>'


def transform(source, language):
    starts, finals = START.findall(source), FINAL.findall(source)
    if len(starts) != 1 or len(finals) != 1:
        return source, 'skipped', 'Lipsesc markerele Schema Org Start/Final', ''
    begin, end = START.search(source), FINAL.search(source)
    if begin.end() > end.start():
        return source, 'skipped', 'Markerele Schema Org sunt in ordine inversa', ''

    zone = source[begin.end():end.start()]
    fields, notes = collect(zone, source)
    if fields is None:
        return source, 'manual', 'Nu s-a gasit niciun bloc Article', ''

    missing = [k for k in ('url', 'headline', 'image', 'datePublished') if not fields.get(k)]
    if missing:
        return source, 'manual', 'Lipsesc: ' + ', '.join(missing), ''
    if not ISO_DATE.match(fields['datePublished']):
        return source, 'manual', 'Data nu e AAAA-LL-ZZ: ' + fields['datePublished'], ''
    # O data de publicare in viitor e intotdeauna o greseala, nu o ghicim noi.
    if fields['datePublished'] > dt.date.today().isoformat():
        return source, 'manual', 'Data de publicare in viitor: ' + fields['datePublished'], ''

    products = sum(1 for b in SCRIPT.findall(zone) if '"Product"' in b.replace(' ', ''))
    block = build(fields, language)
    result = source[:begin.end()] + '\n\n' + block + '\n\n' + source[end.start():]
    if result == source:
        return source, 'unchanged', '', fields['datePublished']
    if products:
        notes.insert(0, 'Product eliminat')
    return result, 'changed', '; '.join(notes) or 'Article rescris', fields['datePublished']


def process(root, language, apply, recursive, backup_folder, stamp, verbose):
    files = sorted(p for p in (root.rglob('*') if recursive else root.iterdir())
                   if p.is_file() and p.suffix.lower() in ('.html', '.htm')
                   and not any(part.startswith('_backup_') for part in p.relative_to(root).parts))
    total = len(files)
    say(f'  {total} fisiere HTML, limba {language}')
    rows, done = [], 0
    for index, path in enumerate(files, 1):
        try:
            original = path.read_bytes()
            source = original.decode('utf-8', errors='surrogateescape')
            result, status, detail, date = transform(source, language)
            if status == 'changed' and apply:
                if path.read_bytes() != original:
                    raise ValueError('Fisier modificat in timpul verificarii')
                if backup_folder is not None:
                    destination = backup_folder / path.relative_to(root)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, destination)
                temporary = path.with_name(path.name + '.' + stamp + '.tmp')
                try:
                    temporary.write_bytes(result.encode('utf-8', errors='surrogateescape'))
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
            rows.append((str(path), status, date, detail))
            if status == 'changed':
                done += 1
                if verbose:
                    label = 'SCRIS  ' if apply else 'preview'
                    say(f'  [{index:>4}/{total}] {label} {path.name[:52]:<52} {detail[:40]}')
            elif status == 'manual' and verbose:
                say(f'  [{index:>4}/{total}] MANUAL  {path.name[:52]:<52} {detail[:40]}')
        except Exception as exc:
            rows.append((str(path), 'error', '', str(exc)))
            if verbose:
                say(f'  [{index:>4}/{total}] EROARE  {path.name[:52]:<52} {exc}')
    say(f'  -> {done} fisiere ' + ('scrise' if apply else 'de modificat'))
    return rows


def summary(rows):
    return {s: sum(r[1] == s for r in rows) for s in sorted({r[1] for r in rows})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--recursive', action='store_true')
    parser.add_argument('--no-backup', action='store_true')
    parser.add_argument('--quiet', action='store_true')
    parser.add_argument('--report', type=Path)
    args, _ = parser.parse_known_args()

    apply = args.apply or APPLY
    recursive = args.recursive or RECURSIVE
    backup = BACKUP and not args.no_backup
    verbose = VERBOSE and not args.quiet
    if args.report:
        report = args.report
    elif REPORT:
        report = Path(REPORT)
    else:
        report = script_folder() / 'schema-org-report.csv'

    now = dt.datetime.now()
    stamp = now.strftime('%Y%m%d-%H%M%S-%f')
    folder_stamp = now.strftime('%Y-%m-%d_%H-%M-%S')
    say('=' * 78)
    say('APPLY (scrie fisierele)' if apply else 'PREVIEW (HTML neatins)')
    say('Headline: ' + ('fara sufixul de brand' if STRIP_SITE_FROM_HEADLINE else 'pastrat ca atare'))
    say('Backup:   ' + (f'_backup_{folder_stamp}' if (apply and backup) else
                        'DEZACTIVAT' if apply else 'nu e nevoie, nu se scrie nimic'))
    say('Start:    ' + now.strftime('%Y-%m-%d %H:%M:%S'))
    say('=' * 78)

    rows, backups = [], []
    for folder, language in FOLDERS:
        try:
            root = Path(folder).resolve(strict=True)
        except OSError:
            say(f'LIPSA: {folder} - folderul nu exista, il sar')
            continue
        if not root.is_dir():
            say(f'LIPSA: {root} - nu este folder, il sar')
            continue
        say('')
        say(str(root))
        say('-' * 78)
        backup_folder = root / ('_backup_' + folder_stamp) if (apply and backup) else None
        folder_rows = process(root, language, apply, recursive, backup_folder, stamp, verbose)
        rows.extend(folder_rows)
        if backup_folder is not None and backup_folder.exists():
            backups.append(backup_folder)
        say(f'  {summary(folder_rows)}')

    if not rows:
        say('Niciun fisier procesat.')
        return

    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open('w', encoding='utf-8-sig', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(('file', 'status', 'date', 'details'))
        writer.writerows(rows)

    say('')
    say('=' * 78)
    say('TOTAL:  ' + str(summary(rows)))
    say('Durata: ' + str(dt.datetime.now() - now).split('.')[0])
    say('Raport: ' + str(report.resolve()))
    for folder_backup in backups:
        say('Backup: ' + str(folder_backup))
    if apply and not backup:
        say('ATENTIE: backup dezactivat, modificarile nu pot fi anulate.')
    if not apply:
        say('Nimic nu a fost modificat. Pune APPLY = True in script si ruleaza din nou.')
    say('=' * 78)


if __name__ == '__main__':
    main()
