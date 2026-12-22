import os
import re
import sys

# Asigură afișarea fără erori a diacriticelor în consolă (Windows)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    # Dacă reconfigure nu este disponibil, ignorăm eroarea
    pass

def read_text_from_file(file_path):
    """
    Aceasta functie returneaza continutul unui fisier.
    file_path: calea catre fisierul din care vrei sa citesti
    """
    #with open(file_path, encoding='utf8') as f:
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()
        return text


def write_to_file(text, file_path):
    """
    Aceasta functie scrie un text intr-un fisier.
    text: textul pe care vrei sa il scrii
    file_path: calea catre fisierul in care vrei sa scrii
    """
    with open(file_path, 'wb') as f:
        f.write(text.encode('utf8', 'ignore'))


# ---------------------------------------------------------------------------
# <title> fara ghilimele si fara spatii duble (apostroful din cuvinte RAMANE: Man's, don't, l'art)
# ---------------------------------------------------------------------------
_GHILIMELE_DUBLE = '"\u201c\u201d\u201e\u201f\u00ab\u00bb\u2039\u203a\u2033\uff02'
_GHILIMELE_SIMPLE = "'\u2018\u2019\u201a\u201b\u2032\u00b4\u0060\uff07"


def curata_titlu(text, nume_fisier=''):
    """In <title>:
      - scoate ghilimelele duble: " &quot; &#34; “ ” „ « » ...
      - scoate ' / ‘ ’ folosite ca ghilimele ('In Bulk' -> In Bulk)
      - PASTREAZA apostroful din cuvinte: Man's, God's, don't, it's, you're, o'clock, leaders', '90s
        (’ &#39; &apos; &rsquo; devin ' simplu)
      - inlocuieste spatiile duble / &nbsp; cu un singur spatiu
    Aceeasi forma se pune si in copiile titlului din <head> (abstract, Subject, og:title...)."""
    import html as _h
    poz_body = text.lower().find('<body')
    poz_body = poz_body if poz_body != -1 else len(text)
    head, rest = text[:poz_body], text[poz_body:]
    m = re.search(r'(<title[^>]*>)([\s\S]*?)(</title>)', head, re.I)
    if not m:
        return text
    vechi = m.group(2)

    def _entitate(me):
        ch = _h.unescape(me.group(0))
        if len(ch) == 1 and ch in _GHILIMELE_DUBLE:
            return '"'
        if len(ch) == 1 and ch in _GHILIMELE_SIMPLE:
            return "'"
        return me.group(0)

    nou = re.sub(r'&#?\w+;', _entitate, vechi)
    nou = ''.join('"' if ch in _GHILIMELE_DUBLE else ("'" if ch in _GHILIMELE_SIMPLE else ch) for ch in nou)
    nou = nou.replace('"', '')                                               # ghilimele duble: dispar toate
    L = r"[^\W\d_]"                                                          # o litera (si ă, ș, é ...)
    nou = re.sub(r"(?<=" + L + r")'(?=" + L + r")", '\x00', nou)             # Man's, don't, l'art -> protejat
    nou = re.sub(r"(?<![\w\x00])'(?=\d0?s\b)", '\x00', nou)                # '90s -> protejat
    # 'text' folosit ca ghilimele -> text
    for _ in range(3):
        nou = re.sub(r"(^|[\s(\[|:\-])'([^'\n]+?)'(?=$|[\s)\].,:;!?|\-])", r'\1\2', nou)
    nou = re.sub(r"(?<=s)'(?=\s|$)", '\x00', nou)                            # leaders' (posesiv plural)
    nou = re.sub(r"(^|\s)'(?=" + L + r")", r'\1', nou)                        # ' ramas la inceput de cuvant
    nou = re.sub(r"(?<=" + L + r")'(?=\s|$|[|,.:;!?])", '', nou)              # ' ramas la final de cuvant
    nou = re.sub(r"(^|\s)'(?=\s|$)", r'\1', nou)                             # ' singur
    nou = nou.replace('\x00', "'")
    nou = re.sub(r'(?:&nbsp;|&#160;|\s)+', ' ', nou).strip()
    nou = re.sub(r'\s+\|', ' |', nou)
    if nou == vechi:
        return text
    head = head[:m.start(2)] + nou + head[m.end(2):]
    for forma in {vechi, vechi.strip(), ' '.join(vechi.split())}:
        if forma and forma != nou:
            head = head.replace('content="' + forma + '"', 'content="' + nou + '"')
    print('[TITLU] {}: "{}" -> "{}"'.format(nume_fisier, ' '.join(vechi.split()), nou))
    return head + rest


def replace_doar_in_head(text, valoare_model, valoare_noua, eticheta, cale_fisier_html):
    """
    Inlocuieste valoarea din model (TITLE / DESCRIPTION / CANONICAL) DOAR in <head>
    (unde apar si og:url, schema JSON etc.), NU si in <body>.
    Motiv: in index.html/index2.html canonical-ul modelului este URL-ul unui articol real
    (ex. zbuciumul-sufletelor-tenace-III.html). Daca acel articol apare in lista categoriei,
    un replace global ii transforma link-ul in link-ul categoriei (si apoi poza gresita).
    """
    if not valoare_model:
        return text
    poz_body = text.lower().find('<body')
    if poz_body == -1:
        poz_body = len(text)
    head = text[:poz_body]
    body = text[poz_body:]
    # Sectiunea de steaguri (<!-- FLAGS_1 --> ... <!-- FLAGS -->) e inlocuita separat, mai jos in script,
    # deci nu o raportam ca si conflict (ex. steagul EN din model = canonical-ul modelului).
    body_fara_flags = re.sub(r'<!-- FLAGS_1 -->[\s\S]*?<!-- FLAGS -->', '', body)
    aparitii_body = body_fara_flags.count(valoare_model)
    if aparitii_body > 0 and valoare_model != valoare_noua:
        linie_start = head.count(chr(10)) + 1
        print("")
        print("!!!!!!!!!! DEBUG CONFLICT {} !!!!!!!!!!".format(eticheta))
        print("Fisier: {}".format(cale_fisier_html))
        print("Valoarea {} din model apare si in <body> de {} ori:".format(eticheta, aparitii_body))
        print("   '{}'".format(valoare_model))
        print("Inainte de reparatie, aceste aparitii erau inlocuite gresit cu '{}'.".format(valoare_noua))
        print("Acum le LASAM neatinse (inlocuim doar in <head>). Liniile din fisierul generat:")
        for idx, linie in enumerate(body.splitlines(), start=linie_start):
            if valoare_model in linie:
                print("   linia {}: {}".format(idx, linie.strip()[:200]))
        print("!!!!!!!!!! SFARSIT DEBUG CONFLICT {} !!!!!!!!!!".format(eticheta))
        print("")
    return head.replace(valoare_model, valoare_noua) + body


# Fisierele sarite din cauza unor probleme de structura (afisate la final + cod de iesire 1 pentru .bat)
FISIERE_CU_PROBLEME = []


def _linia(text, pozitie):
    return text.count('\n', 0, pozitie) + 1



def eroare(cale_fisier_html, text):
    """Un rand pe care .bat-ul il aduna in REZUMAT: 'EROARE - <fisier>: <descrierea problemei>'."""
    print("EROARE - {}: {}".format(os.path.basename(cale_fisier_html), text))


# Folderul cu sursele vechi (RO si EN), folosit pentru a verifica perechile RO <-> EN din steaguri
PRINCIPAL_ROOT = r"e:\Carte\BB\17 - Site Leadership\Principal"
_STEAGURI_CACHE = {}


def _steaguri_fisier(cale):
    """Returneaza (link_ro, link_en) din blocul <!-- FLAGS_1 --> ... <!-- FLAGS --> al unui fisier."""
    if cale in _STEAGURI_CACHE:
        return _STEAGURI_CACHE[cale]
    rezultat = (None, None)
    try:
        with open(cale, 'r', encoding='utf-8', errors='ignore') as fh:
            t = fh.read()
        m = re.search(r'<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->', t)
        if m:
            linkuri = re.findall(r'href="(https://neculaifantanaru\.com/[^"]*)"', m.group(1))
            ro = next((l for l in linkuri if re.match(r'https://neculaifantanaru\.com/[^/]+\.html$', l)), None)
            en = next((l for l in linkuri if l.startswith('https://neculaifantanaru.com/en/')), None)
            rezultat = (ro, en)
    except OSError:
        pass
    _STEAGURI_CACHE[cale] = rezultat
    return rezultat


def verifica_steaguri(text_html, cale_fisier_html, limba):
    """
    Verifica perechea RO <-> EN din steaguri:
      - steagul limbii proprii trebuie sa duca la pagina insasi;
      - steagul celeilalte limbi trebuie sa duca la o pagina care EXISTA in Principal\\<limba>;
      - acea pagina trebuie sa aiba steagul inapoi catre pagina curenta (pereche reciproca).
    Exemplu prins: en/lex-magna-oper.html -> ro/symbolum-absolutum.html, dar
    ro/symbolum-absolutum.html -> en/lex-magna-operis.html (alt fisier).
    """
    nume = os.path.basename(cale_fisier_html)
    if not os.path.isdir(PRINCIPAL_ROOT):
        return
    m = re.search(r'<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->', text_html)
    if not m:
        return
    linkuri = re.findall(r'href="(https://neculaifantanaru\.com/[^"]*)"', m.group(1))
    link_ro = next((l for l in linkuri if re.match(r'https://neculaifantanaru\.com/[^/]+\.html$', l)), None)
    link_en = next((l for l in linkuri if l.startswith('https://neculaifantanaru.com/en/')), None)
    prefix_propriu = "https://neculaifantanaru.com/" + ("en/" if limba == 'en' else "")
    url_propriu = prefix_propriu + nume
    acceptate = [url_propriu] + ([prefix_propriu] if nume == 'index.html' else [])
    alta = 'en' if limba == 'ro' else 'ro'
    link_propriu, link_alt = (link_ro, link_en) if limba == 'ro' else (link_en, link_ro)
    linie = text_html.count('\n', 0, m.start()) + 1
    probleme = []

    if link_propriu and link_propriu not in acceptate:
        probleme.append('Steagul {} (linia ~{}) duce la {} in loc de pagina insasi ({}).'.format(
            limba.upper(), linie, link_propriu, url_propriu))
    if link_alt and nume != 'index.html':
        fisier_alt = link_alt.rsplit('/', 1)[-1]
        cale_alt = os.path.join(PRINCIPAL_ROOT, alta, fisier_alt)
        if '<section class="webinar-content">' in text_html and not os.path.isfile(cale_alt):
            site_parent = os.path.dirname(PRINCIPAL_ROOT)
            cale_alt = os.path.join(site_parent, 'Principal 2022', 'Leadership WEBINAR', alta, fisier_alt)
        motiv = None
        if not os.path.exists(cale_alt):
            motiv = 'duce la {}, dar fisierul {} NU EXISTA in Principal\\{}'.format(link_alt, fisier_alt, alta)
        else:
            inapoi_ro, inapoi_en = _steaguri_fisier(cale_alt)
            inapoi = inapoi_ro if limba == 'ro' else inapoi_en
            if inapoi and inapoi not in acceptate:
                motiv = 'duce la {}/{}, dar acea pagina are perechea {} (nu {})'.format(
                    alta, fisier_alt, inapoi.replace('https://neculaifantanaru.com/', ''), nume)
        if motiv:
            cine = _cine_trimite_la(limba, nume)
            if len(cine) == 1:
                corect = "https://neculaifantanaru.com/" + ("en/" if alta == 'en' else "") + cine[0]
                probleme.append('Steagul {} (linia ~{}) {}. CORECT: pagina {}/{} trimite deja aici -> pune steagul {} = {}'.format(
                    alta.upper(), linie, motiv, alta, cine[0], alta.upper(), corect))
            elif len(cine) > 1:
                probleme.append('Steagul {} (linia ~{}) {}. Mai multe pagini {} trimit aici ({}) - verifica manual care e traducerea.'.format(
                    alta.upper(), linie, motiv, alta.upper(), ', '.join(cine)))
            elif limba == 'ro':
                probleme.append('ARTICOL NETRADUS INCA in EN? Steagul EN e provizoriu ({}) - nicio pagina EN nu are steag catre {}. Cand il traduci, pune aici link-ul traducerii.'.format(
                    link_alt.replace('https://neculaifantanaru.com/', ''), nume))
            else:
                probleme.append('Steagul RO (linia ~{}) {} si nicio pagina RO nu trimite aici (lipseste pagina RO sau link gresit).'.format(linie, motiv))
    if probleme:
        print("")
        print("!!!!!!!!!! DEBUG STEAGURI RO-EN !!!!!!!!!!")
        print("Fisier: {}".format(cale_fisier_html))
        for p in probleme:
            print("   - " + p)
            eroare(cale_fisier_html, p)
        print("!!!!!!!!!! SFARSIT DEBUG STEAGURI !!!!!!!!!!")
        print("")



