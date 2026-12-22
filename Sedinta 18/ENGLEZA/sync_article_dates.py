"""Sincronizeaza datele JSON-LD cu data vizibila din sectiunea STARTDATES.

Ruleaza direct din PyScripter (F9): modifica blocul CONFIGURARE de mai jos.
Argumentele din linia de comanda, daca exista, au prioritate peste configurare.
Paginile de categorie/index sunt sarite. Python 3.10+, doar biblioteca standard.
"""
import argparse
import csv
import datetime as dt
import html
import json
from pathlib import Path
import re
import shutil
import sys

# Consola Windows (cp1252) nu suporta diacritice; evitam crash-ul la print.
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# ============================== CONFIGURARE ==============================
# Pune True ca sa scrie efectiv modificarile (creeaza backup automat).
# Lasa False ca sa vezi mai intai raportul, fara sa atinga niciun fisier.
APPLY = True

# Folderele procesate, in ordine. Adauga/sterge linii dupa nevoie.
FOLDERS = [
    r'E:\Carte\BB\17 - Site Leadership\Principal 2022\ro',
    r'E:\Carte\BB\17 - Site Leadership\Principal 2022\en',
]

# True = intra si in subfoldere. False = doar fisierele din folderul indicat.
RECURSIVE = False

# True = copiaza fisierul original inainte de scriere, intr-un folder cu data:
#        _backup_2026-10-22_20-45-03  creat in interiorul fiecarui folder procesat.
# False = scrie direct, FARA plasa de siguranta. Nu se mai poate da inapoi.
BACKUP = True

# True = afiseaza fiecare fisier modificat, pe masura ce e procesat.
# False = doar totalurile la final.
VERBOSE = True

# Unde se scrie raportul CSV. Gol = langa acest fisier .py, oriunde l-ai copia.
REPORT = ''
# =========================================================================

MONTHS = {name: i for i, names in enumerate([
    ('ianuarie', 'january'), ('februarie', 'february'), ('martie', 'march'),
    ('aprilie', 'april'), ('mai', 'may'), ('iunie', 'june'), ('iulie', 'july'),
    ('august',), ('septembrie', 'september'), ('octombrie', 'october'),
    ('noiembrie', 'november'), ('decembrie', 'december')], 1) for name in names}
SCRIPTS = re.compile(r'(<script\b[^>]*\btype\s*=\s*[\'"]application/ld\+json[\'"][^>]*>)(.*?)(</script\s*>)', re.I | re.S)
DATES = re.compile(r'("(datePublished|dateModified)"\s*:\s*")([^"\\]*)(")')
OLD_DATE = re.compile(r'datePublished:\s*(\S+)\s*->')


def script_folder():
    """Folderul fisierului .py, ca raportul sa urmeze scriptul oriunde e copiat."""
    try:
        return Path(__file__).resolve().parent
    except NameError:  # cod lipit direct in consola, fara fisier
        return Path.cwd()


def say(text=''):
    """Print care ajunge imediat in consola PyScripter, nu la finalul rularii."""
    print(text, flush=True)


def transform(source):
    marker = re.search(r'<!--\s*ARTICOL START\s*-->', source, re.I)
    if not marker:
        return source, 'skipped', 'Lipsește markerul ARTICOL START', ''
    opening = re.sub(r'<!--.*?-->', '', source[marker.end():], flags=re.S).lstrip()
    first_tag = re.match(r'<[^>]+>', opening)
    tag = first_tag.group() if first_tag else ''
    if re.search(r'<article\b', tag, re.I):
        return source, 'listing', 'Categorie/index: data paginii nu se deduce din rezumate', ''
    if not re.search(r'\bitemprop\s*=\s*[\'"]articleBody[\'"]', tag, re.I):
        return source, 'skipped', 'Structură de pagină nerecunoscută', ''

    sections = re.findall(r'<!--\s*STARTDATES\s*-->(.*?)<!--\s*(?:FINNISH|FINISH|END)DATES\s*-->', source[:marker.start()], re.I | re.S)
    if len(sections) != 1:
        raise ValueError('Trebuie să existe exact o secțiune STARTDATES înaintea articolului')
    visible = html.unescape(re.sub(r'<[^>]*>', ' ', sections[0]))
    matches = re.findall(r'\bOn\s+([^\W\d_]+)\s+(\d{1,2}),?\s+(\d{4})\b', visible, re.I)
    if len(matches) != 1:
        raise ValueError('Data vizibilă lipsește sau este ambiguă')
    month, day, year = matches[0]
    if month.casefold() not in MONTHS:
        raise ValueError('Lună necunoscută: ' + month)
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
        # Refuse nested/duplicate date properties rather than touching another entity.
        if len(fields) != 2 or {f[2] for f in fields} != {'datePublished', 'dateModified'}:
            raise ValueError('JSON-LD: lipsesc datele sau există date imbricate/duplicate; verificare manuală')
        if not all(isinstance(data.get(key), str) for key in ('datePublished', 'dateModified')):
            raise ValueError('Datele nu sunt proprietăți directe ale articolului JSON-LD')
        for key in ('datePublished', 'dateModified'):
            if data[key] != date:
                edits.append(f'{key}: {data[key]} -> {date}')
        replacement = DATES.sub(lambda m: m[1] + date + m[4], body)
        json.loads(replacement)
        return match[1] + replacement + match[3]

    result = SCRIPTS.sub(update, source)
    if not targets:
        raise ValueError('Nu există un obiect JSON-LD Article/BlogPosting simplu; verificare manuală')
    return result, 'changed' if result != source else 'unchanged', '; '.join(edits), date


