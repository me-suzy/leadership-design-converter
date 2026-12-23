"""Verifică șabloanele actuale. Cu --rapid se omit cele patru conversii."""
from pathlib import Path
import argparse, collections, contextlib, io, re, runpy, sys, tempfile, traceback
import html5lib
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RO = Path(r'E:\Carte\BB\17 - Site Leadership\Principal\ro')
REF = 'sa-daruim-cateva-clipe-studiului-perspectivei.html'
CASES = {REF: '2009-02-12', 'leadership-magic.html': None,
         'lucrarea-unui-artist-aflat-in-constelatia-gemenilor.html': '2022-02-10',
         'lideri-si-atitudine.html': None}
errors = []

def check(condition, message):
    if not condition:
        errors.append(message)
        print('[EROARE]', message)

def duplicates(values):
    return [v for v,n in collections.Counter(values).items() if n > 1]

def inspect_page(name, data, reference, template=False):
    before = len(errors)
    page = BeautifulSoup(data, 'html.parser')
    links, names, counts = [], [], []
    for row in page.select('.categories-name'):
        a, p, count = row.find('a'), row.find('p'), row.find('span')
        if not (a and p and count):
            check(False, name + ' — categorie incompletă: ' + row.get_text(strip=True))
            continue
        links.append(a.get('href',''))
        counts.append(count.get_text(strip=True))
        names.append(' '.join(x.strip() for x in p.find_all(string=True, recursive=False) if x.strip()))
    expected = list(reference)
    for label, values in [('linkuri',links),('denumiri',names),('ID-uri',[x['id'] for x in page.select('[id]')])]:
        dup = duplicates(values)
        check(not dup, f'{name} — {label} duplicate: {dup}')
    check(len(links)==len(expected), f'{name} — {len(links)} categorii în loc de {len(expected)}')
    for link in set(expected)-set(links):
        check(False, f'{name} — lipsește {reference[link]}')
    for link in set(links)-set(expected):
        check(False, f'{name} — link suplimentar {link}')
    if links != expected:
        first = next((i for i,(a,b) in enumerate(zip(links,expected)) if a!=b),None)
        if first is not None:
            check(False, f'{name} — poziția {first+1}: {links[first]} în loc de {expected[first]}')
    if template:
        for link,title in zip(links,names):
            if link in reference:
                check(title==reference[link], f'{name} — {title!r} în loc de {reference[link]!r}')
        parser = html5lib.HTMLParser()
        parser.parse(data)
        for pos,code,info in parser.errors:
            check(False, f'{name} — HTML5 {pos}: {code} {info}')
        for marker in ('ARTICOL START','ARTICOL FINAL','FLAGS_1','FLAGS','Categories','BOOKS START'):
            check(data.count('<!-- '+marker+' -->')==1, f'{name} — marcaj lipsă sau repetat: {marker}')
    if name=='index2.html' or CASES.get(name, False) is None:
        check(not page.select_one('#blog h1, .category-title'),name+' — titlu suplimentar înainte de listă')
    else:
        check(len(page.select('h1'))==1 and bool(page.h1.get_text(strip=True)),name+' — H1 lipsă, gol sau repetat')
    for match in re.finditer(r'href="javascript[1-9T]"|<\?php|>On [^<]+|>de Neculai Fantanaru<|>read more<',data,re.I):
        check(False, f'{name} — linia {data.count(chr(10),0,match.start())+1} din rezultat, marcaj vechi sau text netradus: {match[0].strip("<>")}')
    if before==len(errors):
        print(f'[OK] {name} — {len(links)} categorii în ordine, titluri verificate, ID-uri unice')
    return page, list(zip(links,names,counts))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapid',action='store_true')
    parser.add_argument('--ro',type=Path,default=RO)
    args = parser.parse_args()
    source = BeautifulSoup((args.ro/REF).read_text('utf8'),'html.parser')
    rows = source.select('#sidebarNavigation a')
    ref = {a['href']:re.sub(r' \(\d+\)$','',a.get_text(strip=True)) for a in rows}
    if not rows or len(rows)!=len(ref):
        raise ValueError('Lista de referință lipsește sau are duplicate.')
    print('Reper:', args.ro/REF, '—',len(ref),'categorii')
    lists = []
    for name in ('index.html','index2.html'):
        _,items = inspect_page(name,(ROOT/name).read_text('utf8'),ref,True)
        lists.append(items)
    check(lists[0]==lists[1], 'Listele diferă între șabloane, inclusiv la numerele de articole.')
    if not args.rapid:
        convert = runpy.run_path(str(ROOT/'Parsing WEBSITE - FINAL.py'))['copiaza_continut_html']
        visible = runpy.run_path(str(ROOT/'fix_schema_org_fisier_curent.py'))['visible_date']
        sync = runpy.run_path(str(ROOT/'sync_article_dates_fisier_curent.py'))['transform']
        with tempfile.TemporaryDirectory() as tmp:
            for name,date in CASES.items():
                log = io.StringIO()
                try:
                    with contextlib.redirect_stdout(log):
                        convert(str(args.ro/name),tmp)
                    data = (Path(tmp)/name).read_text('utf8')
                    page,_ = inspect_page(name,data,ref)
                    for line_no,line in enumerate((args.ro/name).read_text('utf8').splitlines(),1):
                        repeated = re.search(r'On \w+ \d+, (\d{4}),\s*\1\b',line)
                        if repeated:
                            print(f'[SURSĂ] {args.ro/name}, linia {line_no} — an repetat: {repeated[0]}')
                    check(bool(page.select_one('meta[property="og:image"][content]')),name+' — lipsește imaginea')
                    if date:
                        check(visible(data)==date,name+' — dată vizibilă incorectă')
                        # Simulează marcajul adăugat în etapa următoare din BAT.
                        sample = data.replace('<!-- ARTICOL START -->','<!-- ARTICOL START --><div itemprop="articleBody">',1)
                        result = sync(sample)[0]
                        check(bool(re.search(r'"datePublished"\s*:\s*"'+date+'"',result)),name+' — dată JSON-LD incorectă')
                    else:
                        check(bool(page.select_one('.news_desc h3 a')),name+' — lipsește titlul articolului din listă')
                        check('read more' not in data.lower(), name+' — buton netradus')
                except Exception:
                    print(log.getvalue()[-1200:])
                    check(False,name+' — '+traceback.format_exc())
    print(f'Erori: {len(errors)}' if errors else 'Toate verificările au trecut.')
    return int(bool(errors))

if __name__ == '__main__':
    sys.exit(main())