_INDEX_INVERS = {}


# Indexul steagurilor se pastreaza pe disc: la urmatoarea rulare se recitesc DOAR paginile modificate.
# (fara el, fiecare rulare citea toate cele ~1900 de pagini din Principal - la "rece" dura minute)
_CACHE_STEAGURI = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'),
                               'ParsingWebsite', 'steaguri_cache.json')


def _progres(text):
    """Scrie direct in fereastra CMD (merge si cand output-ul scriptului e redirectionat in fisier)."""
    try:
        with open('CON', 'w', encoding='utf-8') as con:
            con.write(text)
            con.flush()
    except Exception:
        pass


def _index_steaguri(alta):
    """{nume_fisier: (link_ro, link_en)} pentru Principal\\<alta>, cu cache pe disc dupa data/marimea fisierului."""
    import json as _json
    try:
        with open(_CACHE_STEAGURI, encoding='utf-8') as fh:
            cache = _json.load(fh)
    except Exception:
        cache = {}
    sectiune = cache.get(alta, {})
    d = os.path.join(PRINCIPAL_ROOT, alta)
    intrari = [e for e in os.scandir(d) if e.name.endswith('.html') and e.is_file()]
    nou, recitite = {}, 0
    for e in intrari:
        st = e.stat()
        semn = [st.st_mtime_ns, st.st_size]
        vechi = sectiune.get(e.name)
        if vechi and vechi[0] == semn:
            nou[e.name] = vechi
            continue
        recitite += 1
        if recitite == 1 or recitite % 100 == 0:
            _progres('\r  [steaguri] citesc paginile modificate din Principal\\{}: {}...   '.format(alta, recitite))
        nou[e.name] = [semn, list(_steaguri_fisier(e.path))]
    if recitite:
        _progres('\r  [steaguri] Principal\\{}: {} pagini recitite din {} (restul din cache)        \n'.format(alta, recitite, len(intrari)))
        cache[alta] = nou
        try:
            os.makedirs(os.path.dirname(_CACHE_STEAGURI), exist_ok=True)
            tmp = _CACHE_STEAGURI + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as fh:
                _json.dump(cache, fh)
            os.replace(tmp, _CACHE_STEAGURI)
        except Exception:
            pass
    return {nume: tuple(v[1]) for nume, v in nou.items()}


def _cine_trimite_la(limba, nume):
    """Paginile din cealalta limba (din Principal) al caror steag duce la pagina (limba, nume)."""
    alta = 'en' if limba == 'ro' else 'ro'
    if alta not in _INDEX_INVERS:
        idx = {}
        for g, (s_ro, s_en) in _index_steaguri(alta).items():
            tinta = s_en if alta == 'ro' else s_ro
            if tinta:
                idx.setdefault(tinta, []).append(g)
        _INDEX_INVERS[alta] = idx
    url = "https://neculaifantanaru.com/" + ("en/" if limba == 'en' else "") + nume
    return _INDEX_INVERS[alta].get(url, [])


def verifica_dublu_slash(text_html, cale_fisier_html):
    """URL-uri de forma https://neculaifantanaru.com//... (dublu slash dupa domeniu) sunt gresite."""
    poz = text_html.find('neculaifantanaru.com//')
    if poz != -1:
        n = text_html.count('neculaifantanaru.com//')
        eroare(cale_fisier_html, 'URL cu dublu slash "neculaifantanaru.com//" de {} ori (prima la linia {}) - corect: un singur /. In steaguri, link-ul nu mai e recunoscut.'.format(
            n, text_html.count('\n', 0, poz) + 1))


def verifica_taguri_ai(text_html, cale_fisier_html):
    """Tag-uri <span>/<strong> lipite din Google / Gemini / ChatGPT (atribute jsname, jsaction, jscontroller...).
    Corect: doar textul, fara aceste tag-uri, ex. <p class="text_obisnuit2">Text</p>."""
    gasite = list(re.finditer(r'<(span|strong)\b[^>]*\b(?:jsname|jsaction|jscontroller|jsuid|jsmodel|jslog|jsdata|data-ved)="[^>]*>', text_html))
    if gasite:
        prim = gasite[0]
        text_dupa = re.sub(r'<[^>]+>', '', text_html[prim.end():prim.end() + 400]).strip()[:70]
        eroare(cale_fisier_html, '{} tag-uri <span>/<strong> copiate din Google/Gemini/ChatGPT (jsname, jsaction, jscontroller...) - primul la linia {}, inainte de textul "{}". Sterge tag-urile si pastreaza doar textul.'.format(
            len(gasite), text_html.count('\n', 0, prim.start()) + 1, text_dupa))

def verifica_titluri_categorie(text_html, cale_fisier_html):
    """
    Fiecare articol din lista categoriei trebuie sa fie de forma
    <td><span class="den_articol"><a href="..." class="linkMare">Titlu</a></span></td> pe un rand.
    Un titlu cu tag-uri HTML in el sau neinchis (ex. "<title> si <meta name=...") face scriptul
    sa piarda articolul si sa DECALEZE link-urile tuturor articolelor de dupa el.
    """
    if '<!-- ARTICOL CATEGORIE START -->' not in text_html or '<!-- ARTICOL CATEGORIE FINAL -->' not in text_html:
        return
    a = text_html.index('<!-- ARTICOL CATEGORIE START -->')
    b = text_html.index('<!-- ARTICOL CATEGORIE FINAL -->')
    sect = text_html[a:b]
    sect_norm = re.sub(r'<td width="\d+"><span class="den_articol">', lambda mm: '<td><span class="den_articol">' + ' ' * (len(mm.group(0)) - len('<td><span class="den_articol">')), sect)
    sect_norm = sect_norm.replace('<td><p class="den_articol">', '<td><span class="den_articol">')
    bune = set(mm.start() for mm in re.finditer(r'<td><span class="den_articol"><a href=\"(.*?)\" class="linkMare">(.*?)</a></span></td>', sect_norm))
    for mm in re.finditer(r'<td><span class="den_articol"><a href="([^"]*)"', sect_norm):
        if mm.start() not in bune:
            nr = text_html.count('\n', 0, a + mm.start()) + 1
            p = 'Titlul articolului {} din lista categoriei (linia {}) e RUPT: contine tag-uri HTML sau nu se inchide cu </a></span></td> pe acelasi rand -> scriptul pierde articolul si DECALEAZA link-urile celor de dupa el.'.format(
                mm.group(1).rsplit('/', 1)[-1], nr)
            print("")
            print("!!!!!!!!!! DEBUG TITLU RUPT IN CATEGORIE !!!!!!!!!!")
            print("   " + p)
            print("!!!!!!!!!! SFARSIT DEBUG TITLU RUPT !!!!!!!!!!")
            eroare(cale_fisier_html, p)


def diagnoza_structura(text_html, cale_fisier_html):
    """
    Verifica INAINTE de procesare markerii si tagul <title>.
    Returneaza True daca fisierul are o problema care ar opri scriptul (fisierul va fi sarit).
    """
    probleme = []
    cs = text_html.count('<!-- ARTICOL CATEGORIE START -->')
    cf = text_html.count('<!-- ARTICOL CATEGORIE FINAL -->')
    if cs or cf:
        if cs and not cf:
            linie_start = _linia(text_html, text_html.index('<!-- ARTICOL CATEGORIE START -->'))
            sugestie = ""
            if 'id="external2"' in text_html:
                poz_btn = text_html.rindex('id="external2"')
                poz_p = text_html.find('<p class="text_obisnuit"></p>', poz_btn)
                poz = poz_p if poz_p != -1 else poz_btn
                sugestie = " imediat dupa linia {} (ultimul buton 'read more / citeste mai departe' + <p class=\"text_obisnuit\"></p>)".format(_linia(text_html, poz))
            probleme.append("Exista <!-- ARTICOL CATEGORIE START --> (linia {}) dar LIPSESTE <!-- ARTICOL CATEGORIE FINAL -->.".format(linie_start))
            probleme.append("Solutie: adauga <!-- ARTICOL CATEGORIE FINAL -->{} - vezi modelul bun leadership-on-off.html (inainte de el: </div>).".format(sugestie))
        elif cf and not cs:
            probleme.append("Exista <!-- ARTICOL CATEGORIE FINAL --> (linia {}) dar LIPSESTE <!-- ARTICOL CATEGORIE START -->.".format(
                _linia(text_html, text_html.index('<!-- ARTICOL CATEGORIE FINAL -->'))))
            probleme.append("Solutie: adauga <!-- ARTICOL CATEGORIE START --> inaintea primului articol din lista categoriei.")
        elif cs > 1 or cf > 1:
            probleme.append("Markerii de categorie apar de mai multe ori: START x{}, FINAL x{}. Se foloseste doar prima pereche.".format(cs, cf))
    else:
        a_s = text_html.count('<!-- ARTICOL START -->')
        a_f = text_html.count('<!-- ARTICOL FINAL -->')
        if not a_s or not a_f:
            lipsa = []
            if not a_s:
                lipsa.append('<!-- ARTICOL START -->')
            if not a_f:
                lipsa.append('<!-- ARTICOL FINAL -->')
            probleme.append("Nu e pagina de categorie (fara <!-- ARTICOL CATEGORIE START -->) si LIPSESTE: {}.".format(", ".join(lipsa)))
            if a_s:
                probleme.append("<!-- ARTICOL START --> este la linia {}.".format(_linia(text_html, text_html.index('<!-- ARTICOL START -->'))))
            if a_f:
                probleme.append("<!-- ARTICOL FINAL --> este la linia {}.".format(_linia(text_html, text_html.index('<!-- ARTICOL FINAL -->'))))
            probleme.append("Solutie: daca e pagina de CATEGORIE pune <!-- ARTICOL CATEGORIE START/FINAL --> in jurul listei; daca e ARTICOL pune <!-- ARTICOL START/FINAL --> in jurul articolului.")

    # TITLE
    if '<title' not in text_html.lower():
        probleme.append("LIPSESTE tagul <title>...</title> din <head>.")
        probleme.append("Solutie: adauga <title>Titlul articolului | Neculai Fantanaru</title> pe UN SINGUR RAND.")

    fatal = any(p.startswith(("Exista", "Nu e pagina", "LIPSESTE")) for p in probleme)
    if probleme:
        print("")
        print("!!!!!!!!!! DEBUG STRUCTURA FISIER !!!!!!!!!!")
        print("Fisier: {}".format(cale_fisier_html))
        for p in probleme:
            print("   " + p)
        for p in probleme:
            if p.startswith(("Exista", "Nu e pagina", "LIPSESTE", "Markerii")):
                eroare(cale_fisier_html, p + (" -> FISIERUL A FOST SARIT" if fatal else ""))
        if fatal:
            print("   ==> FISIERUL ESTE SARIT (nu se genereaza). Repara-l si ruleaza din nou.")
        print("!!!!!!!!!! SFARSIT DEBUG STRUCTURA !!!!!!!!!!")
        print("")
    if fatal:
        FISIERE_CU_PROBLEME.append((cale_fisier_html, probleme[0]))
    return fatal


