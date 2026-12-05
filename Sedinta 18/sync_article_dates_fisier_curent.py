"""PIPELINE - sincronizeaza datele JSON-LD cu data vizibila, in fisierul curent.

Clona lui sync_article_dates.py, adaptata pentru .bat: lucreaza DOAR pe
C:\\Folder1\\fisiere_gata, adica pe fisierul aflat in lucru, nu pe tot site-ul.

Diferente fata de original:
  - un singur folder de lucru, cel al pipeline-ului;
  - scrie intotdeauna (nu are mod preview - in .bat nu are cine sa confirme);
  - backupul si raportul ies din fisiere_gata, ca sa nu ajunga copiate in site;
  - intoarce cod de iesire 1 daca a dat vreo eroare, ca .bat-ul sa o logheze.

Ruleaza inaintea lui fix_schema_org_fisier_curent.py.
Python 3.10+, doar biblioteca standard.
"""

from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import csv
import datetime as dt
import html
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
# Folderul in care lucreaza .bat-ul. Toate scripturile din lant scriu aici.
WORK_FOLDER = str(WORK_ROOT / 'fisiere_gata')

# Unde se copiaza originalele inainte de scriere. Deliberat IN AFARA lui
# fisiere_gata, ca sa nu ajunga in Principal 2022 odata cu fisierele bune.
# Gol = fara backup.
BACKUP_ROOT = str(WORK_ROOT / '_backup_pipeline')

# Unde se scrie raportul CSV. Tot in afara lui fisiere_gata.
REPORT_FOLDER = str(WORK_ROOT / '_rapoarte')
# =========================================================================

MONTHS = {name: i for i, names in enumerate([
    ('ianuarie', 'january'), ('februarie', 'february'), ('martie', 'march'),
    ('aprilie', 'april'), ('mai', 'may'), ('iunie', 'june'), ('iulie', 'july'),
    ('august',), ('septembrie', 'september'), ('octombrie', 'october'),
    ('noiembrie', 'november'), ('decembrie', 'december')], 1) for name in names}
SCRIPTS = re.compile(r'(<script\b[^>]*\btype\s*=\s*[\'"]application/ld\+json[\'"][^>]*>)(.*?)(</script\s*>)', re.I | re.S)
DATES = re.compile(r'("(datePublished|dateModified)"\s*:\s*")([^"\\]*)(")')
OLD_DATE = re.compile(r'datePublished:\s*(\S+)\s*->')


def say(text=''):
    print(text, flush=True)


def transform(source):
    marker = re.search(r'<!--\s*ARTICOL START\s*-->', source, re.I)
    if not marker:
        return source, 'skipped', 'Lipseste markerul ARTICOL START', ''
    opening = re.sub(r'<!--.*?-->', '', source[marker.end():], flags=re.S).lstrip()
    first_tag = re.match(r'<[^>]+>', opening)
    tag = first_tag.group() if first_tag else ''
    if re.search(r'<article\b', tag, re.I):
        return source, 'listing', 'Categorie/index: data nu se deduce din rezumate', ''
    if not re.search(r'\bitemprop\s*=\s*[\'"]articleBody[\'"]', tag, re.I):
        return source, 'skipped', 'Structura de pagina nerecunoscuta', ''

    sections = re.findall(r'<!--\s*STARTDATES\s*-->(.*?)<!--\s*(?:FINNISH|FINISH|END)DATES\s*-->', source[:marker.start()], re.I | re.S)
    if len(sections) != 1:
        raise ValueError('Trebuie sa existe exact o sectiune STARTDATES inaintea articolului')
    visible = html.unescape(re.sub(r'<[^>]*>', ' ', sections[0]))
    matches = re.findall(r'\bOn\s+([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b', visible, re.I)
    if len(matches) != 1:
        raise ValueError('Data vizibila lipseste sau este ambigua')
    month, day, year = matches[0]
    if month.casefold() not in MONTHS:
        raise ValueError('Luna necunoscuta: ' + month)
    date = dt.date(int(year), MONTHS[month.casefold()], int(day)).isoformat()
    edits = []
    targets = 0

    def update(match):
        nonlocal targets
        body = match[2]
        data = json.loads(body)
        if not isinstance(data, dict):
            return match[0]
        types = data.get('@type', [])
        if isinstance(types, str):
            types = [types]
        if not any(t in ('Article', 'BlogPosting', 'NewsArticle') for t in types):
            return match[0]
        targets += 1
        fields = list(DATES.finditer(body))
        if len(fields) != 2 or {f[2] for f in fields} != {'datePublished', 'dateModified'}:
            raise ValueError('JSON-LD: lipsesc datele sau sunt imbricate/duplicate')
        if not all(isinstance(data.get(key), str) for key in ('datePublished', 'dateModified')):
            raise ValueError('Datele nu sunt proprietati directe ale articolului JSON-LD')
        for key in ('datePublished', 'dateModified'):
            if data[key] != date:
                edits.append(f'{key}: {data[key]} -> {date}')
        replacement = DATES.sub(lambda m: m[1] + date + m[4], body)
        json.loads(replacement)
        return match[1] + replacement + match[3]

    result = SCRIPTS.sub(update, source)
    if not targets:
        raise ValueError('Nu exista un obiect JSON-LD Article/BlogPosting simplu')
    return result, 'changed' if result != source else 'unchanged', '; '.join(edits), date


def main():
    root = Path(WORK_FOLDER)
    now = dt.datetime.now()
    stamp = now.strftime('%Y%m%d-%H%M%S-%f')
    folder_stamp = now.strftime('%Y-%m-%d_%H-%M-%S')

    say('=' * 70)
    say('SINCRONIZARE DATE JSON-LD - fisierul in lucru')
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
            result, status, detail, date = transform(source)
            if status == 'changed':
                if backup_folder is not None:
                    backup_folder.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, backup_folder / path.name)
                temporary = path.with_name(path.name + '.' + stamp + '.tmp')
                try:
                    temporary.write_bytes(result.encode('utf-8', errors='surrogateescape'))
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
                old = OLD_DATE.search(detail)
                say(f'  [{index}/{len(files)}] SCRIS   {path.name:<52} ' +
                    (f'{old[1]} -> {date}' if old else date))
            else:
                say(f'  [{index}/{len(files)}] {status.upper():<7} {path.name:<52} {detail[:40]}')
            rows.append((str(path), status, date, detail))
        except json.JSONDecodeError as exc:
            # JSON-ul vechi e stricat (ghilimele neescapate in headline etc.).
            # Nu e o eroare a pipeline-ului: scriptul urmator, cel de schema,
            # reconstruieste blocul din zero si il repara. Doar raportam.
            rows.append((str(path), 'json-stricat', '', str(exc)))
            say(f'  [{index}/{len(files)}] JSON STRICAT {path.name:<48} {exc}')
            say(f'           -> se repara la pasul urmator (schema)')
        except Exception as exc:
            failures += 1
            rows.append((str(path), 'error', '', str(exc)))
            say(f'  [{index}/{len(files)}] EROARE  {path.name:<52} {exc}')

    if REPORT_FOLDER:
        report = Path(REPORT_FOLDER) / f'date-{folder_stamp}.csv'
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
