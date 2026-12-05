r"""Afiseaza in CMD, la RAPORT FINAL, ce scripturi au esuat si de ce.

Citeste log-ul facut de bebe-metoda-1-ro-NOU.bat / bebe-metoda-1-en-NOU.bat si pentru fiecare
script care s-a terminat cu "EROARE - Scriptul ... a esuat cu codul N" scrie:

  * Scriptul 1: Parsing WEBSITE - FINAL.py  (cod 1)
      - fisier sarit: python-scripts-examples.html -> IndexError: list index out of range
      - linia in log: 31898

Folosire: python erori_cmd.py <fisier.log>
"""
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

MAX_PE_SCRIPT = 8
EXCEPTIE = re.compile(r'^\s*([A-Za-z_][\w.]*(?:Error|Exception|Interrupt|Exit)):\s*(.*)$')
SCRIPT = re.compile(r'^SCRIPT (\d+) din \d+: (.+)$')
ESUAT = re.compile(r'^EROARE - Scriptul (.+) a esuat cu codul (-?\d+)')


def scurt(text, n=170):
    text = ' '.join(text.split())
    return text if len(text) <= n else text[:n - 3] + '...'


def main():
    if len(sys.argv) < 2 or not os.path.isfile(sys.argv[1]):
        print('(nu gasesc log-ul pentru lista de erori)')
        return 0
    linii = open(sys.argv[1], encoding='utf-8', errors='replace').read().splitlines()

    # imparte log-ul pe scripturi
    sectiuni = []          # (nr, cale, prima_linie, ultima_linie)
    for i, l in enumerate(linii):
        m = SCRIPT.match(l.strip())
        if m:
            if sectiuni:
                sectiuni[-1][3] = i
            sectiuni.append([m.group(1), m.group(2).strip(), i, len(linii)])
    if not sectiuni:
        print('(log-ul nu are sectiuni SCRIPT)')
        return 0

    esuate = 0
    for nr, cale, a, b in sectiuni:
        cod = None
        for i in range(a, b):
            m = ESUAT.match(linii[i].strip())
            if m and not '[script:' in linii[i]:
                cod = m.group(2)
                break
        if cod is None:
            continue
        esuate += 1
        print('  * Scriptul {}: {}  (a iesit cu codul {})'.format(nr, os.path.basename(cale), cod))
        print('      cale: {}'.format(cale))
        motive = []

        # 1) fisiere sarite (blocul "FISIERE SARITE" din Parsing WEBSITE)
        for i in range(a, b):
            if 'FISIERE SARITE' in linii[i]:
                j = i + 1
                while j < b and linii[j].strip() and not linii[j].startswith('='):
                    if linii[j].lstrip().startswith('- '):
                        fis = os.path.basename(linii[j].strip()[2:].strip())
                        motiv = linii[j + 1].strip() if j + 1 < b and not linii[j + 1].lstrip().startswith('- ') else ''
                        motive.append('fisier sarit: {} -> {}'.format(fis, motiv or 'vezi log-ul'))
                    j += 1
        # 2) "EROARE NEPREVAZUTA la X" / "EROARE - X: Eroare neprevazuta ..."
        for i in range(a, b):
            l = linii[i].strip()
            if 'neprevazuta' in l.lower() and l.startswith('EROARE - '):
                motive.append('{}  [linia {} in log]'.format(scurt(l[len('EROARE - '):]), i + 1))
        # 3) exceptii Python (Traceback ... XxxError: mesaj), cu fisierul curent la care a aparut
        for i in range(a, b):
            if linii[i].startswith('Traceback'):
                j = i + 1
                while j < b and j < i + 60:
                    m = EXCEPTIE.match(linii[j])
                    if m and not linii[j].startswith(' '):
                        fis = ''
                        for k in range(i, a, -1):
                            mm = re.search(r'(?:FISIER CURENT|Processing file|Fisier):\s*(.+)$', linii[k])
                            if mm:
                                fis = os.path.basename(mm.group(1).strip())
                                break
                        motive.append('{}: {}{}  [linia {} in log]'.format(
                            m.group(1), scurt(m.group(2), 120), (' (fisier: {})'.format(fis) if fis else ''), j + 1))
                        break
                    j += 1
        # 4) nimic recunoscut -> ultimele randuri scrise de script inainte de esec
        if not motive:
            ult = [linii[i].strip() for i in range(a, b) if linii[i].strip()
                   and not ESUAT.match(linii[i].strip()) and not linii[i].startswith('====')]
            for l in ult[-4:]:
                motive.append('ultimul mesaj: ' + scurt(l))

        vazute = []
        for mtv in motive:
            if mtv not in vazute:
                vazute.append(mtv)
        for mtv in vazute[:MAX_PE_SCRIPT]:
            print('      - ' + mtv)
        if len(vazute) > MAX_PE_SCRIPT:
            print('      - ... si inca {} (vezi log-ul)'.format(len(vazute) - MAX_PE_SCRIPT))
        print()

    if not esuate:
        print('  (niciun script nu s-a terminat cu eroare)')
    total_erori = sum(1 for l in linii if l.startswith('EROARE - ') and '[script:' not in l)
    print('  Alte avertizari "EROARE - ..." in log (nu opresc scripturile): {} -> vezi REZUMAT PROBLEME la final de log'.format(total_erori))
    return 0


if __name__ == '__main__':
    sys.exit(main())