def process(root, apply, recursive, backup_folder, stamp, verbose):
    """Parcurge un folder, afiseaza progresul si returneaza randurile de raport."""
    files = sorted(p for p in (root.rglob('*') if recursive else root.iterdir())
                   if p.is_file() and p.suffix.lower() in ('.html', '.htm')
                   and not any(part.startswith(('_date_backups_', '_backup_')) for part in p.relative_to(root).parts))
    total = len(files)
    say(f'  {total} fisiere HTML de verificat')
    rows = []
    done = 0
    for index, path in enumerate(files, 1):
        try:
            original = path.read_bytes()
            # Preserve BOM, line endings and all original bytes outside edited ASCII dates.
            source = original.decode('utf-8', errors='surrogateescape')
            result, status, detail, date = transform(source)
            if status == 'changed' and apply:
                if path.read_bytes() != original:
                    raise ValueError('Fișier modificat în timpul verificării')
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
                    old = OLD_DATE.search(detail)
                    change = f'{old[1]} -> {date}' if old else date
                    label = 'SCRIS  ' if apply else 'preview'
                    say(f'  [{index:>4}/{total}] {label} {path.name[:58]:<58} {change}')
        except Exception as exc:
            rows.append((str(path), 'error', '', str(exc)))
            if verbose:
                say(f'  [{index:>4}/{total}] EROARE  {path.name[:58]:<58} {exc}')
    say(f'  -> {done} fisiere ' + ('scrise' if apply else 'de modificat'))
    return rows


def summary(rows):
    return {status: sum(r[1] == status for r in rows) for status in sorted({r[1] for r in rows})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='*', type=Path)
    parser.add_argument('--apply', action='store_true', help='Scrie modificările și creează backup')
    parser.add_argument('--recursive', action='store_true', help='Include subfolderele')
    parser.add_argument('--no-backup', action='store_true', help='Scrie fără backup')
    parser.add_argument('--quiet', action='store_true', help='Fără listarea fișierelor')
    parser.add_argument('--report', type=Path)
    # parse_known_args: PyScripter poate adăuga argumente proprii, nu vrem să cadă.
    args, _ = parser.parse_known_args()

    apply = args.apply or APPLY
    recursive = args.recursive or RECURSIVE
    backup = BACKUP and not args.no_backup
    verbose = VERBOSE and not args.quiet
    folders = args.folders or [Path(f) for f in FOLDERS]
    if args.report:
        report = args.report
    elif REPORT:
        report = Path(REPORT)
    else:
        report = script_folder() / 'article-dates-report.csv'

    now = dt.datetime.now()
    stamp = now.strftime('%Y%m%d-%H%M%S-%f')          # unic, pentru fisierele .tmp
    folder_stamp = now.strftime('%Y-%m-%d_%H-%M-%S')  # lizibil, pentru folderul de backup
    say('=' * 78)
    say('APPLY (scrie fisierele)' if apply else 'PREVIEW (HTML neatins)')
    say('Backup: ' + (f'_backup_{folder_stamp}' if (apply and backup) else
                      'DEZACTIVAT' if apply else 'nu e nevoie, nu se scrie nimic'))
    say('Start:  ' + now.strftime('%Y-%m-%d %H:%M:%S'))
    say('=' * 78)

    rows = []
    backups = []
    for folder in folders:
        try:
            root = folder.resolve(strict=True)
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
        folder_rows = process(root, apply, recursive, backup_folder, stamp, verbose)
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
