"""Reproduce corecțiile inițiale doar pe backup, într-un dosar nou. Nu suprascrie proiectul."""
from pathlib import Path
import os
from datetime import datetime
folder = Path(__file__).resolve().parent
backup = folder.parent / 'backup-sabloane-49'
output = folder / ('Reconstituire-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
output.mkdir()
os.chdir(output)
print('Rezultate:', output)
from pathlib import Path
import re,html5lib
from bs4 import BeautifulSoup
ro=Path(r'E:\Carte\BB\17 - Site Leadership\Principal\ro')
def read(f):
 p=backup/f
 if not p.exists(): raise FileNotFoundError(p)
 return p.read_text('utf8')
def save(f,t):
 if f.endswith('.py'):compile(t,f,'exec')
 Path(f).write_bytes(t.replace('\n','\r\n' if b'\r\n' in (backup/f).read_bytes() else '\n').encode())
order=[a['href'] for a in BeautifulSoup((ro/'sa-daruim-cateva-clipe-studiului-perspectivei.html').read_text('utf8'),'html.parser').select('#sidebarNavigation a')]
assert len(order)==49,len(order)
def labels(t):
 return t.replace('mt-lg-0" id="hidden">, in','mt-lg-0 meta-prefix">, în').replace('mx-1" id="hidden"','mx-1 meta-category"').replace('id="hidden2" class="color-black','class="meta-author color-black').replace('>by Neculai Fantanaru<','>de Neculai Fantanaru<')
for f in ['index.html','index2.html']:
 t=read(f)
 m=list(re.finditer(r'<div class="categories-name">.*?</div>',t,re.S))
 blocks={re.search('href="([^"]+)',a[0])[1]:a[0] for a in m}
 assert set(blocks)==set(order)
 assert not any(t[a.end():b.start()].strip() for a,b in zip(m,m[1:]))
 t=t[:m[0].start()]+'\n                        '.join(blocks[k] for k in order)+t[m[-1].end():]
 t=re.sub(r'<section class="text-center home-banner pt-md-0 d-none" id="home">.*?</section>','',t,flags=re.S)
 t=re.sub(r'</div>\s*</section>\s*(?=<!-- Blog|<!-- Footer|<footer)', '</section>\n',t,count=1)
 t=t.replace('<a href="https://neculaifantanaru.com/contact.html"><button class="btn-block">Contactează-mă</button></a></a>','<a class="btn-block" href="https://neculaifantanaru.com/contact.html">Contactează-mă</a>')
 t=labels(t).replace('div#hidden','.meta-prefix').replace('#hidden2','.meta-author').replace('#hidden {','.meta-prefix, .meta-category {')
 t=t.replace('>Categories<','>Categorii<').replace('"Categories"','"Categorii"').replace('>More <','>Detalii <').replace('Enter keyword...','Caută...').replace('>read more<','>Citește mai departe<')
 t=re.sub(r'>On Februarie (\d+), (\d+)<',r'>\1 februarie \2<',t)
 if f=='index.html':
  src=(ro/'lucrarea-unui-artist-aflat-in-constelatia-gemenilor.html').read_text('utf8')
  urls=iter(re.findall('href="(.*?)"',re.search('<!-- FLAGS_1 -->(.*?)<!-- FLAGS -->',src,re.S)[1]))
  t=re.sub(r'href="javascript[1-9T]"',lambda m:'href="'+next(urls)+'"',t)
  t=t.replace('$item_id = 1627;', '$item_id = 968;').replace('rw-class-<?php echo $rating_class ?> rw-urid-<?php echo $item_id ?>','rw-class-blog-post rw-urid-968')
  t=t.replace('neculaifantanaru.ro/leadership-fx-intensive','neculaifantanaru.com/leadership-fx-intensive').replace('din Leadership Y4-Titanium','din Leadership FX-Intensive').replace('> in Leadership Y4-Titanium<','>Leadership FX-Intensive<')
  t=re.sub(r'<h3 class="font-weight-normal" itemprop="name"><a href="javascript:void\(0\)" class="color-black">(.*?)\s*</a></h3>',r'<h1 class="custom-h1" itemprop="name">\1</h1>',t)
 else:
  t=t.replace('din Leadership impact','din Lideri şi Atitudine').replace('<!-- ARTICOL START -->','<h1 class="custom-h1 category-title">Lideri și Atitudine</h1>\n                    <!-- ARTICOL START -->')
  t=re.sub(r'(\.bebe-child\.blue \{[^}]*\}|#frame-one1919401971 \{[^}]*\})\s*\1',r'\1',t)
  t=t.replace('icon-facebook.jpg','images/foarte-rar-remarcam-ceea-ce-trebuie-cu-adevarat-sa-vedem_image.jpg')
  t=re.sub(r'((?:width|height)" (?:content|value)=")200',lambda m:m[1]+('688' if 'width' in m[1] else '150'),t)
 p=html5lib.HTMLParser();p.parse(t)
 print(f,p.errors[:3])
 assert not p.errors
 t=t.replace("Leadership de Vårf","Leadership de Vârf").replace("Resurse Umane","HR - Resurse Umane").replace("Created & powered by: Neculai Fantanaru","Site creat și administrat de Neculai Fantanaru")
 save(f,t)
f='inlocuieste-fisiere-gata-design-categorii.py'
save(f,labels(read(f)))
f='Parsing WEBSITE - FINAL.py'
lines=read(f).splitlines(True)
def edit(i,j,s):
 lines[i-1]=re.match(' *',lines[i-1])[0]+s+'\n'
 for k in range(i,j):lines[k]=''
edit(1213,1213,"r'(<h1 class=\"custom-h1\" itemprop=\"name\">).*?(</h1>)',")
edit(1253,1253,"h3_title_pattern = re.compile(r'<h1 class=\"custom-h1\" itemprop=\"name\">(.*?)</h1>')")
edit(1261,1262,'print("În index.html lipsește titlul h1.custom-h1 cu itemprop=name.")')
for i in [1219,1220,1301]:lines[i-1]=labels(lines[i-1])
edit(1311,1313,'''# Limitează înlocuirea la linkul articolului, fără a modifica meniul.
                    text_html_model_10 = section_pattern_model.sub(
                        lambda m: f'<a href="{section[0]}" title="{section[1]}" class="color-green font-weight-600 mx-1 meta-category">{section[2].strip()}</a>',
                        text_html_model_7, count=1)''')
edit(1434,1437,'''targets = iter(links)
                        new_flags = links_pattern_model.sub(
                            lambda m: m[0].replace(m[1], next(targets, m[1])), flags_model)
                        final_text = text_html_model_15 = final_text.replace(flags_model, new_flags, 1)''')
edit(1455,1455,'''text_html_model_16 = text_html_model_15.replace(
                        '$item_id = ' + stars_php_model + ';', '$item_id = ' + stars_php + ';', 1
                    ).replace('rw-urid-' + stars_php_model + '"', 'rw-urid-' + stars_php + '"', 1)''')
edit(857,857,'''final_text = text_html_model
            # Titlul categoriei și imaginea primului articol sunt specifice paginii.
            final_text = re.sub(r'(<h1 class="custom-h1 category-title">).*?(</h1>)',
                lambda m: m[1] + categ_date_link_title_desc[0][3].strip() + m[2], final_text, count=1)
            first_file = os.path.join(os.path.dirname(cale_fisier_html), os.path.basename(categ_link_title[0][0]))
            source = read_text_from_file(first_file) if os.path.isfile(first_file) else text_html
            for key in ('image', 'image:width', 'image:height'):
                pattern = r'<meta property="og:' + key + r'" content="([^"]+)"'
                value = re.search(pattern, source)
                current = re.search(pattern, final_text)
                if value and current:
                    if key == 'image':
                        final_text = final_text.replace(current[1], value[1])
                    else:
                        dimension = key.split(':')[1]
                        final_text = final_text.replace(current[0], value[0], 1).replace(
                            f'<Attribute name="{dimension}" value="{current[1]}"', f'<Attribute name="{dimension}" value="{value[1]}"', 1)''')
edit(1465,1465,r'''if not articol_categorie and 'class="rw-ui-container' in final_text:
        # Preia imaginea articolului înainte de generarea miniaturilor.
        for key in ('image', 'image:width', 'image:height'):
            pattern = r'<meta property="og:' + key + r'" content="([^"]+)"'
            original = re.search(pattern, text_html)
            model = re.search(pattern, final_text)
            if original and model:
                if key == 'image':
                    head, sep, body = final_text.partition('</head>')
                    final_text = head.replace(model[1], original[1]) + sep + body
                else:
                    dim = key.split(':')[1]
                    final_text = final_text.replace(model[0], original[0], 1).replace(
                        f'<Attribute name="{dim}" value="{model[1]}"', f'<Attribute name="{dim}" value="{original[1]}"', 1)
    final_text = curata_titlu(final_text, os.path.basename(cale_fisier_html))
    # Fragmentul extern template_categorie.txt folosește încă marcajele vechi.
    def localizeaza_meta(match):
        bloc = match[0].replace('mt-lg-0" id="hidden">, in', 'mt-lg-0 meta-prefix">, în')
        bloc = bloc.replace('mx-1" id="hidden"', 'mx-1 meta-category"')
        bloc = bloc.replace('id="hidden2" class="color-black', 'class="meta-author color-black')
        bloc = bloc.replace('>by Neculai Fantanaru<', '>de Neculai Fantanaru<')
        return re.sub(r'>On (\w+) (\d+), (\d{4})<', lambda m: f'>{m[2]} {m[1].lower()} {m[3]}<', bloc)
    final_text = re.sub(r'<!--STARTDATES-->.*?<!--FINNISHDATES-->', localizeaza_meta, final_text, flags=re.S)
    final_text = final_text.replace('btn-hvr-pink">read more</a>', 'btn-hvr-pink">Citește mai departe</a>')''')
save(f,''.join(lines))
for f,var,txt in [('sync_article_dates_fisier_curent.py','matches','visible'),('fix_schema_org_fisier_curent.py','found','text')]:
 t=read(f)
 idx=t.index('    if len('+var+') != 1:',t.index('def transform(' if var=='matches' else 'def visible_date('))
 t=t[:idx]+f'''    {var}.extend((month, day, year) for day, month, year in
        re.findall(r'\\b(\\d{{1,2}})\\s+([^\\W\\d_]+)\\s+(\\d{{4}})\\b', {txt}, re.I)
        if month.casefold() in MONTHS)
'''+t[idx:]
 save(f,t)
f='Ultimul_find_and_replace_1.py'
t=read(f).replace('def extract_date(content):',r'''def extract_date(content):
    section = re.search(r'<!--STARTDATES-->(.*?)<!--FINNISHDATES-->', content, re.S)
    if section:
        date_ro = re.search(r'\b(\d{1,2})\s+(\w+)\s+(\d{4})\b', section[1])
        if date_ro and date_ro[2].lower() in months_ro_to_en:
            month = list(months_ro_to_en).index(date_ro[2].lower()) + 1
            try:
                return datetime(int(date_ro[3]), month, int(date_ro[1])).date().isoformat()
            except ValueError:
                return None''')
save(f,t)
f='Adauga imagine minimalizata in categorii (ro) Fisiere Gata.py'
t=read(f).replace("article.find('span', id='hidden2')","article.select_one('span.meta-author, span#hidden2')").replace(".replace('by ', '')",".removeprefix('by ').removeprefix('de ')").replace('{date}, in</time>','{date}, în</time>').replace('>by {author}<','>de {author}<').replace('read more<span','Citește mai departe<span').replace('Read More<span','Citește mai departe<span')
save(f,t)

for path in output.iterdir():
    status = 'identic' if path.read_bytes() == (folder.parent / path.name).read_bytes() else 'diferit'
    print(path.name, status, 'față de fișierul curent')
