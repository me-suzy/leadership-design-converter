"""python verifica_date_en.py — verifică datele în Principal/en și scrie raportul lângă script."""
import re,html,datetime,calendar
from pathlib import Path
from collections import Counter
root=Path(r'E:\Carte\BB\17 - Site Leadership\Principal\en')
files=sorted(p for p in root.rglob('*') if p.suffix.lower() in ('.html','.htm') and p.is_file())
if not files:raise SystemExit('Nu există pagini în '+str(root))
months={m.lower():i for i,m in enumerate(calendar.month_name) if i}
cell=re.compile(r'''<td\b[^>]*\bclass\s*=\s*["']text_dreapta["'][^>]*>(.*?)</td>''',re.I|re.S)
dup=re.compile(r'\b((?:19|20)\d{2})\b(?:\s*[,;]\s*|\s+)\1\b')
issues=[]
stats=Counter()
pages=set()
def report(kind,pos,value):
    line=data.count('\n',0,pos)+1
    issues.append(f'{kind}\t{path}:{line}\t{value[:150]}')
    stats[kind]+=1
for path in files:
    data=path.read_bytes().decode('utf-8-sig','replace')
    positions=set()
    for m in cell.finditer(data):
        value=' '.join(html.unescape(re.sub('<[^>]+>',' ',m[1])).split())
        if not re.match(r'On\b',value,re.I) and not re.search(r'\b(?:19|20)\d{2}\b',value):continue
        pages.add(path)
        stats['date']+=1
        prefix=re.split(r',?\s+in\b|,\s*by\b',value,1,flags=re.I)[0].strip()
        if dup.search(prefix):
            report('An repetat',m.start(),value)
            positions.update(x.start() for x in dup.finditer(data,m.start(),m.end()))
            continue
        d=re.fullmatch(r'On ([a-zA-Z]+) (\d{1,2}), (\d{4})',prefix)
        if not d:report('Format diferit',m.start(),value)
        elif d[1].lower() not in months:report('Lună neengleză sau greșită',m.start(),value)
        else:
            try:datetime.date(int(d[3]),months[d[1].lower()],int(d[2]))
            except ValueError:report('Dată imposibilă',m.start(),value)
    for m in dup.finditer(data):
        if m.start() not in positions:
            report('Repetiție de verificat',m.start(),data[max(0,m.start()-45):m.end()+45].replace('\n',' '))
summary=f'{len(files)} fișiere HTML/HTM, {len(pages)} pagini cu date text_dreapta, {stats["date"]} date. {len(issues)} semnalări.'
out=Path(__file__).with_name('Raport_date_EN.txt')
out.write_text('\n'.join([str(root),summary,str(dict(stats)),*issues]),encoding='utf-8-sig')
print(summary,stats)
print('\n'.join(issues[:6]))
