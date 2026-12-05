"""
Rezumatul problemelor din logul unei rulari .bat (bebe-metoda-1-ro-NOU.bat / bebe-metoda-1-en-NOU.bat).

Citeste logul, aduna toate problemele si le adauga la finalul logului, fiecare pe un rand:
    EROARE - <descrierea problemei>   [script | fisier | linia din log]

Se prind:
  - randurile "EROARE - ..." scrise de Parsing WEBSITE (RO / EN);
  - mesajele vechi "Problema: ..." din scripturi;
  - erorile Python (ultimul rand dintr-un Traceback, ex. "ValueError: ...");
  - avertismentele/erorile altor scripturi ("[AVERTISMENT]", "[EROARE]", "ATENTIE !!!", "EROARE");
  - scripturile care s-au oprit cu eroare ("EROARE - Scriptul ... a esuat").
Problemele identice sunt grupate (de cate ori apar + in ce fisiere).

Folosire: python rezumat_log.py <cale_log>
"""
import os
import re
import sys
from collections import OrderedDict

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def aduna_probleme(linii):
    script = None
    fisier = None
    probleme = OrderedDict()   # descriere -> {'nr': [...], 'fisiere': [...], 'script': ...}
    for nr, linie in enumerate(linii, 1):
        s = linie.strip()
        m = re.match(r'SCRIPT \d+ din \d+: (.*)', s)
        if m:
            script = os.path.basename(m.group(1).strip())
            fisier = None
            continue
        m = re.match(r'FISIER CURENT:\s*(.*)', s)
        if m:
            fisier = os.path.basename(m.group(1).strip())
            continue
        if not s or s.startswith(('REZUMAT PROBLEME', '====')):
            continue

        desc = None
        if s.startswith('EROARE - '):
            desc = s[len('EROARE - '):]
        elif s.startswith('Problema:') or s.startswith('Problema probabil'):
            desc = s
        elif re.match(r'^[A-Za-z_][\w.]*(Error|Exception|Warning)\b\s*:', s):
            desc = 'Eroare Python: ' + s
        elif s.startswith('[EROARE]'):
            desc = s[len('[EROARE]'):].strip()
        elif s.startswith('[AVERTISMENT]') and not (script or '').startswith('Parsing WEBSITE'):
            desc = s
        elif 'ATENTIE !!!' in s:
            desc = s.replace('!', '').strip()
        elif re.search(r'\bEROARE\b', s) and not s.startswith('!!!!'):
            desc = s
        if desc is None:
            continue

        intrare = probleme.setdefault(desc, {'nr': [], 'fisiere': [], 'script': script})
        intrare['nr'].append(nr)
        if fisier and fisier not in intrare['fisiere'] and not desc.startswith(fisier + ':'):
            intrare['fisiere'].append(fisier)
    return probleme


def formateaza(probleme):
    randuri = []
    for desc, d in probleme.items():
        detalii = []
        if len(d['nr']) > 1:
            detalii.append('de {} ori'.format(len(d['nr'])))
        if d['script']:
            detalii.append('script: ' + d['script'])
        if d['fisiere']:
            f = ', '.join(d['fisiere'][:5]) + (' ...' if len(d['fisiere']) > 5 else '')
            detalii.append('fisier: ' + f)
        detalii.append('linia {} in log'.format(d['nr'][0]))
        randuri.append('EROARE - {}   [{}]'.format(desc, ' | '.join(detalii)))
    return randuri


def main():
    if len(sys.argv) < 2:
        print('Folosire: python rezumat_log.py <cale_log>')
        return 1
    cale = sys.argv[1]
    with open(cale, 'r', encoding='utf-8', errors='replace') as fh:
        linii = fh.read().splitlines()
    probleme = aduna_probleme(linii)
    randuri = formateaza(probleme)

    iesire = ['', '=' * 60, 'REZUMAT PROBLEME ({} probleme distincte)'.format(len(randuri)), '=' * 60]
    iesire += randuri if randuri else ['Nicio problema gasita.']
    text = '\n'.join(iesire) + '\n'
    with open(cale, 'a', encoding='utf-8', newline='\r\n') as fh:
        fh.write(text)
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
