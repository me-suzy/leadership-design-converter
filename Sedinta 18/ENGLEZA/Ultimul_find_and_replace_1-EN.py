
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import os
import re
from datetime import datetime

# Dictionar pentru conversia lunilor din română în engleză
months_ro_to_en = {
    "ianuarie": "January", "februarie": "February", "martie": "March", "aprilie": "April",
    "mai": "May", "iunie": "June", "iulie": "July", "august": "August",
    "septembrie": "September", "octombrie": "October", "noiembrie": "November", "decembrie": "December"
}

def extract_date(content):
    date_match = re.search(r'On (\w+ \d+, \d{4})', content)
    if date_match:
        date_str = date_match.group(1)
        for ro_month, en_month in months_ro_to_en.items():
            if ro_month in date_str.lower():
                date_str = date_str.lower().replace(ro_month, en_month.title())
                break
        try:
            date_obj = datetime.strptime(date_str, '%B %d, %Y')
            return date_obj.strftime('%Y-%m-%d')
        except ValueError:
            print(f"Eroare la parsarea datei: {date_str}")
            return None
    else:
        print("Expresia regulată nu a găsit data!")
    return None

def has_existing_structure(content):
    return re.search(r'<article class="blog-box heading-space-half">', content) is not None

def debug_show_content_around(content, search_text, context_chars=200):
    """Afiseaza continutul din jurul unei cautari cu mai mult context."""
    pos = content.find(search_text)
    if pos >= 0:
        start = max(0, pos - context_chars)
        end = min(len(content), pos + len(search_text) + context_chars)
        context = content[start:end]
        print(f"        [DEBUG] Gasit '{search_text}' la pozitia {pos}:")
        print(f"        [DEBUG] Context: ...{context}...")
        print(f"        [DEBUG] ---")
    else:
        print(f"        [DEBUG] NU am gasit '{search_text}'")

def normalize_lead_tags(content):
    """Normalizează toate lead-urile la formatul H2 cu <em>"""
    modifications = []

    # Pattern 1: <h3 class="text_obisnuit2"> → <h2 class="text_obisnuit2"><em>
    # DOAR dacă nu există deja un <h2 class="text_obisnuit2"> în articol
    # (pentru a nu converti înapoi instanțele care ar trebui să rămână <h3>)
    if '<h3 class="text_obisnuit2"><em>' in content and '<h2 class="text_obisnuit2">' not in content:
        content = content.replace('<h3 class="text_obisnuit2"><em>', '<h2 class="text_obisnuit2"><em>', 1)
        content = content.replace('</em></h3>', '</em></h2>', 1)
        modifications.append("h3_em_to_h2")

    # Pattern 2: <h3 class="text_obisnuit2"> fără <em> → <h2 class="text_obisnuit2"><em>
    # DOAR dacă nu există deja un <h2 class="text_obisnuit2"> în articol
    # (pentru a nu converti înapoi instanțele care ar trebui să rămână <h3>)
    # CAUTĂ PRIMUL H3 DUPĂ "ARTICOL START", NU articleBody
    if '<h2 class="text_obisnuit2">' not in content:
        pattern_h3 = r'(<!-- ARTICOL START -->[\s\S]*?)<h3 class="text_obisnuit2">(.*?)</h3>'
        if re.search(pattern_h3, content):
            def replace_h3(match):
                before = match.group(1)
                lead_text = match.group(2)
                if not lead_text.strip().startswith('<em>'):
                    return f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
                else:
                    return f'{before}<h2 class="text_obisnuit2">{lead_text}</h2>'
            content = re.sub(pattern_h3, replace_h3, content, count=1)
            modifications.append("h3_to_h2_em")

    # Pattern 3: <p class="text_obisnuit"><em><span class="text_obisnuit2">
    pattern_p_span = r'(<!-- ARTICOL START -->[\s\S]*?)<p class="text_obisnuit"><em><span class="text_obisnuit2">(.*?)</span></em></p>'
    if re.search(pattern_p_span, content):
        def replace_p_span(match):
            before = match.group(1)
            lead_text = match.group(2)
            return f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
        content = re.sub(pattern_p_span, replace_p_span, content, count=1)
        modifications.append("p_span_to_h2")

    # Pattern 4: <h2 class="text_obisnuit2"> fără <em>
    pattern_h2_no_em = r'(<!-- ARTICOL START -->[\s\S]*?)<h2 class="text_obisnuit2">(?!<em>)(.*?)</h2>'
    if re.search(pattern_h2_no_em, content):
        def replace_h2_no_em(match):
            before = match.group(1)
            lead_text = match.group(2)
            if not lead_text.strip().startswith('<em>'):
                return f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
            else:
                return f'{before}<h2 class="text_obisnuit2">{lead_text}</h2>'
        content = re.sub(pattern_h2_no_em, replace_h2_no_em, content, count=1)
        modifications.append("h2_add_em")

    return content, modifications

