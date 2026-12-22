"""VERIFICARE - controleaza ce a iesit in fisiere_gata, inainte de copiere.

Nu modifica nimic. Ruleaza-l dupa .bat si inainte sa duci fisierele in
Principal 2022, ca sa prinzi din timp lucrurile care nu se vad cu ochiul liber.

Ce verifica, fisier cu fisier:
  1. imaginea (image_src, og:image, <img> din pagina, image din JSON-LD)
     trimite la articolul CURENT, nu la altul - asta a fost problema de la
     continuitatea-dintre-a-sti-si-a-simti.html, care primise imaginea
     articolului zbuciumul-sufletelor-tenace-III;
  2. canonical corespunde numelui fisierului;
  3. exista exact un bloc JSON-LD, valid, fara Product;
  4. data din JSON-LD e aceeasi cu data afisata in pagina;
  5. nu au ramas sectiuni de imagine duplicate.

Python 3.10+, doar biblioteca standard.
"""
import csv
import datetime as dt
import html as htmllib
import json
from pathlib import Path
import re
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# ============================== CONFIGURARE ==============================
WORK_FOLDER = r'C:\Folder1\fisiere_gata'
REPORT_FOLDER = r'C:\Folder1\_rapoarte'

# Afiseaza si fisierele fara probleme. False = doar cele cu probleme.
ARATA_SI_CE_E_BUN = False
# =========================================================================

IMAGESRC = re.compile(r'<link[^>]+rel=["\']image_src["\'][^>]*href=["\']([^"\']+)', re.I)
OGIMAGE = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)', re.I)
CANONICAL = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', re.I)
BODYIMG = re.compile(r'<img[^>]*\bsrc=["\']([^"\']*_image\.(?:jpg|jpeg|webp|png))["\']', re.I)
SCRIPT = re.compile(r'<script\b[^>]*\btype\s*=\s*[\'"]application/ld\+json[\'"][^>]*>(.*?)</script\s*>', re.I | re.S)
STARTDATES = re.compile(r'<!--\s*STARTDATES\s*-->(.*?)<!--\s*(?:FINNISH|FINISH|END)DATES\s*-->', re.I | re.S)
VISIBLE_DATE = re.compile(r'\bOn\s+([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b', re.I)
MONTHS = {name: i for i, names in enumerate([
    ('ianuarie', 'january'), ('februarie', 'february'), ('martie', 'march'),
    ('aprilie', 'april'), ('mai', 'may'), ('iunie', 'june'), ('iulie', 'july'),
    ('august',), ('septembrie', 'september'), ('octombrie', 'october'),
    ('noiembrie', 'november'), ('decembrie', 'december')], 1) for name in names}


def say(text=''):
    print(text, flush=True)


def slug_of(url):
    """Numele articolului dintr-un URL de imagine: .../images/<slug>_image.jpg"""
    base = url.rsplit('/', 1)[-1]
    return re.sub(r'_image\.(?:jpg|jpeg|webp|png)$', '', base, flags=re.I)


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


def verifica(path, source):
    stem = path.stem
    probleme = []

    # 1. imaginile trimit la articolul curent
    gasite = []
    for eticheta, rx in (('image_src', IMAGESRC), ('og:image', OGIMAGE)):
        m = rx.search(source)
        if m:
            gasite.append((eticheta, m[1]))
    for url in BODYIMG.findall(source):
        gasite.append(('<img>', url))
    for eticheta, url in gasite:
        found_slug = slug_of(url)
        if found_slug and found_slug != stem:
            probleme.append(f'{eticheta} trimite la "{found_slug}" in loc de "{stem}"')

    # 2. canonical corespunde numelui fisierului
    canonical = CANONICAL.search(source)
    if not canonical:
        probleme.append('lipseste canonical')
    elif not canonical[1].rstrip('/').endswith('/' + path.name):
        probleme.append(f'canonical nu corespunde: {canonical[1].rsplit("/", 1)[-1]}')

    # 3. JSON-LD: exact un bloc, valid, fara Product
    blocks = SCRIPT.findall(source)
    if len(blocks) != 1:
        probleme.append(f'{len(blocks)} blocuri JSON-LD in loc de 1')
    data = None
    for b in blocks:
        try:
            parsed = json.loads(b)
        except Exception as exc:
            probleme.append(f'JSON-LD invalid: {exc}')
            continue
        if isinstance(parsed, dict):
            if parsed.get('@type') == 'Product':
                probleme.append('a ramas un bloc Product')
            elif data is None:
                data = parsed
    for interzis in ('gtin8', 'sku', 'aggregateRating', 'priceValidUntil'):
        if interzis in source:
            probleme.append(f'a ramas "{interzis}" in pagina')

    # 4. data din JSON-LD = data afisata
    if data and data.get('@type') != 'CollectionPage':
        vizibil = visible_date(source)
        in_json = data.get('datePublished', '')
        if vizibil and in_json and vizibil != in_json:
            probleme.append(f'data: pagina arata {vizibil}, JSON-LD are {in_json}')
        if data.get('image') and slug_of(data['image']) != stem:
            probleme.append(f'image din JSON-LD trimite la "{slug_of(data["image"])}"')

    # 5. sectiuni de imagine duplicate
    n = len(re.findall(r'feature-img-wrap', source))
    if n > 1:
        probleme.append(f'{n} sectiuni feature-img-wrap (duplicate)')

    tip = data.get('@type', '?') if data else '?'
    return probleme, tip


def main():
    root = Path(WORK_FOLDER)
    if not root.is_dir():
        say('EROARE: folderul de lucru nu exista: ' + str(root))
        return 1

    files = sorted(p for p in root.iterdir()
                   if p.is_file() and p.suffix.lower() in ('.html', '.htm'))
    say('=' * 78)
    say('VERIFICARE fisiere_gata - nu se modifica nimic')
    say(f'Folder: {root}   ({len(files)} fisiere)')
    say('=' * 78)
    if not files:
        say('Niciun fisier HTML. Nimic de verificat.')
        return 0

    rows, cu_probleme = [], 0
    for path in files:
        try:
            source = path.read_text('utf-8', errors='surrogateescape')
        except OSError as exc:
            say(f'  NU POT CITI  {path.name}: {exc}')
            rows.append((path.name, 'necitit', str(exc)))
            cu_probleme += 1
            continue
        probleme, tip = verifica(path, source)
        if probleme:
            cu_probleme += 1
            say(f'  PROBLEMA  {path.name}')
            for p in probleme:
                say(f'              - {p}')
            rows.append((path.name, tip, ' | '.join(probleme)))
        else:
            if ARATA_SI_CE_E_BUN:
                say(f'  ok        {path.name:<58} {tip}')
            rows.append((path.name, tip, ''))

    say('')
    say('=' * 78)
    say(f'Verificate: {len(files)}   Curate: {len(files) - cu_probleme}   Cu probleme: {cu_probleme}')
    if REPORT_FOLDER:
        report = Path(REPORT_FOLDER) / f'verificare-{dt.datetime.now():%Y-%m-%d_%H-%M-%S}.csv'
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open('w', encoding='utf-8-sig', newline='') as output:
            writer = csv.writer(output)
            writer.writerow(('fisier', 'tip', 'probleme'))
            writer.writerows(rows)
        say('Raport: ' + str(report))
    if cu_probleme:
        say('NU copia in Principal 2022 pana nu rezolvi fisierele de mai sus.')
    else:
        say('Totul e curat. Poti copia in Principal 2022.')
    say('=' * 78)
    return 0


if __name__ == '__main__':
    sys.exit(main())