def titlu_fallback(text_title, text_html, cale_fisier_html):
    """
    Daca <title> e scris pe mai multe randuri, regex-ul normal nu il gaseste.
    Il citim cu DOTALL, il punem pe un singur rand si afisam DEBUG.
    """
    if len(text_title) != 0:
        return text_title
    m = re.search(r'<title>([\s\S]*?)</title>', text_html)
    if m:
        valoare = ' '.join(m.group(1).split())
        print("")
        print("!!!!!!!!!! DEBUG TITLE PE MAI MULTE RANDURI !!!!!!!!!!")
        print("Fisier: {}".format(cale_fisier_html))
        print("Tagul <title> (linia {}) este rupt pe mai multe randuri. Folosim: {}".format(_linia(text_html, m.start()), valoare))
        print("Solutie: pune <title>...</title> pe un singur rand in fisierul original.")
        eroare(cale_fisier_html, "Tagul <title> (linia {}) este rupt pe mai multe randuri.".format(_linia(text_html, m.start())))
        print("!!!!!!!!!! SFARSIT DEBUG TITLE !!!!!!!!!!")
        print("")
        return [valoare]
    return text_title


def verifica_butoane_vs_titluri(categ_link_title, butoane, text_html, cale_fisier_html):
    """
    Butonul 'read more / citeste mai departe' trebuie sa duca la acelasi link ca titlul articolului.
    Scriptul pune link-ul BUTONULUI si la titlu, deci o greseala de copy-paste in sursa da link gresit.
    """
    diferente = []
    for i in range(min(len(categ_link_title), len(butoane))):
        link_titlu = categ_link_title[i][0].split('"')[0]
        if butoane[i] != link_titlu:
            print("")
            print("!!!!!!!!!! DEBUG BUTON CU ALT LINK DECAT TITLUL (in fisierul original) !!!!!!!!!!")
            print("Fisier: {}".format(cale_fisier_html))
            print("Articol #{}: {}".format(i, categ_link_title[i][1]))
            print("   link titlu: {}".format(link_titlu))
            print("   link buton: {}".format(butoane[i]))
            poz = text_html.find('id="external2"><a href="{}"'.format(butoane[i]))
            if poz != -1:
                print("   butonul este la linia {} in fisierul original.".format(_linia(text_html, poz)))
            print("Solutie: corecteaza href-ul butonului in fisierul original (de obicei copy-paste de la alt articol).")
            diferente.append((categ_link_title[i][1], butoane[i], link_titlu))
            print("!!!!!!!!!! SFARSIT DEBUG BUTON !!!!!!!!!!")
            print("")
    if len(diferente) > 3:
        # de obicei un singur articol lipsa/rupt decaleaza toate butoanele de dupa el
        eroare(cale_fisier_html, "{} butoane duc la alt articol decat titlul lor (link-uri DECALATE). Primul: '{}' -> buton {} / titlu {}. Cauta un titlu rupt sau un buton lipsa/in plus inaintea lui.".format(
            len(diferente), diferente[0][0], diferente[0][1], diferente[0][2]))
    else:
        for titlu_art, link_btn, link_t in diferente:
            eroare(cale_fisier_html, "Butonul articolului '{}' duce la {} dar titlul duce la {} (copy-paste?).".format(titlu_art, link_btn, link_t))


def verifica_canonical(text_canonical, text_html, cale_fisier_html, prefix, corecteaza=True):
    """
    Canonical-ul corect = prefix + numele fisierului
      RO: https://neculaifantanaru.com/<fisier>     EN: https://neculaifantanaru.com/en/<fisier>
    Daca originalul are altceva (URL romanesc in EN, URL /en/ in RO, litere mari/mici diferite,
    index.html etc.), il CORECTAM in fisierul generat si afisam DEBUG cu fisierul si linia.
    Verificam si og:url (doar informativ: in fisierul generat og:url se ia din canonical).
    """
    asteptat = prefix + os.path.basename(cale_fisier_html)
    acceptate = [asteptat]
    if os.path.basename(cale_fisier_html) == 'index.html':
        acceptate.append(prefix)  # pagina principala: https://neculaifantanaru.com/ (sau /en/) e corect
    m_og = re.search(r'<meta property="og:url" content="(.*?)"', text_html)
    if m_og and m_og.group(1) not in acceptate:
        print("[INFO og:url] {} : og:url din original este '{}' (corect: '{}'). Se corecteaza automat in fisierul generat; corecteaza-l si in original.".format(
            os.path.basename(cale_fisier_html), m_og.group(1), asteptat))
        eroare(cale_fisier_html, "og:url este '{}' (corect: '{}').".format(m_og.group(1), asteptat))
    if len(text_canonical) == 0 or text_canonical[0] in acceptate:
        return text_canonical
    m = re.search(r'<link rel="canonical" href="', text_html)
    print("")
    print("!!!!!!!!!! DEBUG CANONICAL GRESIT IN FISIERUL ORIGINAL !!!!!!!!!!")
    print("Fisier: {}".format(cale_fisier_html))
    if m:
        print("Linia: {}".format(_linia(text_html, m.start())))
    print("Canonical in original: {}".format(text_canonical[0]))
    if corecteaza:
        print("Canonical folosit:     {}  (prefix + numele fisierului)".format(asteptat))
    else:
        print("Canonical asteptat:   {}  (prefix + numele fisierului)".format(asteptat))
        print("NU l-am schimbat (poate fi intentionat, ex. copie a paginii principale) - verifica manual.")
    if text_canonical[0].lower() == asteptat.lower():
        print("Tip problema: difera doar literele mari/mici (pe server conteaza!).")
    elif '/en/' in text_canonical[0] and '/en/' not in asteptat:
        print("Tip problema: fisier ROMANESC cu canonical ENGLEZESC.")
    elif '/en/' in asteptat and '/en/' not in text_canonical[0]:
        print("Tip problema: fisier ENGLEZESC cu canonical ROMANESC (sau fara /en/).")
    else:
        print("Tip problema: canonical-ul duce la alta pagina.")
    print("Solutie: corecteaza <link rel=\"canonical\" ...> si og:url in fisierul original.")
    if corecteaza:
        print("ATENTIE: daca acest canonical diferit este INTENTIONAT, corecteaza manual fisierul generat.")
    print("!!!!!!!!!! SFARSIT DEBUG CANONICAL !!!!!!!!!!")
    eroare(cale_fisier_html, "Canonical gresit in original: '{}' (corect: '{}'){}.".format(
        text_canonical[0], asteptat, "" if corecteaza else " - NU a fost schimbat, verifica manual"))
    print("")
    if not corecteaza:
        return text_canonical
    return [asteptat] + list(text_canonical[1:])

# Titluri / descrieri vazute in rularea curenta (pentru a prinde head-uri copiate de la alt fisier)
TITLURI_VAZUTE = {}
DESCRIERI_VAZUTE = {}

_DIA = str.maketrans({'ă': 'a', 'â': 'a', 'î': 'i', 'ș': 's', 'ş': 's', 'ț': 't', 'ţ': 't',
                      'Ă': 'A', 'Â': 'A', 'Î': 'I', 'Ș': 'S', 'Ş': 'S', 'Ț': 'T', 'Ţ': 'T', 'Ȋ': 'I'})