def repair_unclosed_article_body(content):
    """
    Daca exista <div itemprop="articleBody"> dar nu e inchis inainte de
    <!-- ARTICOL FINAL -->, Bootstrap include sidebar-ul in acel div si
    Search Box ajunge jos. Insereaza </div> lipsa (o singura data).
    """
    mods = []
    if '<div itemprop="articleBody">' not in content or '<!-- ARTICOL FINAL -->' not in content:
        return content, mods
    if re.search(r'</div>\s*<!-- ARTICOL FINAL -->', content):
        return content, mods
    new_content = re.sub(
        r'(\s*)(<!-- ARTICOL FINAL -->)',
        r'\1            </div>\n\1\2',
        content,
        count=1,
    )
    if new_content != content:
        mods.append("articleBodyClose")
    return new_content, mods

def process_html_file_smart(file_path):
    """Procesează DOAR modificările care nu au fost deja făcute."""
    print(f"\n[DEBUG] === PROCESARE SMART: {os.path.basename(file_path)} ===")

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        if '<!-- CHATGPT-DESIGN-2026 -->' in content:
            print("    [SKIP] Pagina are deja designul 2026.")
            return
        print(f"    [DEBUG] Continut citit: {len(content)} caractere")

        modifications_made = []
        original_len = len(content)

        # ===== NORMALIZARE LEAD-URI (ÎNTOTDEAUNA, CHIAR DACĂ ARE STRUCTURA) =====
        print(f"\n    [DEBUG] 0. NORMALIZARE LEAD-URI...")
        content, lead_mods = normalize_lead_tags(content)
        if lead_mods:
            print(f"        [DEBUG] Lead normalizat: {', '.join(lead_mods)}")
            modifications_made.extend(lead_mods)

        content, ab_repair = repair_unclosed_article_body(content)
        if ab_repair:
            print(f"        [DEBUG] Reparat articleBody (inchidere lipsa): {', '.join(ab_repair)}")
            modifications_made.extend(ab_repair)

        # ===== VERIFICARE STRUCTURA (DUPĂ NORMALIZARE) =====
        if has_existing_structure(content):
            print(f"    [DEBUG] Fisierul are deja structura dorita (article class)")
            # Dacă am făcut normalizări lead, salvează și ieși
            if modifications_made:
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(content)
                print(f"    [DEBUG] Fisierul salvat cu normalizare lead-uri: {', '.join(modifications_made)}")
                return "updated"
            else:
                print(f"    [DEBUG] Nicio modificare necesară")
                return "existing_structure"

        # ===== CONTINUĂ DOAR DACĂ NU ARE STRUCTURA =====

        # ===== 1. DATEREPUBLISHED - DOAR DACA NU EXISTA =====
        print(f"\n    [DEBUG] 1. Verificare datePublished...")
        published_date = extract_date(content)
        if published_date:
            meta_tag = f'<meta itemprop="datePublished" content="{published_date}">'
            if meta_tag in content:
                print(f"        [DEBUG] Meta datePublished DEJA EXISTA - SKIP")
            elif "<!--STARTDATES-->" in content:
                print(f"        [DEBUG] Adaugam meta datePublished")
                content = re.sub(
                    r'(<!--STARTDATES-->)',
                    f'\\1\n{meta_tag}',
                    content
                )
                modifications_made.append("datePublished")
            else:
                print(f"        [DEBUG] Nu am gasit <!--STARTDATES-->")
        else:
            print(f"        [DEBUG] Nu am gasit data")

        # ===== 2. PRODUCT -> BLOGPOSTING - DOAR DACA E PRODUCT =====
        print(f"\n    [DEBUG] 2. Verificare Product schema...")
        if 'itemtype="https://schema.org/Product"' in content:
            print(f"        [DEBUG] Gasit Product - il schimbam cu BlogPosting")
            content = re.sub(
                r'(<div class="news_desc" itemscope itemtype="https://schema.org/Product">)',
                '                            <div class="news_desc" itemscope itemtype="https://schema.org/BlogPosting">\n'
                '                            <article>\n'
                '                                <header>',
                content
            )
            modifications_made.append("BlogPosting")
        elif 'itemtype="https://schema.org/BlogPosting"' in content:
            print(f"        [DEBUG] Deja BlogPosting - SKIP")
        else:
            print(f"        [DEBUG] Nu am gasit schema Product")

        # ===== 3. ITEMPROP IMAGE - DOAR DACA NU EXISTA =====
        print(f"\n    [DEBUG] 3. Verificare itemprop image...")
        if 'itemprop="image"' in content:
            print(f"        [DEBUG] Itemprop image DEJA EXISTA - SKIP")
        else:
            img_pattern = r'<img src="[^"]*" alt="[^"]*" class="img-responsive"'
            if re.search(img_pattern, content):
                print(f"        [DEBUG] Adaugam itemprop image")
                content = re.sub(
                    r'(<img src="[^"]*" alt="[^"]*" class="img-responsive")>',
                    r'\1 itemprop="image">',
                    content
                )
                modifications_made.append("image")
            else:
                print(f"        [DEBUG] Nu am gasit img-responsive")

        # ===== 4. ARTICLE BODY - DOAR DACA NU EXISTA =====
        # IMPORTANT: trebuie inchis </div> inainte de <!-- ARTICOL FINAL -->; altfel
        # coloana Bootstrap (Search Box, sidebar) este "inghitita" in div-ul deschis
        # si apare la baza paginii.
        print(f"\n    [DEBUG] 4. Verificare articleBody...")
        if '<div itemprop="articleBody">' in content:
            print(f"        [DEBUG] ArticleBody DEJA EXISTA - SKIP (reparatie deja rulata la pasul 0)")
        elif "<!-- ARTICOL START -->" in content and "<!-- ARTICOL FINAL -->" in content:
            print(f"        [DEBUG] Adaugam articleBody (deschidere + inchidere)")
            content = re.sub(
                r'(<!-- ARTICOL START -->)',
                r'\1\n\n            <div itemprop="articleBody">',
                content,
                count=1,
            )
            content = re.sub(
                r'(\s*)(<!-- ARTICOL FINAL -->)',
                r'\1            </div>\n\1\2',
                content,
                count=1,
            )
            modifications_made.append("articleBody")
        elif "<!-- ARTICOL START -->" in content:
            print(f"        [DEBUG] ARTICOL START fara ARTICOL FINAL - nu adaugam articleBody")
        else:
            print(f"        [DEBUG] Nu am gasit ARTICOL START")

        # Stage 4 closes articleBody. Close the other two wrappers for the
        # self-contained webinar markup so the sidebar stays in its own column.
        before_article, start_marker, remainder = content.partition('<!-- ARTICOL START -->')
        article_body, end_marker, after_article = remainder.partition('<!-- ARTICOL FINAL -->')
        if end_marker and '<section class="webinar-content">' in article_body:
            if before_article.rfind('<header>') > before_article.rfind('</header>'):
                before_article += '                                </header>\n'
                modifications_made.append("webinar_header")
            if not article_body.rstrip().endswith('</article>'):
                article_body += '                            </article>\n'
                modifications_made.append("webinar_article")
            content = before_article + start_marker + article_body + end_marker + after_article

        # ===== 5. ARTICLE END - ANALIZA DETALIATA =====
        # ATENTIE: blocul de mai jos modifica structura de inchidere a articolului
        # (</div> + </article> inainte de <!-- ARTICOL FINAL -->). Pentru ca
        # a influentat afisarea meniului din dreapta ("Cele Mai Citite", "Categories"),
        # l-am dezactivat complet. Daca vrei sa il refolosesti, decomenteaza-l.
        #
        # print(f"\n    [DEBUG] 5. ANALIZA DETALIATA ARTICLE END...")
        # if "<!-- ARTICOL FINAL -->" in content:
        #     ...
        # else:
        #     print(f"        [DEBUG] Nu am gasit <!-- ARTICOL FINAL -->")

        # ===== 6. HEADER CLOSE - DOAR DACA NU SUNT DEJA MULTIPLE =====
        # Similar, inchiderea automata a <header>-ului poate afecta layout-ul,
        # asa ca o lasam dezactivata pentru a nu strica meniul din sidebar.
        #
        # print(f"\n    [DEBUG] 6. Verificare header close...")
        # header_count = content.count('</header>')
        # print(f"        [DEBUG] Numar </header> actual: {header_count}")
        # if header_count >= 2:
        #     print(f"        [DEBUG] Deja sunt suficiente </header> - SKIP")
        # elif re.search(r'<!--FINNISHDATES-->', content):
        #     print(f"        [DEBUG] Adaugam header close")
        #     content = re.sub(
        #         r'(<!--FINNISHDATES-->.*?</div>)',
        #         r'\1\n                                </header>',
        #         content,
        #         flags=re.DOTALL
        #     )
        #     modifications_made.append("header")
        # else:
        #     print(f"        [DEBUG] Nu am gasit FINNISHDATES")

        # ===== 7-11. CELELALTE MODIFICARI (sigure) =====
        print(f"\n    [DEBUG] 7-11. Modificari minore...")

        # 7. Eliminare p gol
        p_before = content.count('<p align="justify" class="text_obisnuit style3"> </p>')
        content = re.sub(r'<p align="justify" class="text_obisnuit style3"> </p>\n?', '', content)
        p_after = content.count('<p align="justify" class="text_obisnuit style3"> </p>')
        if p_before != p_after:
            modifications_made.append("emptyP")

        # 8. Eliminare </a></a>
        double_a_before = content.count('</a></a>')
        content = re.sub(r'</a></a>', '</a>', content)
        double_a_after = content.count('</a></a>')
        if double_a_before != double_a_after:
            modifications_made.append("doubleA")

        # 9. Float container stars
        if '<div class="float-container-stars">' in content:
            print(f"        [DEBUG] Inlocuim float-container-stars")
            content = re.sub(
                r'<div class="float-container-stars">\s*?'
                r'<div class="float-child">\s*?'
                r'<div class="sharethis-inline-share-buttons"></div>\s*?'
                r'</div>\s*?'
                r'<div class="float-child">\s*?'
                r'<!-- STARS R -->\s*?'
                r'<div\s*?class="rw-ui-container rw-class-\<\?php echo \$rating_class \?\> rw-urid-\<\?php echo \$item_id \?\>">\s*?'
                r'</div>\s*?'
                r'<!-- STARS R2 -->\s*?'
                r'</div>\s*?'
                r'</div>',
                '                                <div style="height: 40px; clear: both; display: block;"></div>',
                content,
                flags=re.DOTALL
            )
            modifications_made.append("stars")

        # 10-11. Ghilimele
        content = re.sub(r'&bdquo; ', '„', content)
        content = re.sub(r'„ ', '„', content)
        # corectare spatii in jurul ghilimelelor sus-puse
        content = re.sub(r' ”,', '”,', content)

        # ===== 12. MOTTO =====
        print(f"\n    [DEBUG] 12. Motto (nu se schimba nimic)...")

        # ===== 13. CATEGORIES =====
        print(f"\n    [DEBUG] 13. Categories... (dezactivat - nu mai modificam meniul de categorii)")
        # Sectiunea de mai jos a fost dezactivata pentru a nu mai modifica
        # structura meniului de categorii / sidebar (Cele mai citite, Categories, search bar).
        # Daca doresti din nou sa elimini 'd-none d-md-block', decomenteaza liniile urmatoare,
        # stiind ca poate afecta afisarea meniului pe desktop/mobile.
        # if 'categories-container d-none d-md-block' in content:
        #     print(f"        [DEBUG] Eliminam d-none d-md-block")
        #     content = content.replace('categories-container d-none d-md-block', 'categories-container')
        #     modifications_made.append("categories")
        # else:
        #     print(f"        [DEBUG] Nu am gasit categories cu d-none d-md-block")

        # ===== 14. ELIMINARE "Leadership: " DOAR CA TEXT (FARA SA SCHIMBAM TAG-URILE) =====
        print(f"\n    [DEBUG] 14. Eliminare 'Leadership: ' doar ca text, fara sa schimbam structura HTML...")
        # Daca exista marcajele de inceput/sfarsit articol, lucram doar in acea zona
        if "<!-- ARTICOL START -->" in content and "<!-- ARTICOL FINAL -->" in content:
            articol_start_idx = content.index("<!-- ARTICOL START -->")
            articol_final_idx = content.index("<!-- ARTICOL FINAL -->", articol_start_idx)

            articol_section = content[articol_start_idx:articol_final_idx]

            # Contorizam aparitiile DOAR in sectiunea de articol
            leadership_p_before = len(re.findall(r'<p class=\"text_obisnuit2\">Leadership: ', articol_section))
            leadership_h3_before = len(re.findall(r'<h3 class=\"text_obisnuit2\">Leadership: ', articol_section))
            leadership_span_before = len(re.findall(r'<span class=\"text_obisnuit2\">Leadership: ', articol_section))

            # 1) <p class="text_obisnuit2">Leadership: ...
            articol_section, p_repl = re.subn(
                r'(<p class=\"text_obisnuit2\">)Leadership: ',
                r'\\1',
                articol_section
            )

            # 2) <h3 class="text_obisnuit2">Leadership: ...
            articol_section, h3_repl = re.subn(
                r'(<h3 class=\"text_obisnuit2\">)Leadership: ',
                r'\\1',
                articol_section
            )

            # 3) <span class="text_obisnuit2">Leadership: ...
            articol_section, span_repl = re.subn(
                r'(<span class=\"text_obisnuit2\">)Leadership: ',
                r'\\1',
                articol_section
            )

            total_repl = p_repl + h3_repl + span_repl

            if total_repl > 0:
                print(f"        [DEBUG] Eliminat 'Leadership: ' in {total_repl} locatii (p/h3/span) doar in articol")
                modifications_made.append("removeLeadership")
            else:
                print(f"        [DEBUG] Nu am gasit 'Leadership: ' in zona de articol")

            # reasamblare continut: inlocuim doar portiunea de articol
            content = content[:articol_start_idx] + articol_section + content[articol_final_idx:]
        else:
            print(f"        [DEBUG] Nu am gasit marcajele <!-- ARTICOL START --> / <!-- ARTICOL FINAL --> - skip removeLeadership")

        # ===== VERIFICARE FINALA =====
        print(f"\n    [DEBUG] === VERIFICARE FINALA ===")
        final_len = len(content)

        meta_count = content.count('<meta itemprop="datePublished"')
        header_close_count = content.count('</header>')
        article_close_count = content.count('</article>')

        print(f"        [DEBUG] Meta datePublished: {meta_count}")
        print(f"        [DEBUG] </header>: {header_close_count}")
        print(f"        [DEBUG] </article>: {article_close_count}")
        print(f"        [DEBUG] Modificari facute: {modifications_made}")
        print(f"        [DEBUG] Dimensiune: {original_len} -> {final_len}")

        if "<!-- ARTICOL FINAL -->" in content:
            print(f"        [DEBUG] VERIFICARE FINALA - zona ARTICOL FINAL:")
            debug_show_content_around(content, "<!-- ARTICOL FINAL -->", 200)

        if modifications_made:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(content)
            print(f"    [DEBUG] Fisierul salvat cu modificari: {', '.join(modifications_made)}")
            return "updated"
        else:
            print(f"    [DEBUG] Nu s-au facut modificari - fisierul deja procesat")
            return "no_changes"

    except Exception as e:
        # Afisam fisierul HTML cu probleme si detalii despre eroare
        print(f"\n[EROARE FISIER] A aparut o eroare in fisierul: {file_path}")
        print(f"[EROARE DETALII] {type(e).__name__}: {e}")

        # Pentru erorile de regex (re.error) incercam sa afisam si pozitia in text
        if hasattr(e, "pos") and isinstance(e.pos, int) and 'content' in locals():
            err_pos = e.pos
            start = max(0, err_pos - 200)
            end = min(len(content), err_pos + 200)
            problem_snippet = content[start:end]
            print(f"[EROARE LOCATIE APROX] pozitie {err_pos} in fisier (afisam contextul din jur):")
            print(f"...{problem_snippet}...")

        # Optional: afisam si traceback-ul complet pentru debugging
        try:
            import traceback
            traceback.print_exc()
        except Exception:
            pass

        return "error"

