"""python verifica_liste_ro.py [--corecteaza] pentru șablon și paginile RO curente."""
from pathlib import Path
import re,sys,runpy,tempfile,io,contextlib
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parents[1]
src=Path(r'C:\Folder1\fisiere_html')
out=src.parent/'fisiere_gata'
extra=re.compile(rb'(?m)^[ \t]*<h1 class="custom-h1 category-title">[^<]*</h1>[ \t]*\r?\n(?=\s*<!-- ARTICOL START -->)')
for path in [root/'index2.html',out/'index.html',out/'leadership-pro.html']:
    data=path.read_bytes()
    if b'lang="ro"' not in data: raise ValueError(path)
    if '--corecteaza' in sys.argv and extra.search(data):
        fixed=extra.sub(b'',data,count=1)
        path.write_bytes(fixed)
        assert path.read_bytes()==fixed
    page=BeautifulSoup(path.read_text('utf8'),'html.parser')
    assert not page.select_one('.category-title, #blog h1'),path
    if path.parent==out:
        cards=page.select('article.blog-box')
        assert cards and all(c.select_one('h2 a') and c.select_one('.blog-post a') for c in cards)
        print(path.name,len(cards),cards[0].h2.get_text(strip=True))
convert=runpy.run_path(str(root/'Parsing WEBSITE - FINAL.py'))['copiaza_continut_html']
with tempfile.TemporaryDirectory() as d:
    for path in src.glob('*.html'):
        if 'lang="ro"' not in path.read_text('utf8'):continue
        with contextlib.redirect_stdout(io.StringIO()):
            convert(str(path),d)
        page=BeautifulSoup((Path(d)/path.name).read_text('utf8'),'html.parser')
        if path.name in ('index.html','leadership-pro.html'):
            assert not page.select_one('#blog h1, .category-title') and page.select_one('.news_desc h3 a')
        else:
            assert page.select_one('h1.custom-h1')
        print('OK',path.name)