def _normalizat(s):
    import html as _html
    import unicodedata as _ud
    s = _html.unescape(s or '').translate(_DIA)
    s = ''.join(ch for ch in _ud.normalize('NFKD', s) if not _ud.combining(ch)).lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def verifica_head(text_html, cale_fisier_html, limba):
    """
    Verifica <head>-ul fisierului ORIGINAL pentru greseli de copiere (head luat de la alt fisier,
    din alta limba sau din pagina principala). Nu opreste scriptul, doar anunta.
    limba: 'ro' sau 'en'
    """
    import json as _json
    nume = os.path.basename(cale_fisier_html)
    poz_body = text_html.lower().find('<body')
    head = text_html[:poz_body if poz_body != -1 else len(text_html)]
    head_fara_comentarii = re.sub(r'<!--[\s\S]*?-->', '', head)
    prefix = "https://neculaifantanaru.com/" + ("en/" if limba == 'en' else "")
    asteptat = prefix + nume
    alta_limba = 'en' if limba == 'ro' else 'ro'
    probleme = []

    def linia(text_cautat):
        p = text_html.find(text_cautat)
        return text_html.count('\n', 0, p) + 1 if p != -1 else '?'

    # 0) ghilimele " in <title> / description: se copiaza in content="..." si in schema JSON -> HTML si JSON stricate
    _mt = re.search(r'<title>([^<]*)</title>', head)
    if _mt and '"' in _mt.group(1):
        probleme.append('ghilimele " in <title> la linia {}: "{}" -> scoate ghilimelele din <title> (in H1 pot ramane)'.format(
            linia(_mt.group(0)), _mt.group(1).strip()))
    for _m in re.finditer(r'<meta\s+(?:name|property)="(description|og:description|abstract|Subject|og:title)"\s+content="(.*)"\s*/?>', head):
        if '"' in _m.group(2):
            probleme.append('ghilimele " in meta {} la linia {} -> pune \' in loc de "'.format(_m.group(1), linia(_m.group(0))))
    # 0b) descriere cu fragment repetat / lipit (ex. "...artist's ability X.'s ability X.'s ability X.")
    for _m in re.finditer(r'<meta\s+(?:name|property)="(description|og:description)"\s+content="([^"]*)"', head):
        _d = _m.group(2)
        _rep = re.search(r'(.{25,}?)\1', _d) or re.search(r"[.?!]'s \w", _d)
        if _rep:
            probleme.append('meta {} la linia {} are un fragment repetat / lipit: "...{}..." -> lasa doar fraza originala'.format(
                _m.group(1), linia(_m.group(0)), _rep.group(0)[:70]))

    # 1) limba paginii
    m = re.search(r'<html\b[^>]*\blang="([^"]*)"', head_fara_comentarii)
    if m and not m.group(1).lower().startswith(limba):
        probleme.append('<html lang="{}"> (linia {}) - pagina {} ar trebui sa aiba lang="{}".'.format(
            m.group(1), linia('lang="{}"'.format(m.group(1))), limba.upper(), 'ro' if limba == 'ro' else 'en-US'))
    # 2) og:locale
    m = re.search(r'og:locale" content="([^"]*)"', head)
    if m and not m.group(1).lower().startswith(limba):
        probleme.append('og:locale="{}" (linia {}) - corect: "{}".'.format(
            m.group(1), linia(m.group(0)), 'ro-RO' if limba == 'ro' else 'en'))
    # 3) titlu
    m = re.search(r'<title>([\s\S]*?)</title>', head)
    titlu = ' '.join(m.group(1).split()) if m else ''
    if limba == 'ro' and '(en)' in titlu:
        probleme.append('Titlul contine "(en)" intr-o pagina ROMANEASCA: {} -> head copiat din versiunea EN?'.format(titlu))
    if nume != 'index.html' and 'Official Website' in titlu:
        probleme.append('Titlul este cel al PAGINII PRINCIPALE: {} -> head copiat din index.html (verifica si description, canonical, og:url, schema).'.format(titlu))
    # 4) autor in alta limba
    autor_gresit = 'https://neculaifantanaru.com/en/about.html' if limba == 'ro' else 'https://neculaifantanaru.com/despre.html'
    if re.search(r'"url"\s*:\s*"' + re.escape(autor_gresit) + '"', head):
        probleme.append('Autorul din schema JSON trimite la pagina in {}: {} (corect: {}).'.format(
            alta_limba.upper(), autor_gresit,
            'https://neculaifantanaru.com/despre.html' if limba == 'ro' else 'https://neculaifantanaru.com/en/about.html'))
    # 5) @id / url din schema
    if nume != 'index.html':
        for camp, pat in (('@id', r'"@id"\s*:\s*"([^"]*)"'), ('url', r'"url"\s*:\s*"(https://neculaifantanaru\.com/[^"]*\.html)"')):
            for v in re.findall(pat, head):
                if camp == 'url' and any(x in v for x in ('about.html', 'despre.html', 'logo', '/images/')):
                    continue
                if v.split('#')[0] != asteptat:
                    probleme.append('Schema JSON "{}" = {} (linia {}) - corect: {}.'.format(camp, v, linia(v), asteptat))
    # 6) schema JSON invalida
    for m_bloc in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', head):
        try:
            _json.loads(m_bloc.group(1))
        except Exception as e:
            # linia EXACTA din fisier (nu linia unde incepe blocul <script>)
            nr = text_html.count('\n', 0, m_bloc.start(1)) + getattr(e, 'lineno', 1)
            randuri = text_html.splitlines()
            rand = randuri[nr - 1].strip() if 0 < nr <= len(randuri) else ''
            probleme.append('Schema JSON (ld+json) INVALIDA la linia {}: {}  -> ghilimele " in text: pune \' in loc de "'.format(
                nr, rand[:160]))
    # 7) titlu / descriere identice cu ale altui fisier din aceeasi rulare
    m = re.search(r'<meta name="description" content="(.*?)"', head)
    descriere = m.group(1) if m else ''
    if titlu:
        if titlu in TITLURI_VAZUTE and TITLURI_VAZUTE[titlu] != nume:
            probleme.append('Titlul este IDENTIC cu cel din {}: {} -> head copiat?'.format(TITLURI_VAZUTE[titlu], titlu))
        TITLURI_VAZUTE.setdefault(titlu, nume)
    if descriere:
        if descriere in DESCRIERI_VAZUTE and DESCRIERI_VAZUTE[descriere] != nume:
            probleme.append('Description este IDENTICA cu cea din {}: {}... -> head copiat?'.format(DESCRIERI_VAZUTE[descriere], descriere[:80]))
        DESCRIERI_VAZUTE.setdefault(descriere, nume)

    # 7b) luna din data articolului (On <Luna> 28, 2013): in limba paginii si scrisa corect
    luni_ok = (['Ianuarie', 'Februarie', 'Martie', 'Aprilie', 'Mai', 'Iunie', 'Iulie', 'August', 'Septembrie', 'Octombrie', 'Noiembrie', 'Decembrie']
               if limba == 'ro' else
               ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])
    luni_gresite = {}
    for m_data in re.finditer(r'class="text_dreapta">\s*On\s+([A-Za-z]+)\s+\d{1,2},\s*\d{4}', text_html):
        if m_data.group(1) not in luni_ok:
            luni_gresite.setdefault(m_data.group(1), text_html.count('\n', 0, m_data.start()) + 1)
    for luna_gresita, nr_linie in luni_gresite.items():
        probleme.append('Data contine luna "{}" (linia {}) - in pagina {} lunile corecte sunt: {}.'.format(
            luna_gresita, nr_linie, limba.upper(), ', '.join(luni_ok)))

    # 8) titlul fara legatura cu H1 (copiat de la alt articol sau scris in alta limba)
    m_h1 = re.search(r'<h1 class="den_articol" itemprop="name">([\s\S]*?)</h1>', text_html)
    h1_text = ' '.join(re.sub(r'<[^>]+>', '', m_h1.group(1)).split()) if m_h1 else ''
    titlu_fara_legatura = False
    if h1_text and titlu:
        cuv_h1 = set(_normalizat(h1_text).split())
        cuv_t = set(_normalizat(titlu.split(' | ')[0]).split())
        if cuv_h1 and len(cuv_h1 & cuv_t) / len(cuv_h1) < 0.5:
            titlu_fara_legatura = True
            probleme.append('Titlul NU corespunde articolului: <title> "{}" vs <h1> "{}" -> head copiat de la alt articol sau titlu in alta limba?'.format(
                titlu.split(' | ')[0], h1_text))

    if probleme:
        print("")
        print("!!!!!!!!!! DEBUG HEAD (greseli de copiere in fisierul original) !!!!!!!!!!")
        print("Fisier: {}".format(cale_fisier_html))
        for p in probleme:
            print("   - " + p)
            eroare(cale_fisier_html, p)
        print("Solutie: corecteaza <head>-ul in fisierul original (Principal\\{}\\{}).".format(limba, nume))
        print("!!!!!!!!!! SFARSIT DEBUG HEAD !!!!!!!!!!")
        print("")

    # INFO: titlul difera de H1 (de multe ori intentionat, dar poate fi titlu copiat sau greseala de tipar)
    m = re.search(r'<h1 class="den_articol" itemprop="name">([\s\S]*?)</h1>', text_html)
    if m and titlu and not titlu_fara_legatura:
        h1 = ' '.join(re.sub(r'<[^>]+>', '', m.group(1)).split())
        if _normalizat(titlu.split(' | ')[0]) != _normalizat(h1):
            print('[INFO titlu != H1] {} : <title> "{}"  vs  <h1> "{}"'.format(nume, titlu.split(' | ')[0], h1))
            eroare(cale_fisier_html, '(de verificat) <title> "{}" difera de <h1> "{}".'.format(titlu.split(' | ')[0], h1))