# === MAIN ===
input_dir = str(WORK_ROOT / 'fisiere_gata')

files_updated = []
files_no_changes = []
files_with_existing_structure = []
files_with_errors = []

print("=== PROCESARE SMART HTML cu NORMALIZARE LEAD-URI ===")

for filename in os.listdir(input_dir):
    if filename.endswith('.html'):
        file_path = os.path.join(input_dir, filename)
        # Logam clar ce fisier HTML urmeaza sa fie procesat
        print(f"\n[INFO] Incep procesarea fisierului HTML: {file_path}")

        result = process_html_file_smart(file_path)

        if result == "updated":
            files_updated.append(filename)
        elif result == "no_changes":
            files_no_changes.append(filename)
        elif result == "existing_structure":
            files_with_existing_structure.append(filename)
        else:
            files_with_errors.append(filename)

print(f"\n=== RAPORT FINAL ===")
print(f"Actualizate: {len(files_updated)}")
print(f"Fara modificari: {len(files_no_changes)}")
print(f"Structura existenta: {len(files_with_existing_structure)}")
print(f"Erori: {len(files_with_errors)}")

if files_updated:
    print(f"\nFisiere actualizate:")
    for f in files_updated:
        print(f"  • {f}")

if files_no_changes:
    print(f"\nFisiere deja procesate:")
    for f in files_no_changes:
        print(f"  • {f}")
