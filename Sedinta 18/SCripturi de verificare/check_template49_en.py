"""Rulează python check_template49_en.py sau Verifica_EN.bat. --rapid omite conversiile."""
from pathlib import Path
import ast, collections, contextlib, io, re, runpy, sys, tempfile
import html5lib
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]/'ENGLEZA'
EN=Path(r'E:\Carte\BB\17 - Site Leadership\Principal\en')
REF='a-separation-if-it-is-not-too-long-increases-the-desire-for-the-absent-one.html'
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
errors=[]
def issue(msg):
    errors.append(msg)
    print('  [!] '+msg)
def read(path):
    return path.read_text(encoding='utf-8-sig')
def soup(data):
    return BeautifulSoup(data,'html.parser')
def label(s):
    return ' '.join(s.split())
def duplicates(seq):
    return {k:v for k,v in collections.Counter(seq).items() if v>1}
old=soup(read(EN/REF)).select('#sidebarNavigation a')
ref=[(a['href'],re.sub(r'\s*\(\d+\)$','',label(a.get_text()))) for a in old]
if not ref or duplicates(u for u,n in ref):
    sys.exit('Reper absent sau cu linkuri duplicate')
print('Reper:',EN/REF,len(ref),'categorii')
def inspect(name,data,template=False):
    print(name)
    page=soup(data)
    rows=[]
    nested=page.select('.categories-name .categories-name')
    if nested:issue(f'{len(nested)} blocuri categories-name imbricate, primul la linia {nested[0].sourceline}')
    for a in page.select('.categories-name a'):
        count=a.find('span')
        num=count.get_text(strip=True) if count else ''
        title=label(' '.join(t for t in a.stripped_strings))
        rows.append((a.get('href',''),title.removesuffix(' '+num),num))
    urls=[x[0] for x in rows]
    expected=[x[0] for x in ref]
    print(' ',len(rows),'categorii,',len(set(urls)),'linkuri distincte')
    for col in (0,1):
        for k,v in duplicates(r[col] for r in rows).items():
            issue(f'{k} apare de {v} ori')
    for u in set(expected)-set(urls):issue('Lipsește '+u)
    for u in set(urls)-set(expected):issue('În plus '+u)
    if urls!=expected:
        issue('Ordine diferită la pozițiile '+str([i for i,(a,b) in enumerate(zip(urls,expected),1) if a!=b]))
    for u,n,c in rows:
        if u in expected and n!=dict(ref)[u]:issue(f'{n!r} în loc de {dict(ref)[u]!r}')
        if not c.isdigit():issue('Contor invalid la '+n)
    if [(u,n) for u,n,c in rows]==ref:print('  OK: linkuri, denumiri și ordine identice cu reperul')
    if template:
        parser=html5lib.HTMLParser()
        parser.parse(data)
        for pos,code,info in parser.errors:issue(f'HTML5 {pos}: {code} {info}')
        ids=duplicates(x['id'] for x in page.select('[id]'))
        if ids:issue('ID-uri duplicate '+str(ids))
        if len(page.select('h1'))!=1:issue('Număr H1: '+str(len(page.select('h1'))))
        for x in page.select('.news_desc h3, .blog-post a'):
            if re.search(r'[ăâîșțşţ]|Februarie|Vezi toate',str(x),re.I):issue('Text RO: '+x.get_text(strip=True))
    return rows
bat=read(ROOT/'bebe-metoda-1-en-NOU.bat')
scripts=[(ROOT/f).resolve() for f in re.findall(r'set "SCRIPTS\[\d+\]=%~dp0([^"]+)"',bat,re.I)]
print('Pași Python în BAT:',len(scripts))
for f in scripts:
    if not f.is_file():issue('Lipsește '+str(f))
    else:compile(read(f),str(f),'exec')
one,two=[inspect(f,read(ROOT/f),True) for f in ('index.html','index2.html')]
if one==two:print('Șabloanele au liste identice, inclusiv contoarele.')
else:
    issue('Listele diferă între șabloane')
    for i,(x,y) in enumerate(zip(one,two),1):
        if x!=y:print(i,x,y)
if '--rapid' not in sys.argv:
    convert=runpy.run_path(str(scripts[0]))['copiaza_continut_html']
    # Execută exclusiv funcția, fără bucla globală care scrie în fisiere_gata.
    module=ast.parse(read(scripts[5]))
    update=next(x for x in module.body if isinstance(x,ast.FunctionDef) and x.name=='update_html_file')
    scope={'re':re}
    exec(compile(ast.Module(body=[update],type_ignores=[]),str(scripts[5]),'exec'),scope)
    with tempfile.TemporaryDirectory() as tmp:
        for name in (REF,'leadership-magic.html','leadership-and-attitude.html'):
            log=io.StringIO()
            try:
                with contextlib.redirect_stdout(log):
                    convert(str(EN/name),tmp)
                path=Path(tmp)/name
                data=read(path)
                inspect('Conversie '+name,data)
                if name!=REF:
                    scope['update_html_file'](str(path))
                    after=soup(read(path))
                    print('  Pasul 5:',len(after.select('article.blog-box')),'articole')
                    cards=after.select('article.blog-box')
                    if not cards or any(c.select_one('.meta-author').get_text(strip=True)!='by Neculai Fantanaru' or c.select_one('.meta-prefix').get_text(strip=True)!=', in' for c in cards):
                        issue('Pasul 5: verifică limba și conversia în EN')
                    else:print('  OK: in / by în toate articolele')
                    sample=Path(tmp)/'test_ro.html'
                    sample.write_text(data.replace('lang="en"', 'lang="ro"', 1),encoding='utf8')
                    scope['update_html_file'](str(sample))
                    ro=soup(read(sample))
                    if ro.select_one('article .meta-author').get_text(strip=True)!='de Neculai Fantanaru' or ro.select_one('article .meta-prefix').get_text(strip=True)!=', în':
                        issue('Pasul 5: verifică limba RO')
                    else:print('  OK: în / de în proba cu lang=ro')
            except Exception as e:
                issue(name+' '+repr(e)+' '+log.getvalue()[-300:])
print('Probleme semnalate:',len(errors))
sys.exit(int(bool(errors)))