def copiaza_continut_html(cale_fisier_html, cale_fisiere_gata): # astea sunt argumentele functiei, adica cand apelez functia
    # citesti textul din fisierul html
    text_html = read_text_from_file(cale_fisier_html)
    final_text = ''
    if diagnoza_structura(text_html, cale_fisier_html):
        return
    verifica_head(text_html, cale_fisier_html, 'ro')
    verifica_steaguri(text_html, cale_fisier_html, 'ro')
    verifica_dublu_slash(text_html, cale_fisier_html)
    verifica_taguri_ai(text_html, cale_fisier_html)
    verifica_titluri_categorie(text_html, cale_fisier_html)


    # Adăugăm logică suplimentară pentru a elimina spațiile nedorite înainte de "
    # final_text = re.sub(r'^\s+"', '"', final_text, flags=re.MULTILINE)

    # === fisier html vechi articol_categorie ===
    articol_categorie_pattern = re.compile(r'<!-- ARTICOL CATEGORIE START -->([\s\S]*?)<!-- ARTICOL CATEGORIE FINAL -->')
    articol_categorie = re.findall(articol_categorie_pattern, text_html)
    if len(articol_categorie) != 0:
        # === citire fisier model - index2.html ===
        text_html_model = read_text_from_file("e:\\Carte\\BB\\17 - Site Leadership\\alte\\Ionel Balauta\\Aryeht\\Task 1 - Traduce tot site-ul\\Doar Google Web\\Andreea\\Meditatii\\Sedinta 18\\index2.html")
        articol_categorie = articol_categorie[0]
        # Verifică dacă există <td width="\d+"><span class="den_articol"> in fisierul vechi
        width_pattern = re.compile(r'<td width="\d+"><span class="den_articol">')
        if re.search(width_pattern, articol_categorie):
            print(f"ATENTIE !!!!!!!!!!!!!!!  în fișierul: {cale_fisier_html}")
            print("Problema: există cel puțin un tag de formă <td width=\"...\"><span class=\"den_articol\">.")
            print("Soluție: lasă scriptul să înlocuiască automat cu <td><span class=\"den_articol\"> sau corectează manual în fișierul HTML după acest model.")
            # FIND: <td\s+width="\d+">(<span class="den_articol"><a href=".*?">.*?</a></span>)</td>
            # REPLACE BY: <td>\1</td>
            # si
            # FIND:  <td><p class="den_articol">
            # REPLACE BY:  <td><span class="den_articol">
            # Inlocuieste cazurile de genul <td width="123"><span class="den_articol"> cu <td><span class="den_articol">
            articol_categorie = re.sub(r'<td width="\d+"><span class="den_articol">', '<td><span class="den_articol">', articol_categorie)

        # Adăugăm noul FIND and REPLACE simplu, fără regex
        articol_categorie = articol_categorie.replace('<td><p class="den_articol">', '<td><span class="den_articol">')

        # ==== INLOCUIRE <td><span class="den_articol"> CU <td><span class="linkMare"> ==== in articol_categorie VECHI
        span_pattern = re.compile(r'<td><span class="den_articol"><a href=\"(.*?)\" class="linkMare">(.*?)</a></span></td>')
        span_nou = '<td><span class="linkMare"><a href="{}" class="linkMare"><span class="den_articol">{}</span></a></span></td>'
        span = re.findall(span_pattern, articol_categorie)
        lista_span_nou = list()
        for i in range(len(span)):
            lista_span_nou.append(span_nou.format(span[i][0], span[i][1]))
        span_pattern = re.compile(r'<td><span class="den_articol"><a href=\".*?\" class="linkMare">.*?</a></span></td>')
        span = re.findall(span_pattern, articol_categorie)
        for i in range(len(span)):
            articol_categorie = articol_categorie.replace(span[i], lista_span_nou[i])
        # ==== INLOCUIRE <td><span class="den_articol"> CU <td><span class="linkMare"> ====



        # ==== Informatii fisier original ====
        categ_link_title_pattern = re.compile(r'<td><span class="linkMare"><a href="(.*?)" class="linkMare"><span class="den_articol">(.*?)</span></a></span></td>')
        categ_link_title = re.findall(categ_link_title_pattern, articol_categorie)
        print("Total {} ARTICOLE".format(len(categ_link_title)))
        categ_date_link_title_desc_pattern = re.compile(r'<td class="text_dreapta">(.*?)<a href=\"(.*?)\" title=\"(.*?)\" class="external" rel="category tag">(.*?)</a>, by Neculai Fantanaru</td>')
        categ_date_link_title_desc = re.findall(categ_date_link_title_desc_pattern, articol_categorie)
        paragraf_pattern = re.compile(r'<p class="text_obisnuit2"><em>(.*?)</em></p>')
        paragraf = re.findall(paragraf_pattern, articol_categorie)

        print("PARAGRAF", len(paragraf))
        if len(paragraf) != len(categ_link_title):
            # arata exact ce paragraf din lista categoriei nu are forma <p class="text_obisnuit2"><em>...</em></p>
            _poz_cat = text_html.find(articol_categorie)
            for _mp in re.finditer(r'<p class="text_obisnuit2">(?!<em>[^\n]*?</em></p>)[^\n]*', articol_categorie):
                _linia = text_html.count('\n', 0, _poz_cat + _mp.start()) + 1 if _poz_cat != -1 else '?'
                _fragment = _mp.group(0)
                print('EROARE - {}: in lista categoriei sunt {} articole dar {} paragrafe <p class="text_obisnuit2"><em>...</em></p>. '
                      'Paragraful de la linia {} nu are forma corecta (lipseste <em>, </em> sau </p>, ori contine tag-uri HTML in text): "{}..." '
                      '-> scrie-l ca <p class="text_obisnuit2"><em>descrierea articolului</em></p>'.format(
                          os.path.basename(cale_fisier_html), len(categ_link_title), len(paragraf), _linia, _fragment[:140]))

        # === citeste mai departe - buton ===
        # Acceptă atât 'citeşte', cât și 'citește', plus varianta cu entitate HTML &#351;
        citeste_buton_pattern = re.compile(
            r'<div align="right" id="external2"><a href=\"(.*?)\">cite(?:ș|ş|&#351;)te mai departe </a>'
        )
        citeste_buton = re.findall(citeste_buton_pattern, articol_categorie)
        read_more_buton_pattern = re.compile(r'<div align="right" id="external2"><a href=\"(.*?)\">read more </a>') # in fisierul categorie nou din c:\Folder1\fisiere_gata\
        read_more_buton = re.findall(read_more_buton_pattern, articol_categorie)

        # === Informatii index2 ===
        articol_categorie_index2_pattern = re.compile(r'<!-- ARTICOL START -->([\s\S]*?)<!-- ARTICOL FINAL -->') # c:\Folder1\index2.html
        articol_categorie_index2 = re.findall(articol_categorie_index2_pattern, text_html_model)
        if len(articol_categorie_index2) != 0:
            articol_categorie_index2 = articol_categorie_index2[0]  # trebuie inlocuit cu toate categoriile din fisierul original
            # citire template pentru categorie din index2.html
            template_categorie = read_text_from_file("C:\\Folder1\\template_categorie.txt")

            # h3 => title + description
            h3_pattern = re.compile(r'<h3 class="font-weight-normal" itemprop="name"><a href=\"(.*?)\" class="color-black">(.*?)</a></h3>')
            h3 = re.findall(h3_pattern, template_categorie)
            h3 = h3[0]
            # dates section din index2.html
            dates_section_index2_pattern = re.compile(r'<!--STARTDATES-->([\s\S]*?)<!--FINNISHDATES-->') # c:\Folder1\index2.html
            dates_section_index2 = re.findall(dates_section_index2_pattern, template_categorie)
            dates_section_index2 = dates_section_index2[0]
            # date_index2_pattern = re.compile('<a href="javascript:void\(0\)" class="color-black">(.*?)</a>') # c:\Folder1\index2.html
            date_index2_pattern = re.compile(r'<a href="javascript:void\(0\)" class="color-black">(.*?)</a>') # c:\Folder1\index2.html

            # date
            date_index2 = re.findall(date_index2_pattern, dates_section_index2)
            date_index2 = date_index2[0]
            # link / title / description
            link_title_desc_index2_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\" class="color-green font-weight-600 mx-1" id="hidden">(.*?)</a>')
            link_title_desc_index2 = re.findall(link_title_desc_index2_pattern, dates_section_index2)
            link_title_desc_index2 = link_title_desc_index2[0]

            # paragraf
            paragraf_index2_pattern = re.compile(r'<p class="mb-35px color-grey line-height-25px">(.*?)</p>')
            paragraf_index2 = re.findall(paragraf_index2_pattern, template_categorie)
            paragraf_index2 = paragraf_index2[0]

            # === read more ===
            read_more_pattern = re.compile(r'<a href=\"(.*?)\" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink">read more</a>')
            read_more = re.findall(read_more_pattern, template_categorie)
            read_more = read_more[0]

            butoane = list()
            if len(citeste_buton) > 0:
                butoane = citeste_buton
            else:
                butoane = read_more_buton
            print("CATEGORIE", len(categ_link_title))
            # Verificare rapidă dacă numărul de butoane corespunde numărului de articole
            if len(butoane) != len(categ_link_title):
                print(f"[AVERTISMENT] În fișierul {cale_fisier_html} numărul de butoane 'citește mai departe / read more' ({len(butoane)}) "
                      f"nu corespunde cu numărul de articole ({len(categ_link_title)}).")
                eroare(cale_fisier_html, "Numarul de butoane read more / citeste mai departe ({}) nu corespunde cu numarul de articole ({}) -> link-urile se decaleaza.".format(
                    len(butoane), len(categ_link_title)))
            verifica_butoane_vs_titluri(categ_link_title, butoane, text_html, cale_fisier_html)
            for i in range(len(categ_link_title)):
                # Dacă nu există buton pentru articolul curent, afișăm informații de depanare detaliate
                if i >= len(butoane):
                    href_problema = categ_link_title[i][0]
                    title_problema = categ_link_title[i][1]
                    # Căutăm linia din fișierul HTML original unde apare articolul cu problema
                    linii_html = text_html.splitlines()
                    linie_gasita = None
                    continut_linie = ""
                    for idx, linie in enumerate(linii_html, start=1):
                        if href_problema in linie or title_problema in linie:
                            linie_gasita = idx
                            continut_linie = linie.strip()
                            break
                    print("=== EROARE BUTON CATEGORIE ===")
                    print(f"Fișier: {cale_fisier_html}")
                    print(f"Articol index (0-based): {i}")
                    print(f"Href articol: {href_problema}")
                    print(f"Titlu articol: {title_problema}")
                    if linie_gasita is not None:
                        print(f"Linia aproximativă în fișierul HTML original: {linie_gasita}")
                        print(f"Conținut linie: {continut_linie}")
                    # Încercăm să explicăm automat problema de pe linia găsită
                    if "citește mai departe" in continut_linie and "citeşte mai departe" not in continut_linie:
                        print("Problema probabilă: textul butonului folosește caracterul 'ș' (cu virgulă) în 'citește mai departe',")
                        print("dar expresia regulată caută exact 'citeşte mai departe' cu 'ş' (alt cod Unicode).")
                        print("Soluție: înlocuiește în HTML 'citește mai departe' cu 'citeşte mai departe' (sau ajustează regex-ul să accepte ambele variante).")
                    elif "read more" in continut_linie and 'class="btn-setting' not in continut_linie:
                        print("Problema probabilă: există un link 'read more', dar nu cu structura așteptată de template (clasa 'btn-setting ...').")
                        print("Soluție: aliniază structura acestui buton cu cea din template sau adaptează regex-ul.")
                    elif "id=\"external2\"" in continut_linie and "cite" in continut_linie:
                        print("Problema probabilă: există un buton 'citește/citeşte mai departe' în acest <div>,")
                        print("dar textul sau structura nu se potrivește exact cu șablonul folosit în regex (spații, diacritice, sau atribute diferite).")
                    else:
                        print("Nu am putut găsi linia exactă în fișierul HTML original (titlul / href-ul nu apar într-o singură linie).")
                    # Forțăm aceeași eroare, dar cu mesaj explicit, după ce am afișat informațiile de depanare
                    raise IndexError(f"Nu există buton 'read more' pentru articolul cu index {i} din {cale_fisier_html}")
                new_template = template_categorie
                # === facem replace cu informatiile din articolul original ===
                new_template_1 = new_template.replace(date_index2, categ_date_link_title_desc[i][0].replace(', in', '').strip())  # probleme la DATA la unul din articole
                new_template_2 = new_template_1.replace(link_title_desc_index2[0], categ_date_link_title_desc[i][1])
                new_template_3 = new_template_2.replace(link_title_desc_index2[1], categ_date_link_title_desc[i][2])
                new_template_4 = new_template_3.replace(link_title_desc_index2[2], categ_date_link_title_desc[i][3].lstrip())
                new_template_5 = new_template_4.replace(paragraf_index2, paragraf[i]) # lipseste <em> sau </em> de la unul din <p class="text_obisnuit2"> din lista articolelor din CATEGORII
                #  cauta asa:     FIND: <p class="text_obisnuit2">(?!\s*<em>)(?!Latest articles accessed by readers:)(.*?)</p>
                #              REPLACE: <p class="text_obisnuit2"><em>$1</em></p>
                new_template_6 = new_template_5.replace(read_more, butoane[i]) # asta inseamna ca ai o problema la partea "cite&#351;te mai departe" din categorii
                new_template_7 = new_template_6.replace(h3[0], categ_link_title[i][0])
                new_template_8 = new_template_7.replace(h3[1], categ_link_title[i][1])
                final_text = final_text + new_template_8 + '\n'

            text_html_model = text_html_model.replace(articol_categorie_index2, final_text)
            final_text = text_html_model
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
                            f'<Attribute name="{dimension}" value="{current[1]}"', f'<Attribute name="{dimension}" value="{value[1]}"', 1)

            # schimbare CATEGORIES index2
            # preluare lista fisier html
            # lista_pattern = re.compile('<ul id="sidebarNavigation">([\s\S]*?)</ul>')
            lista_pattern = re.compile(r'<ul id="sidebarNavigation">([\s\S]*?)</ul>')

            lista = re.findall(lista_pattern, text_html)
            if len(lista) != 0:
                lista = lista[0]
                elemente_lista_pattern = re.compile(r'<li><a href=\"(.*?)\" title=\"(.*?)\">(.*?) \((.*?)\)</a></li>')
                elemente_lista = re.findall(elemente_lista_pattern, lista)
                if elemente_lista != 0:
                    categories_pattern = re.compile(r'<!-- Categories -->([\s\S]*?)<!-- BOOKS START -->')
                    categories = re.findall(categories_pattern, final_text)
                    if len(categories) != 0:
                        categories_section = categories[0]
                        template_category = read_text_from_file('C:\\Folder1\\category-name.txt')

                        # Match complete div blocks - pattern matches from <div class="categories-name"> to its closing </div>
                        # The pattern uses non-greedy match but ensures we get the complete block by matching until </div> followed by newline or next <div
                        elemente_lista_model_full_pattern = re.compile(r'<div class="categories-name">.*?</div>', re.DOTALL)
                        elemente_lista_model_full = elemente_lista_model_full_pattern.findall(categories_section)

                        # Helper function to normalize text for comparison
                        def normalize_text_for_match(text):
                            """Normalizează textul pentru comparație (înlocuiește entitățile HTML și spațiile)"""
                            if not text:
                                return ""
                            text = text.strip()
                            # Normalizează entitățile HTML comune (identic cu Update Categorii Numere.py)
                            replacements = {
                                '&#351;': 'ş', '&#350;': 'Ş',
                                '&#259;': 'ă', '&#258;': 'Ă',
                                '&#226;': 'â', '&#194;': 'Â',
                                '&#238;': 'î', '&#206;': 'Î',
                                '&#355;': 'ţ', '&#354;': 'Ţ',
                                '&#730;': '˚',
                                '&plus;': '+',
                                'ș': 'ş', 'Ș': 'Ş',
                                'ț': 'ţ', 'Ț': 'Ţ',
                            }
                            for old, new in replacements.items():
                                text = text.replace(old, new)
                            # Normalizează spațiile multiple
                            text = ' '.join(text.split())
                            return text

                        # Create a dictionary mapping normalized category names to their data for easier lookup
                        elemente_dict = {}
                        for elem in elemente_lista:
                            # Normalize category name for matching
                            cat_name = normalize_text_for_match(elem[2])
                            elemente_dict[cat_name] = elem

                        # Replace categories by matching category names, not positions
                        for div_block in elemente_lista_model_full:
                            # Extract category name and number from the div block
                            cat_name_pattern = re.compile(r'<i class="fa fa-angle-right font-14 color-blue mr-1"></i>\s*([^<]+?)\s*<span>(\d+)</span>', re.DOTALL)
                            cat_match = cat_name_pattern.search(div_block)
                            if cat_match:
                                cat_name_in_div = normalize_text_for_match(cat_match.group(1))
                                number_in_div = cat_match.group(2)  # Păstrăm numărul din index.html/index2.html
                                # Find matching category in elemente_lista
                                if cat_name_in_div in elemente_dict:
                                    elem = elemente_dict[cat_name_in_div]
                                    new_template_category = template_category
                                    a_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\">')
                                    a = re.findall(a_pattern, new_template_category)[0]
                                    p_pattern = re.compile(r'<p class="font-16 color-grey text-capitalize"><i class="fa fa-angle-right font-14 color-blue mr-1"></i> (.*?) <span>(.*?)</span> </p>')
                                    p = re.findall(p_pattern, new_template_category)[0]
                                    new_template_category = new_template_category.replace(a[0], elem[0])
                                    new_template_category = new_template_category.replace(a[1], elem[1])
                                    new_template_category = new_template_category.replace(p[0], elem[2])
                                    # Păstrăm numărul din div_block (din index.html/index2.html), nu din fișierul original
                                    new_template_category = new_template_category.replace(f'<span>{p[1]}</span>', f'<span>{number_in_div}</span>')
                                    # Replace the entire div block in the categories section (only first occurrence)
                                    categories_section = categories_section.replace(div_block, new_template_category, 1)

                        # Replace the entire categories section back into final_text
                        final_text = final_text.replace(categories[0], categories_section)

                    else:
                        print("No categories + books start")
                        print("Problema: în modelul index2.html nu există blocul dintre <!-- Categories --> și <!-- BOOKS START -->.")
                        print("Soluție: copiază dintr-un index2.html funcțional secțiunea de categorii (inclusiv comentariile) și insereaz-o în acest fișier model.")
                else:
                    print("Niciun element <li>.")
                    print("Problema: în <ul id=\"sidebarNavigation\"> nu există niciun <li> cu link de categorie.")
                    print("Soluție: verifică în fișierul original lista de categorii din sidebar și adaugă elementele <li> lipsă.")
            else:
                print("Tag <ul> gol.")
                print("Problema: lipsește blocul <ul id=\"sidebarNavigation\">...</ul> din fișierul original.")
                print("Soluție: copiază această structură dintr-o pagină de categorie care funcționează corect.")


            # Shimbare LINK-URI FLAGS

            flags_pattern = re.compile(r'<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->')
            flags = re.findall(flags_pattern, text_html)
            if len(flags) != 0:
                flags = flags[0]
                links_pattern = re.compile(r'<a href=\"(.*?)\">')
                links = re.findall(links_pattern, flags)
                if len(links) != 0:
                    flags_model = re.findall(flags_pattern, final_text)
                    if len(flags_model) != 0:
                        flags_model = flags_model[0]
                        links_pattern_model = re.compile(r'<li><a cunt_code=\"\+\d+\" href=\"(.*?)\">')
                        links_model = re.findall(links_pattern_model, flags_model)
                    if len(links_model) != 0:
                        new_flags = flags_model
                        for i in range(len(links)):
                            new_flags = new_flags.replace(links_model[i], links[i])
                        final_text = final_text.replace(flags_model, new_flags)
                    else:
                        print("Fara links in flags model")
                        print("Problema: în modelul index2.html, în secțiunea <!-- FLAGS_1 --> nu există linkuri cu atributele așteptate.")
                        print("Soluție: copiază blocul de steaguri (FLAGS) dintr-un index2.html funcțional.")
                else:
                    print("Fara flags model in textul final")
                    print("Problema: în fișierul model nu există blocul comentat <!-- FLAGS_1 -->...<!-- FLAGS -->.")
                    print("Soluție: adaugă acest bloc dintr-o pagină model corectă.")
            else:
                print("Fara linkuri in flags.")
                print("Problema: în fișierul original, în blocul <!-- FLAGS_1 --> nu există niciun <a href=\"...\">.")
                print("Soluție: verifică HTML-ul de steaguri, adaugă linkurile lipsă sau repară tagurile rupte.")

            # STARS - PHP
            stars_php_pattern = re.compile(r'\$item_id = (.*?);')
            stars_php = re.findall(stars_php_pattern, text_html)
            stars_php_model = re.findall(stars_php_pattern, final_text)
            if len(stars_php) != 0:
                stars_php = stars_php[0]
                if len(stars_php_model) != 0:
                    stars_php_model = stars_php_model[0]
                    final_text = final_text.replace(stars_php_model, stars_php) # FACE REPLACE
                else:
                    print("No stars fisier model")
                    print("Problema: în fișierul model (index2.html) nu există linia PHP cu $item_id = ...; pentru stele.")
                    print("Soluție: copiază dintr-un fișier model funcțional linia sau blocul PHP responsabil de rating/stars.")
            else:
                print("No stars fisier original")
                print("Problema: în fișierul original nu există linia PHP de forma $item_id = ...; necesară pentru stele.")
                print("Soluție: adaugă sau corectează această linie la începutul fișierului, după modelul paginilor care afișează corect rating-ul.")

            # TITLE
            title_pattern = re.compile(r'<title>(.*?)</title>')
            text_title = re.findall(title_pattern, text_html)
            text_title = titlu_fallback(text_title, text_html, cale_fisier_html)
            text_title_model = re.findall(title_pattern, final_text)
            print("\n=== DEBUG META (CATEGORIE) ===")
            print("Fisier:", cale_fisier_html)
            print("TITLE original list:", text_title)
            print("TITLE model list:", text_title_model)
            if len(text_title) != 0 and len(text_title_model) != 0:
                text_title_val = text_title[0]
                text_title_model_val = text_title_model[0]
                print("TITLE original ales:", text_title_val)
                print("TITLE model ales:", text_title_model_val)
                if text_title_val != text_title_model_val:
                    print("Facem replace TITLE din model cu original.")
                else:
                    print("ATENTIE: TITLE original si model sunt identice, nu se schimba nimic.")
                final_text = replace_doar_in_head(final_text, text_title_model_val, text_title_val, 'TITLE', cale_fisier_html)
            else:
                print("Fisier html fara tag title SAU fara title in model: {}".format(cale_fisier_html))
                print("Problema: în fișierul original lipsește tagul <title>...</title> din <head> sau în model.")
                print("Soluție: deschide fișierul, caută secțiunea <head> și adaugă un <title>Titlul articolului</title> după modelul din index.html/index2.html.")

            # DESCRIPTION
            description_pattern = re.compile(r'<meta name="description" content="(.*?)">')
            text_description = re.findall(description_pattern, text_html)
            text_description_model = re.findall(description_pattern, final_text)
            print("DESCRIPTION original list:", text_description)
            print("DESCRIPTION model list:", text_description_model)
            if len(text_description) != 0 and len(text_description_model) != 0:
                text_description_val = text_description[0]
                text_description_model_val = text_description_model[0]
                print("DESCRIPTION original ales:", text_description_val)
                print("DESCRIPTION model ales:", text_description_model_val)
                if text_description_val != text_description_model_val:
                    print("Facem replace DESCRIPTION din model cu original.")
                else:
                    print("ATENTIE: DESCRIPTION original si model sunt identice, nu se schimba nimic.")
                final_text = replace_doar_in_head(final_text, text_description_model_val, text_description_val, 'DESCRIPTION', cale_fisier_html)
            else:
                print("Fisier html fara tag description SAU fara description in model: {}".format(cale_fisier_html))
                print("Problema: lipsește meta description: <meta name=\"description\" content=\"...\"> în original sau în model.")
                print("Soluție: adaugă în <head> un astfel de tag, copiat dintr-o pagină funcțională și adaptat pentru acest articol.")

            # CANONICAL
            canonical_pattern = re.compile(r'<link rel="canonical" href="(.*?)" />')
            text_canonical = re.findall(canonical_pattern, text_html)
            text_canonical = verifica_canonical(text_canonical, text_html, cale_fisier_html, "https://neculaifantanaru.com/", corecteaza=False)
            text_canonical_model = re.findall(canonical_pattern, final_text)
            print("CANONICAL original list:", text_canonical)
            print("CANONICAL model list:", text_canonical_model)
            if len(text_canonical) != 0 and len(text_canonical_model) != 0:
                text_canonical_val = text_canonical[0]
                text_canonical_model_val = text_canonical_model[0]
                print("CANONICAL original ales:", text_canonical_val)
                print("CANONICAL model ales:", text_canonical_model_val)
                if text_canonical_val != text_canonical_model_val:
                    print("Facem replace CANONICAL din model cu original.")
                else:
                    print("ATENTIE: CANONICAL original si model sunt identice, nu se schimba nimic.")
                final_text = replace_doar_in_head(final_text, text_canonical_model_val, text_canonical_val, 'CANONICAL', cale_fisier_html)
            else:
                print("Fisier html fara tag canonical SAU fara canonical in model: {}".format(cale_fisier_html))
                print("Problema: lipsește <link rel=\"canonical\" href=\"...\" /> din <head> în original sau în model.")
                print("Soluție: copiază un tag canonical corect dintr-o pagină similară și actualizează URL-ul la articolul curent.")

            # === VERIFICARE FINALA: fiecare articol din categorie are link-ul LUI la titlu si la buton ===
            h3_final_pattern = re.compile(r'<h3 class="font-weight-normal" itemprop="name"><a href="(.*?)" class="color-black">(.*?)</a></h3>')
            btn_final_pattern = re.compile(r'<a href="(.*?)" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink">read more</a>')
            h3_final = h3_final_pattern.findall(final_text)
            btn_final = btn_final_pattern.findall(final_text)
            probleme_link = 0
            linkuri_gresite = []
            for i in range(len(categ_link_title)):
                link_asteptat, titlu_asteptat = categ_link_title[i]
                link_asteptat = link_asteptat.split('"')[0]  # ex. href="...html" target="_new"
                link_h3 = h3_final[i][0] if i < len(h3_final) else None
                titlu_h3 = h3_final[i][1] if i < len(h3_final) else None
                link_btn = btn_final[i] if i < len(btn_final) else None
                if link_h3 != link_asteptat or link_btn != link_asteptat or titlu_h3 != titlu_asteptat:
                    probleme_link += 1
                    print("")
                    print("!!!!!!!!!! DEBUG LINK GRESIT IN CATEGORIE !!!!!!!!!!")
                    print("Fisier: {}".format(cale_fisier_html))
                    print("Articol #{}: {}".format(i, titlu_asteptat))
                    print("   link corect (din fisierul vechi): {}".format(link_asteptat))
                    print("   link pus la TITLU:               {}  (titlu: {})".format(link_h3, titlu_h3))
                    print("   link pus la READ MORE:           {}".format(link_btn))
                    print("Cauza probabila: un replace global (title/description/canonical/flags/stars) sau")
                    print("un placeholder din template_categorie.txt care coincide cu un link/text real.")
                    print("Efect: scriptul de imagini va lua poza din pagina gresita.")
                    linkuri_gresite.append((titlu_asteptat, link_h3, link_btn, link_asteptat))
            if len(linkuri_gresite) > 3:
                eroare(cale_fisier_html, "In pagina generata {} articole au link gresit (decalat). Primul: '{}' (titlu: {}; corect: {}).".format(
                    len(linkuri_gresite), linkuri_gresite[0][0], linkuri_gresite[0][1], linkuri_gresite[0][3]))
            else:
                for t_a, l_h3, l_btn, l_ok in linkuri_gresite:
                    eroare(cale_fisier_html, "In pagina generata, articolul '{}' are link gresit (titlu: {}, read more: {}; corect: {}).".format(t_a, l_h3, l_btn, l_ok))
            if probleme_link == 0:
                print("[OK] Verificare link-uri categorie: toate cele {} articole au link-ul corect la titlu si la buton.".format(len(categ_link_title)))
            else:
                print("[ATENTIE] {} articole cu link gresit in {}".format(probleme_link, cale_fisier_html))

            # ULTIMELE ARTICOLE - PĂSTREAZĂ TEMPLATE-UL DIN INDEX.HTML
            print("Template-ul 'Recent Post' din index.html păstrat cu articolele predefinite.")

        if len(articol_categorie_index2) == 0:
            print("Nu exista articol categorie in index2.html")
            print("Problema: în index2.html nu există blocul comentat <!-- ARTICOL START -->...<!-- ARTICOL FINAL --> pentru template-ul de categorie.")
            print("Soluție: copiază acest bloc dintr-un index2.html funcțional (site nou) și asigură-te că markerii de comentariu sunt identici.")
    else:
        # === citire fisier model - index.html ===
        text_html_model = read_text_from_file("e:\\Carte\\BB\\17 - Site Leadership\\alte\\Ionel Balauta\\Aryeht\\Task 1 - Traduce tot site-ul\\Doar Google Web\\Andreea\\Meditatii\\Sedinta 18\\index.html")
        # ARTICOL START - FINAL
        articol_pattern = re.compile(r'<!-- ARTICOL START -->([\s\S]*?)<!-- ARTICOL FINAL -->[\s\S]*?')
        text_articol = re.findall(articol_pattern, text_html)
        text_articol_model = re.findall(articol_pattern, text_html_model)
        if len(text_articol) != 0 and len(text_articol_model) != 0:
            text_articol = text_articol[0]
            text_articol_model = text_articol_model[0]
            text_html_model_1 = text_html_model.replace(text_articol_model, text_articol)
            final_text = text_html_model_1
        else:
            print("Fisier html fara ARTICOL START/FINAL: {}".format(cale_fisier_html))
            print("Problema: în fișierul original lipsesc markerii <!-- ARTICOL START --> și/sau <!-- ARTICOL FINAL -->.")
            print("Soluție: învelește conținutul articolului în acești doi markeri, după modelul din index.html (site vechi).")

        # TITLE
        title_pattern = re.compile(r'<title>(.*?)</title>')
        text_title = re.findall(title_pattern, text_html)
        text_title = titlu_fallback(text_title, text_html, cale_fisier_html)
        text_title_model = re.findall(title_pattern, text_html_model_1) # inseamna ca ai probleme la partea <!-- ARTICOL START --> ori lipseste, ori este scris gresit
        print("\n=== DEBUG META (ARTICOL SIMPLU) ===")
        print("Fisier:", cale_fisier_html)
        print("TITLE original list:", text_title)
        print("TITLE model list:", text_title_model)
        if len(text_title) != 0 and len(text_title_model) != 0:
            text_title_val = text_title[0]
            text_title_model_val = text_title_model[0]
            print("TITLE original ales:", text_title_val)
            print("TITLE model ales:", text_title_model_val)
            if text_title_val != text_title_model_val:
                print("Facem replace TITLE din model cu original.")
            else:
                print("ATENTIE: TITLE original si model sunt identice, nu se schimba nimic.")
            text_html_model_2 = replace_doar_in_head(text_html_model_1, text_title_model_val, text_title_val, 'TITLE', cale_fisier_html)
            final_text = text_html_model_2
        else:
            print("Fisier html fara tag title SAU fara title in model: {}".format(cale_fisier_html))
            print("Problema: în fișierul original sau în model lipsește tagul <title>...</title>.")
            print("Soluție: adaugă <title>...</title> în <head>, folosind ca exemplu o pagină generată corect.")

        # DESCRIPTION
        description_pattern = re.compile(r'<meta name="description" content="(.*?)">')
        text_description = re.findall(description_pattern, text_html)
        text_description_model = re.findall(description_pattern, text_html_model_2)
        print("DESCRIPTION original list:", text_description)
        print("DESCRIPTION model list:", text_description_model)
        if len(text_description) != 0 and len(text_description_model) != 0:
            text_description_val = text_description[0]
            text_description_model_val = text_description_model[0]
            print("DESCRIPTION original ales:", text_description_val)
            print("DESCRIPTION model ales:", text_description_model_val)
            if text_description_val != text_description_model_val:
                print("Facem replace DESCRIPTION din model cu original.")
            else:
                print("ATENTIE: DESCRIPTION original si model sunt identice, nu se schimba nimic.")
            text_html_model_3 = replace_doar_in_head(text_html_model_2, text_description_model_val, text_description_val, 'DESCRIPTION', cale_fisier_html)
            final_text = text_html_model_3
        else:
            print("Fisier html fara tag description SAU fara description in model: {}".format(cale_fisier_html))
            print("Problema: nu există meta description în fișierul original sau în model.")
            print("Soluție: adaugă <meta name=\"description\" content=\"...\"> în <head>, după modelul din index.html.")

        # CANONICAL
        canonical_pattern = re.compile(r'<link rel="canonical" href="(.*?)" />')
        text_canonical = re.findall(canonical_pattern, text_html)
        text_canonical = verifica_canonical(text_canonical, text_html, cale_fisier_html, "https://neculaifantanaru.com/", corecteaza=False)
        text_canonical_model = re.findall(canonical_pattern, text_html_model_3)  # ASTA INSEAMNA CA Tagul DESCRIPTION nu e inchis bine. Trebuie "> in loc de "/>
        print("CANONICAL original list:", text_canonical)
        print("CANONICAL model list:", text_canonical_model)
        if len(text_canonical) != 0 and len(text_canonical_model) != 0:
            text_canonical_val = text_canonical[0]
            text_canonical_model_val = text_canonical_model[0]
            print("CANONICAL original ales:", text_canonical_val)
            print("CANONICAL model ales:", text_canonical_model_val)
            if text_canonical_val != text_canonical_model_val:
                print("Facem replace CANONICAL din model cu original.")
            else:
                print("ATENTIE: CANONICAL original si model sunt identice, nu se schimba nimic.")
            text_html_model_4 = replace_doar_in_head(text_html_model_3, text_canonical_model_val, text_canonical_val, 'CANONICAL', cale_fisier_html)
            final_text = text_html_model_4
        else:
            print("Fisier html fara tag canonical SAU fara canonical in model: {}".format(cale_fisier_html))
            print("Problema: nu există link rel=\"canonical\" nici în fișierul original, nici în model.")
            print("Soluție: adaugă <link rel=\"canonical\" href=\"URL-articol\" /> în <head>, copiat dintr-o pagină corectă.")


        if '<section class="webinar-content">' in text_articol:
            title = re.search(r'<h1 class="den_webinar"[^>]*>(.*?)</h1>', text_articol).group(1)
            date = re.search(r'<p class="alertHd">Înregistrarea prezentării din data de (.*?)</p>', text_articol).group(1)
            day, month, year = date.split()
            date = f"On {month} {day}, {year}"
            is_webinar_index = os.path.basename(cale_fisier_html) == 'webinarii.html'
            body = re.sub(r'<h1 class="den_webinar"([^>]*)>(.*?)</h1>',
                          r'<h2 class="den_webinar"\1>\2</h2>' if is_webinar_index else '',
                          text_articol, count=1)
            final_text = text_html_model_4.replace(text_articol, body, 1)
            final_text = re.sub(
                r'(<h1 class="custom-h1" itemprop="name">).*?(</h1>)',
                lambda m: m[1] + ('Webinarii' if is_webinar_index else title) + m[2], final_text, count=1)
            final_text = re.sub(
                r'(<!--STARTDATES-->.*?<a[^>]*>).*?(</a>)',
                lambda m: m[1] + date + m[2], final_text, count=1, flags=re.S)
            final_text = re.sub(
                r'<a href="[^"]*" title="[^"]*" class="color-green font-weight-600 mx-1 meta-category">[^<]*</a>',
                '<a href="webinarii.html" title="Webinarii" class="color-green font-weight-600 mx-1 meta-category">Webinarii</a>',
                final_text, count=1)
            final_text = re.sub(
                r'<meta property="og:image(?::(?:width|height))?"[^>]*>\s*', '', final_text)
            webinar_image = re.findall(r'<meta property="og:image(?::(?:width|height))?"[^>]*>', text_html)
            final_text = final_text.replace('</head>', '\n'.join(webinar_image) + '\n</head>', 1)
        else:
            # remove DIV tag and TABLE tag
            text_articol_model = re.findall(articol_pattern, text_html_model_4)
            text_articol_model_old = text_articol_model[0]
            text_articol_model = text_articol_model[0]
            # Eliminăm DOAR wrapper-ul <div align="justify"> care învelește articolul vechi,
            # NU toate tag-urile </div> din blocul articolului (altfel stricăm layout-ul coloanelor)
            text_articol_model = text_articol_model.replace('<div align="justify">', '', 1)
            # Închidere specifică pentru wrapper-ul de mai sus: secvența <!-- SASA-2 --> urmată de </div>
            text_articol_model = re.sub(r'<!-- SASA-2 -->\s*</div>', r'<!-- SASA-2 -->', text_articol_model, count=1)

            table_pattern = re.compile(r'<table[\s\S]*?</table>')
            text_table = re.findall(table_pattern, text_articol_model)
            if len(text_table) != 0:
                text_table = text_table[0]
                text_articol_model = text_articol_model.replace(text_table, '')
                text_html_model_5 = text_html_model_4.replace(text_articol_model_old, text_articol_model)
                final_text = text_html_model_5
            else:
                print("No text table")
                print("Observație: în articol nu există niciun <table>...</table> de eliminat; dacă te așteptai să fie, verifică dacă tagurile <table> sunt închise corect.")

            # schimbare tag-uri ARTICLE TITLE
            article_title_pattern = re.compile(r'<h1 class="den_articol" itemprop="name">(.*?)</h1>') # site vechi
            article_title = re.findall(article_title_pattern, text_articol_model_old)
            if len(article_title) != 0:
                article_title = article_title[0]
                h3_title_pattern = re.compile(r'<h1 class="custom-h1" itemprop="name">(.*?)</h1>')
                h3_title = re.findall(h3_title_pattern, text_html_model_5)
                if len(h3_title) != 0:
                    h3_title = h3_title[0]
                    text_html_model_6 = text_html_model_5.replace(h3_title, article_title)
                    final_text = text_html_model_6
                else:
                    print("No h3 title.")
                    print("În index.html lipsește titlul h1.custom-h1 cu itemprop=name.")
            else:
                print("Nu gaseste titlul articolului in tagul H3.")
                print("Problema: în articolul vechi nu există <h1 class=\"den_articol\" itemprop=\"name\">Titlu</h1>.")
                print("Soluție: adaugă acest <h1> sau verifică dacă regex-ul pentru titlu se potrivește cu structura reală din fișier.")

                #UnboundLocalError: cannot access local variable 'text_html_model_6' where it is not associated with a value
                #  DACA AI EROAREA ASTA INSEAMNA CA AI PROBLEME IN FISIERUL index.html la tagul H3 sau H1

            # schimbare DATE
            date_pattern = re.compile(r'<td class="text_dreapta">(.*?),\s+in\s+<a')
            date = re.findall(date_pattern, text_articol_model_old)
            if len(date) != 0:
                date = date[0]
                # MODIFICARE 09/03
                date_section_pattern = re.compile(r'<!--STARTDATES-->([\s\S]*?)<!--FINNISHDATES-->')
                date_section = re.findall(date_section_pattern, text_html_model_6)
                if len(date_section) > 0:
                    date_section = date_section[0]
                    date_pattern_model = re.compile(r'<a href="javascript:void\(0\)" class="color-black">(.*?)</a>')
                    date_model = re.findall(date_pattern_model, date_section)
                    if len(date_model) != 0:
                        date_model = date_model[0]
                        text_html_model_7 = text_html_model_6.replace(date_model, date)
                        final_text = text_html_model_7
                    else:
                        print('No date in model.')
                        print("Problema: în secțiunea <!--STARTDATES--><!--FINNISHDATES--> din model nu există linkul cu data (<a class=\"color-black\">...).")
                        print("Soluție: copiază structura de dată dintr-un index.html funcțional.")
                else:
                    print("No date section: <!--STARTDATES--><!--FINNISHDATES-->")
                    print("Problema: în model nu există deloc comentariile <!--STARTDATES--> și <!--FINNISHDATES-->.")
                    print("Soluție: adaugă acest bloc de date dintr-un fișier model corect.")
            else:
                print("No date.")
                print("Problema: în articolul vechi nu există data în <td class=\"text_dreapta\">... , in <a ...>Categoria</a>.")
                print("Soluție: verifică și completează manual data în structura așteptată.")

            # schimbare SECTION
            section_pattern_model = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\" class="color-green font-weight-600 mx-1 meta-category">(.*?)</a>')
            section_model = re.findall(section_pattern_model, text_html_model_7) #  VEZI ca ai un Spatiu GOL la DATA, sau Incerci sa rulezi codul dintr-o pagina aflata in Principal 2022, in loc de pagin din Website Vechi
       # daca da aici eroare, inseamna ca nu ai pus unde trebuie  <!--STARTDATES--><!--FINNISHDATES-->
            # print(section_model)
            if len(section_model) != 0:
                section_model = section_model[0]
                section_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\" class="external" rel="category tag">(.*?)</a>') # site vechi
                section = re.findall(section_pattern, text_articol_model_old)
                if len(section) != 0:
                    section = section[0]
                    # Limitează înlocuirea la linkul articolului, fără a modifica meniul.
                    text_html_model_10 = section_pattern_model.sub(
                        lambda m: f'<a href="{section[0]}" title="{section[1]}" class="color-green font-weight-600 mx-1 meta-category">{section[2].strip()}</a>',
                        text_html_model_7, count=1)
                    final_text = text_html_model_10
                else:
                    print("No section.")
                    print("Problema: în articolul vechi nu există linkul de categorie cu clasa \"external\" și rel=\"category tag\".")
                    print("Soluție: verifică <td class=\"text_dreapta\"> și adaugă linkul de categorie după modelul paginilor corecte.")
            else:
                print("No section model.")
                print("Problema: în model (site nou) nu există linkul de categorie cu clasa \"color-green font-weight-600 mx-1\" și id=\"hidden\".")
                print("Soluție: copiază structura acestui link dintr-un index.html funcțional.")

        # schimbare CATEGORIES
        # preluare lista fisier html din c:\Folder1\fisiere_html\
        lista_pattern = re.compile(r'<ul id="sidebarNavigation">([\s\S]*?)</ul>')
        lista = re.findall(lista_pattern, text_html)
        if len(lista) != 0:
            lista = lista[0]
            elemente_lista_pattern = re.compile(r'<li><a href=\"(.*?)\" title=\"(.*?)\">(.*?) \((.*?)\)</a></li>')
            elemente_lista = re.findall(elemente_lista_pattern, lista)
            if elemente_lista:
                categories_pattern = re.compile(r'<!-- Categories -->([\s\S]*?)<!-- BOOKS START -->')
                categories = re.findall(categories_pattern, final_text)
                if len(categories) != 0:
                    categories_section = categories[0]
                    template_category = read_text_from_file('C:\\Folder1\\category-name.txt')

                    # Match complete div blocks - pattern matches from <div class="categories-name"> to its closing </div>
                    # The pattern uses non-greedy match but ensures we get the complete block by matching until </div> followed by newline or next <div
                    elemente_lista_model_full_pattern = re.compile(r'<div class="categories-name">.*?</div>', re.DOTALL)
                    elemente_lista_model_full = elemente_lista_model_full_pattern.findall(categories_section)

                    # Helper function to normalize text for comparison
                    def normalize_text_for_match(text):
                        """Normalizează textul pentru comparație (înlocuiește entitățile HTML și spațiile)"""
                        if not text:
                            return ""
                        text = text.strip()
                        # Normalizează entitățile HTML comune (identic cu Update Categorii Numere.py)
                        replacements = {
                            '&#351;': 'ş', '&#350;': 'Ş',
                            '&#259;': 'ă', '&#258;': 'Ă',
                            '&#226;': 'â', '&#194;': 'Â',
                            '&#238;': 'î', '&#206;': 'Î',
                            '&#355;': 'ţ', '&#354;': 'Ţ',
                            '&#730;': '˚',
                            '&plus;': '+',
                            'ș': 'ş', 'Ș': 'Ş',
                            'ț': 'ţ', 'Ț': 'Ţ',
                        }
                        for old, new in replacements.items():
                            text = text.replace(old, new)
                        # Normalizează spațiile multiple
                        text = ' '.join(text.split())
                        return text

                    # Create a dictionary mapping normalized category names to their data for easier lookup
                    elemente_dict = {}
                    for elem in elemente_lista:
                        # Normalize category name for matching
                        cat_name = normalize_text_for_match(elem[2])
                        elemente_dict[cat_name] = elem

                    # Replace categories by matching category names, not positions
                    for div_block in elemente_lista_model_full:
                        # Extract category name and number from the div block
                        cat_name_pattern = re.compile(r'<i class="fa fa-angle-right font-14 color-blue mr-1"></i>\s*([^<]+?)\s*<span>(\d+)</span>', re.DOTALL)
                        cat_match = cat_name_pattern.search(div_block)
                        if cat_match:
                            cat_name_in_div = normalize_text_for_match(cat_match.group(1))
                            number_in_div = cat_match.group(2)  # Păstrăm numărul din index.html/index2.html
                            # Find matching category in elemente_lista
                            if cat_name_in_div in elemente_dict:
                                elem = elemente_dict[cat_name_in_div]
                                new_template_category = template_category
                                a_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\">')
                                a = re.findall(a_pattern, new_template_category)[0]
                                p_pattern = re.compile(r'<p class="font-16 color-grey text-capitalize"><i class="fa fa-angle-right font-14 color-blue mr-1"></i> (.*?) <span>(.*?)</span> </p>')
                                p = re.findall(p_pattern, new_template_category)[0]
                                new_template_category = new_template_category.replace(a[0], elem[0])
                                new_template_category = new_template_category.replace(a[1], elem[1])
                                new_template_category = new_template_category.replace(p[0], elem[2])
                                # Păstrăm numărul din div_block (din index.html/index2.html), nu din fișierul original
                                new_template_category = new_template_category.replace(f'<span>{p[1]}</span>', f'<span>{number_in_div}</span>')
                                # Replace the entire div block in the categories section (only first occurrence)
                                categories_section = categories_section.replace(div_block, new_template_category, 1)

                    # Replace the entire categories section back into final_text
                    final_text = final_text.replace(categories[0], categories_section)
                    # print("==========================")
                    # print(final_text)
                else:
                    print("No categories + books start")
                    print("Problema: în modelul index.html nu există blocul <!-- Categories -->...<!-- BOOKS START -->.")
                    print("Soluție: adaugă această secțiune de categorii copiată dintr-o pagină funcțională.")
            else:
                print("Niciun element <li>.")
                print("Problema: în <ul id=\"sidebarNavigation\"> nu există elemente <li> cu linkuri de categorie.")
                print("Soluție: completează lista de categorii în fișierul original, după modelul unei pagini corecte.")
        else:
            print("Tag <ul> gol.")
            print("Problema: lipsește complet <ul id=\"sidebarNavigation\">...</ul> din articolul vechi.")
            print("Soluție: copiază această structură dintr-un fișier HTML care are sidebarul de categorii.")

        # Shimbare LINK-URI FLAGS
        text_html_model_15 = final_text
        flags_pattern = re.compile(r'<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->')
        flags = re.findall(flags_pattern, text_html)
        if len(flags) != 0:
            flags = flags[0]
            links_pattern = re.compile(r'<a href=\"(.*?)\">')
            links = re.findall(links_pattern, flags)
            if len(links) != 0:
                # print("Links: ", links)
                flags_model = re.findall(flags_pattern, final_text)
                if len(flags_model) != 0:
                    flags_model = flags_model[0]
                    # print("Flags: ", flags_model)
                    links_pattern_model = re.compile(r'<li><a cunt_code=\"\+\d+\" href=\"(.*?)\">')
                    links_model = re.findall(links_pattern_model, flags_model)
                    # print(links_model)
                    if len(links_model) != 0:
                        targets = iter(links)
                        new_flags = links_pattern_model.sub(
                            lambda m: m[0].replace(m[1], next(targets, m[1])), flags_model)
                        final_text = text_html_model_15 = final_text.replace(flags_model, new_flags, 1)
                    else:
                        print("Fara links in flags model")
                else:
                    print("Fara links in flags model")
            else:
                print("Fara linkuri in flags.")
        else:
            print("Fara flags in articol original.")

        # STARS - PHP
        stars_php_pattern = re.compile(r'\$item_id = (.*?);')
        stars_php = re.findall(stars_php_pattern, text_html)
        stars_php_model = re.findall(stars_php_pattern, text_html_model_15)
        if len(stars_php) != 0:
            stars_php = stars_php[0]
            if len(stars_php_model) != 0:
                stars_php_model = stars_php_model[0]
                text_html_model_16 = text_html_model_15.replace(
                        '$item_id = ' + stars_php_model + ';', '$item_id = ' + stars_php + ';', 1
                    ).replace('rw-urid-' + stars_php_model + '"', 'rw-urid-' + stars_php + '"', 1)
                final_text = text_html_model_16
            else:
                print("No stars fisier model")
        else:
            print("No stars fisier original")  #  lipseste $item_id = la inceputul fisierului

        # ULTIMELE ARTICOLE - PĂSTREAZĂ TEMPLATE-UL DIN INDEX.HTML
        print("Template-ul 'Recent Post' din index.html păstrat cu articolele predefinite.")

    if not articol_categorie and 'class="rw-ui-container' in final_text:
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
    final_text = final_text.replace('btn-hvr-pink">read more</a>', 'btn-hvr-pink">Citește mai departe</a>')
    file_path = cale_fisiere_gata + "\\" + os.path.basename(cale_fisier_html)
    write_to_file(final_text, file_path)
    print("Scriere efectuata cu succes.")




def text_de_umplutura(cale_fisier_html):
    """
    Returneaza textul de umplutura gasit in <head> (ex. "GATAAAAAAAA", "Lorem ipsum"), sau None.
    Astfel de fisiere (pagini neterminate / utilitare) sunt ignorate de script.
    """
    try:
        text = read_text_from_file(cale_fisier_html)
    except Exception:
        return None
    poz = text.lower().find('<body')
    head = text[:poz if poz != -1 else len(text)]
    valori = re.findall(r'<title>([\s\S]*?)</title>', head)
    valori += re.findall(r'<meta name="description" content="(.*?)"', head)
    valori += re.findall(r'"(?:headline|name|description)"\s*:\s*"([^"\r\n]*)', head)
    for v in valori:
        if re.search(r'([A-Za-z])\1{5,}', v) or 'lorem ipsum' in v.lower():
            return v.strip()[:60]
    return None

def creare_fisiere_html(cale_folder_html, cale_fisiere_gata):
    """
    Functia itereaza printr-un folder care contine fisiere txt si creeaza fisiere html corespunzatoare
    """
    count = 0

    fisiere_de_ignorat = [
        "webinar-a-black-square-into-the-dazzling-white.html",
        "webinar-a-king-for-my-kingdom.html",
        "webinar-convince-me-that-you-are-alive.html",
        "webinar-in-emptiness-is-hidden-the-fullness.html",
        "webinars.html",
        "webinar-the-circle-that-closes-all-senses.html",
        "webinar-the-dirigible-progress-of-leadership.html",
        "webinar-the-distinctive-color-of-leadership.html",
        "webinar-the-impetus-towards-excellence.html",
        "webinar-the-man-who-made-the-june-26.html",
        "webinar-the-mystery-of-leadership.html",
        "webinar-the-narrow-corridor-towards-the-heights-of-perfection.html",
        "webinar-the-road-of-truth.html",
        "webinar-the-sweet-source-of-perfection.html",
        "webinar-the-too-narrow-ladder-of-leadership.html",
        "webinar-the-unitary-whole-of-leadership.html",
        "webinar-the-weak-construction-of-leadership.html",
        "directory.html",
        "Python - EXEMPLU EXAMPLE.html",
        "python-PROBA-EXEMPLU.html",
        "parteneri.html",
        "y_key_e479323ce281e459.html",
        "search.html"
    ]

    for f in os.listdir(cale_folder_html):
        if f.endswith('.html'):
            if f in fisiere_de_ignorat:
                print(f"Ignorăm fișierul: {f}")
                continue
            cale_fisier_html = cale_folder_html + "\\" + f
            umplutura = text_de_umplutura(cale_fisier_html)
            if umplutura:
                print("[IGNORAT] {} - contine text de umplutura in <head>: '{}' (pagina neterminata / utilitara).".format(f, umplutura))
                continue
            print("FISIER CURENT: ", cale_fisier_html)
            try:
                copiaza_continut_html(cale_fisier_html, cale_fisiere_gata)
            except Exception as e:
                import traceback
                traceback.print_exc()
                print("!!!!!!!!!! EROARE NEPREVAZUTA la {}: {}: {} - fisierul a fost sarit !!!!!!!!!!".format(f, type(e).__name__, e))
                eroare(cale_fisier_html, "Eroare neprevazuta {}: {} - fisierul a fost sarit.".format(type(e).__name__, e))
                FISIERE_CU_PROBLEME.append((cale_fisier_html, "{}: {}".format(type(e).__name__, e)))
            count += 1
        else:
            continue
    print("Numarul de fisiere modificate: ", count)
    if FISIERE_CU_PROBLEME:
        print("")
        print("==================== FISIERE SARITE ({}) ====================".format(len(FISIERE_CU_PROBLEME)))
        for cale, motiv in FISIERE_CU_PROBLEME:
            print(" - {}".format(cale))
            print("      {}".format(motiv))
        print("Vezi mai sus blocurile '!!!!!!!!!! DEBUG STRUCTURA FISIER' pentru detalii si solutie.")
        print("=============================================================")
        sys.exit(1)  # .bat-ul scrie eroarea in errors_*.log

def main():
    creare_fisiere_html("C:\\Folder1\\fisiere_html", "C:\\Folder1\\fisiere_gata")

if __name__ == '__main__':
    main()
