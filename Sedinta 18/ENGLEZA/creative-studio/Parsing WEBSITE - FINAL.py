import os
import re
from datetime import datetime

# Configurare logging
LOG_FILE = r"C:\Folder1\fisiere_gata\replace_log.txt"

def log_replace(operation_name, old_value, new_value, file_name, context=""):
    """Loghează fiecare operație de replace"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"\n{'='*80}\n"
    log_entry += f"[{timestamp}] OPERATION: {operation_name}\n"
    log_entry += f"FILE: {file_name}\n"
    if context:
        log_entry += f"CONTEXT: {context}\n"
    log_entry += f"OLD VALUE: {repr(old_value)}\n"
    log_entry += f"NEW VALUE: {repr(new_value)}\n"
    log_entry += f"{'='*80}\n"
    
    # Scrie în fișier
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_entry)
    
    # Print la consolă
    print(f"\n[LOG] {operation_name}")
    print(f"  File: {file_name}")
    if context:
        print(f"  Context: {context}")
    print(f"  OLD: {old_value[:100]}..." if len(str(old_value)) > 100 else f"  OLD: {old_value}")
    print(f"  NEW: {new_value[:100]}..." if len(str(new_value)) > 100 else f"  NEW: {new_value}")
    
    # Verifică dacă se transformă is.html în isa.html
    if 'is.html' in str(old_value) and 'isa.html' in str(new_value):
        warning = f"\n!!! WARNING: DETECTED is.html -> isa.html TRANSFORMATION !!!\n"
        warning += f"Operation: {operation_name}\n"
        warning += f"File: {file_name}\n"
        print(warning)
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(warning)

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


def copiaza_continut_html(cale_fisier_html, cale_fisiere_gata): # astea sunt argumentele functiei, adica cand apelez functia
    # citesti textul din fisierul html
    text_html = read_text_from_file(cale_fisier_html)
    final_text = ''
    file_name = os.path.basename(cale_fisier_html)
    
    # Șterge log-ul vechi la începutul fiecărui fișier procesat
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(f"\n\n{'#'*80}\n")
            f.write(f"PROCESSING FILE: {file_name}\n")
            f.write(f"{'#'*80}\n")
    print(f"\n{'#'*80}")
    print(f"PROCESSING FILE: {file_name}")
    print(f"{'#'*80}")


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
            print(f"ATENTIE !!!!!!!!!!!!!!!  în fișierul: {cale_fisier_html}") # Se găsește gresit <td width='\d+'><span class='den_articol'>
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
            # Log fiecare URL extras
            log_replace(f"SPAN EXTRACT {i+1}: URL", span[i][0], span[i][0], file_name, f"Extracted URL from article {i+1}")
        span_pattern = re.compile(r'<td><span class="den_articol"><a href=\".*?\" class="linkMare">.*?</a></span></td>')
        span = re.findall(span_pattern, articol_categorie)
        for i in range(len(span)):
            log_replace(f"SPAN REPLACE {i+1}: Full span", span[i][:150] + "...", lista_span_nou[i][:150] + "...", file_name, f"Replacing span element {i+1}")
            articol_categorie = articol_categorie.replace(span[i], lista_span_nou[i])
        # ==== INLOCUIRE <td><span class="den_articol"> CU <td><span class="linkMare"> ====



        # ==== Informatii fisier original ====
        categ_link_title_pattern = re.compile(r'<td><span class="linkMare"><a href="(.*?)" class="linkMare"><span class="den_articol">(.*?)</span></a></span></td>')
        categ_link_title = re.findall(categ_link_title_pattern, articol_categorie)
        print("Total {} ARTICOLE".format(len(categ_link_title)))
        
        # Log toate URL-urile extrase
        for idx, (url, title) in enumerate(categ_link_title):
            log_replace(f"EXTRACTED ARTICLE {idx+1}: URL and Title", f"URL: {url}", f"Title: {title}", file_name, f"Article {idx+1} extracted from source")
        categ_date_link_title_desc_pattern = re.compile(r'<td class="text_dreapta">(.*?)<a href=\"(.*?)\" title=\"(.*?)\" class="external" rel="category tag">(.*?)</a>, by Neculai Fantanaru</td>')
        categ_date_link_title_desc = re.findall(categ_date_link_title_desc_pattern, articol_categorie)
        paragraf_pattern = re.compile(r'<p class="text_obisnuit2"><em>(.*?)</em></p>')
        paragraf = re.findall(paragraf_pattern, articol_categorie)

        print("PARAGRAF", len(paragraf))

        # === citeste mai departe - buton ===
        citeste_buton_pattern = re.compile(r'<div align="right" id="external2"><a href=\"(.*?)\">citeşte mai departe </a>')
        citeste_buton = re.findall(citeste_buton_pattern, articol_categorie)
        read_more_buton_pattern = re.compile(r'<div align="right" id="external2"><a href=\"(.*?)\">read more </a>') # in fisierul categorie nou din c:\Folder1\fisiere_gata\
        read_more_buton = re.findall(read_more_buton_pattern, articol_categorie)
        
        # Log URL-urile extrase pentru butoane
        if citeste_buton:
            for idx, btn_url in enumerate(citeste_buton):
                log_replace(f"EXTRACTED BUTTON {idx+1}: citeste_buton URL", "", btn_url, file_name, f"Extracted from source file")
        if read_more_buton:
            for idx, btn_url in enumerate(read_more_buton):
                log_replace(f"EXTRACTED BUTTON {idx+1}: read_more_buton URL", "", btn_url, file_name, f"Extracted from source file")

        # === Informatii index2 ===
        articol_categorie_index2_pattern = re.compile(r'<!-- ARTICOL START -->([\s\S]*?)<!-- ARTICOL FINAL -->') # c:\Folder1\index2.html
        articol_categorie_index2 = re.findall(articol_categorie_index2_pattern, text_html_model)
        if len(articol_categorie_index2) != 0:
            articol_categorie_index2 = articol_categorie_index2[0] # trebuie inlocuit cu toate categoriile din fisierul original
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
            
            # Log toate butoanele pentru debugging
            log_replace("BUTTONS EXTRACTED", f"Total buttons: {len(butoane)}", f"Buttons list: {butoane[:5] if len(butoane) > 5 else butoane}", file_name, "All extracted button URLs")
            print("CATEGORIE", len(categ_link_title))
            print(f"BUTTONE EXTRACTED: {len(butoane)} buttons")
            for i in range(len(categ_link_title)):
                print(f"\n--- Processing article {i+1}/{len(categ_link_title)} ---")
                new_template = template_categorie
                
                # === facem replace cu informatiile din articolul original ===
                # Replace 1: Date
                old_date = date_index2
                new_date = categ_date_link_title_desc[i][0].replace(', in', '').strip()
                new_template_1 = new_template.replace(old_date, new_date)
                log_replace("REPLACE 1: Date", old_date, new_date, file_name, f"Article {i+1}")
                
                # Replace 2: Category URL
                old_cat_url = link_title_desc_index2[0]
                new_cat_url = categ_date_link_title_desc[i][1]
                new_template_2 = new_template_1.replace(old_cat_url, new_cat_url)
                log_replace("REPLACE 2: Category URL", old_cat_url, new_cat_url, file_name, f"Article {i+1}")
                
                # Replace 3: Category Title
                old_cat_title = link_title_desc_index2[1]
                new_cat_title = categ_date_link_title_desc[i][2]
                new_template_3 = new_template_2.replace(old_cat_title, new_cat_title)
                log_replace("REPLACE 3: Category Title", old_cat_title, new_cat_title, file_name, f"Article {i+1}")
                
                # Replace 4: Category Description
                old_cat_desc = link_title_desc_index2[2]
                new_cat_desc = categ_date_link_title_desc[i][3].lstrip()
                new_template_4 = new_template_3.replace(old_cat_desc, new_cat_desc)
                log_replace("REPLACE 4: Category Description", old_cat_desc, new_cat_desc, file_name, f"Article {i+1}")
                
                # Replace 5: Paragraph
                new_template_5 = new_template_4.replace(paragraf_index2, paragraf[i])
                log_replace("REPLACE 5: Paragraph", paragraf_index2[:100] + "...", paragraf[i][:100] + "..." if len(paragraf[i]) > 100 else paragraf[i], file_name, f"Article {i+1}")
                
                # Replace 6: Read More Button URL
                # CORECTARE: Folosim URL-ul corect din categ_link_title[i][0] în loc de butoane[i]
                # pentru a evita problema unde butoane[i] conține URL-ul greșit (ex: certamen-triplicisa.html)
                read_more_url = categ_link_title[i][0] if i < len(categ_link_title) else butoane[i] if i < len(butoane) else read_more
                new_template_6 = new_template_5.replace(read_more, read_more_url)
                log_replace("REPLACE 6: Read More Button URL", read_more, read_more_url, file_name, f"Article {i+1} - CRITICAL: URL replacement (using categ_link_title[{i}][0])")
                # Verificare: dacă butoane[i] este diferit de categ_link_title[i][0], logăm diferența
                if i < len(butoane) and butoane[i] != read_more_url:
                    log_replace(f"WARNING: Button URL mismatch for article {i+1}", f"butoane[{i}]: {butoane[i]}", f"categ_link_title[{i}][0]: {read_more_url}", file_name, "Button URL mismatch detected")
                
                # Replace 7: H3 URL (CRITICAL - aici se transformă is.html în isa.html)
                old_h3_url = h3[0]
                new_h3_url = categ_link_title[i][0]
                log_replace("REPLACE 7: H3 URL (BEFORE)", old_h3_url, new_h3_url, file_name, f"Article {i+1} - CRITICAL: Main article URL")
                # Corectare: înlocuim doar URL-ul din href pentru a evita înlocuirea greșită care transformă is.html în isa.html
                # Folosim regex pentru a înlocui doar în contextul href="...", nu toate aparițiile din text
                new_template_7 = re.sub(r'href="' + re.escape(old_h3_url) + r'"', 'href="' + new_h3_url + '"', new_template_6)
                log_replace("REPLACE 7: H3 URL (AFTER regex)", old_h3_url, new_h3_url, file_name, f"Article {i+1} - After regex replacement")
                
                # Verifică dacă în new_template_7 există isa.html
                if 'isa.html' in new_template_7 and 'triplicis' in new_h3_url.lower():
                    warning = f"\n!!! FOUND isa.html AFTER REPLACE 7 in template_7 !!!\n"
                    print(warning)
                    with open(LOG_FILE, 'a', encoding='utf-8') as f:
                        f.write(warning)
                        # Extrage contextul în jurul isa.html
                        import re as re_check
                        matches = re_check.finditer(r'.{0,100}isa\.html.{0,100}', new_template_7)
                        for match in matches:
                            f.write(f"CONTEXT: {match.group()}\n")
                
                # Replace 8: H3 Title
                old_h3_title = h3[1]
                new_h3_title = categ_link_title[i][1]
                new_template_8 = new_template_7.replace(old_h3_title, new_h3_title)
                log_replace("REPLACE 8: H3 Title", old_h3_title, new_h3_title, file_name, f"Article {i+1}")
                
                # Verificare finală pentru isa.html
                if 'isa.html' in new_template_8:
                    warning = f"\n!!! FOUND isa.html IN FINAL TEMPLATE (new_template_8) !!!\n"
                    warning += f"Article {i+1}, Title: {new_h3_title}\n"
                    print(warning)
                    with open(LOG_FILE, 'a', encoding='utf-8') as f:
                        f.write(warning)
                        # Extrage contextul în jurul isa.html
                        matches = re.finditer(r'.{0,100}isa\.html.{0,100}', new_template_8)
                        for match in matches:
                            f.write(f"FINAL CONTEXT: {match.group()}\n")
                
                final_text = final_text + new_template_8 + '\n'

            log_replace("REPLACE FINAL: Articles section", articol_categorie_index2[:200] + "...", final_text[:200] + "...", file_name, "Replacing entire articles section")
            text_html_model = text_html_model.replace(articol_categorie_index2, final_text)
            final_text = text_html_model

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
                        categories = categories[0]
                        elemente_lista_model_pattern = re.compile(r'<div class="categories-name">([\s\S]*?)</div>')
                        elemente_lista_model = re.findall(elemente_lista_model_pattern, categories)
                        template_category = read_text_from_file('C:\\Folder1\\category-name.txt')

                        for i in range(len(elemente_lista_model)):
                            new_template_category = template_category
                            a_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\">')
                            a = re.findall(a_pattern, new_template_category)[0]
                            p_pattern = re.compile(r'<p class="font-16 color-grey text-capitalize"><i class="fa fa-angle-right font-14 color-blue mr-1"></i> (.*?) <span>(.*?)</span> </p>')
                            p = re.findall(p_pattern, new_template_category)[0]
                            
                            # Replace category URL
                            new_template_category = new_template_category.replace(a[0], elemente_lista[i][0])
                            log_replace(f"CATEGORY REPLACE {i+1}: URL", a[0], elemente_lista[i][0], file_name, "Category list URL")
                            
                            # Replace category title
                            new_template_category = new_template_category.replace(a[1], elemente_lista[i][1])
                            log_replace(f"CATEGORY REPLACE {i+1}: Title", a[1], elemente_lista[i][1], file_name, "Category list title")
                            
                            new_template_category = new_template_category.replace(p[0], elemente_lista[i][2])
                            new_template_category = new_template_category.replace(p[1], elemente_lista[i][3])
                            
                            # Replace entire category element
                            final_text = final_text.replace(elemente_lista_model[i], new_template_category)
                            log_replace(f"CATEGORY REPLACE {i+1}: Full element", elemente_lista_model[i][:150] + "...", new_template_category[:150] + "...", file_name, "Category full element replacement")

                    else:
                        print("No categories + books start")
                else:
                    print("Niciun element <li>.")
            else:
                print("Tag <ul> gol.")


            # Shimbare LINK-URI FLAGS
            # Schimbare LINK-URI FLAGS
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
                                log_replace(f"FLAGS REPLACE {i+1}: Link URL", links_model[i], links[i], file_name, "Flags section link replacement")
                                new_flags = new_flags.replace(links_model[i], links[i])
                            log_replace("FLAGS REPLACE: Full section", flags_model[:200] + "...", new_flags[:200] + "...", file_name, "Flags full section replacement")
                            final_text = final_text.replace(flags_model, new_flags)
                        else:
                            print("Fara links in flags model")
                    else:
                        print("Fara flags model in textul final")
                else:
                    print("Fara linkuri in flags.")
            else:
                print("Fara flags in articol original.")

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
            else:
                print("No stars fisier original")

             # TITLE
            title_pattern = re.compile(r'<title>(.*?)</title>')
            text_title = re.findall(title_pattern, text_html)
            text_title_model = re.findall(title_pattern, final_text)
            if len(text_title) != 0 and len(text_title_model) != 0:
                text_title = text_title[0]
                text_title_model = text_title_model[0]
                final_text = final_text.replace(text_title_model, text_title)
            else:
                print("Fisier html fara tag title: {}".format(cale_fisier_html))

            # DESCRIPTION
            description_pattern = re.compile(r'<meta name="description" content="(.*?)">')
            text_description = re.findall(description_pattern, text_html)
            text_description_model = re.findall(description_pattern, final_text)
            if len(text_description) != 0 and len(text_description_model) != 0:
                text_description = text_description[0]
                text_description_model = text_description_model[0]
                final_text = final_text.replace(text_description_model, text_description)
            else:
                print("Fisier html fara tag description: {}".format(cale_fisier_html))

            # CANONICAL
            canonical_pattern = re.compile(r'<link rel="canonical" href="(.*?)" />')
            text_canonical = re.findall(canonical_pattern, text_html)
            text_canonical_model = re.findall(canonical_pattern, final_text)
            if len(text_canonical) != 0 and len(text_canonical_model) != 0:
                text_canonical = text_canonical[0]
                text_canonical_model = text_canonical_model[0]
                final_text = final_text.replace(text_canonical_model, text_canonical)
            else:
                print("Fisier html fara tag canonical: {}".format(cale_fisier_html))

            # ULTIMELE ARTICOLE - PĂSTREAZĂ TEMPLATE-UL DIN INDEX.HTML
            print("Template-ul 'Recent Post' din index.html păstrat cu articolele predefinite.")

        else:
            print("Nu exista articol categorie in index2.html")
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

        # TITLE
        title_pattern = re.compile(r'<title>(.*?)</title>')
        text_title = re.findall(title_pattern, text_html)
        text_title_model = re.findall(title_pattern, text_html_model_1) # inseamna ca ai probleme la partea <!-- ARTICOL START --> ori lipseste, ori este scris gresit
        if len(text_title) != 0 and len(text_title_model) != 0:
            text_title = text_title[0]
            text_title_model = text_title_model[0]
            text_html_model_2 = text_html_model_1.replace(text_title_model, text_title)
            final_text = text_html_model_2
        else:
            print("Fisier html fara tag title: {}".format(cale_fisier_html))

        # DESCRIPTION
        description_pattern = re.compile(r'<meta name="description" content="(.*?)">')
        text_description = re.findall(description_pattern, text_html)
        text_description_model = re.findall(description_pattern, text_html_model_2)
        if len(text_description) != 0 and len(text_description_model) != 0:
            text_description = text_description[0]
            text_description_model = text_description_model[0]
            text_html_model_3 = text_html_model_2.replace(text_description_model, text_description)
            final_text = text_html_model_3
        else:
            print("Fisier html fara tag description: {}".format(cale_fisier_html))

        # CANONICAL
        canonical_pattern = re.compile(r'<link rel="canonical" href="(.*?)" />')
        text_canonical = re.findall(canonical_pattern, text_html)
        text_canonical_model = re.findall(canonical_pattern, text_html_model_3)  # ASTA INSEAMNA CA Tagul DESCRIPTION nu e inchis bine. Trebuie "> in loc de "/>
        if len(text_canonical) != 0 and len(text_canonical_model) != 0:
            text_canonical = text_canonical[0]
            text_canonical_model = text_canonical_model[0]
            text_html_model_4 = text_html_model_3.replace(text_canonical_model, text_canonical)
            final_text = text_html_model_4
        else:
            print("Fisier html fara tag canonical: {}".format(cale_fisier_html))


        # remove DIV tag and TABLE tag
        text_articol_model = re.findall(articol_pattern, text_html_model_4)
        text_articol_model_old = text_articol_model[0]
        text_articol_model = text_articol_model[0]
        text_articol_model = text_articol_model.replace("<div align=\"justify\">", '')
        text_articol_model = text_articol_model.replace("</div>", '')

        table_pattern = re.compile(r'<table[\s\S]*?</table>')
        text_table = re.findall(table_pattern, text_articol_model)
        if len(text_table) != 0:
            text_table = text_table[0]
            text_articol_model = text_articol_model.replace(text_table, '')
            text_html_model_5 = text_html_model_4.replace(text_articol_model_old, text_articol_model)
            final_text = text_html_model_5
        else:
            print("No text table")

        # schimbare tag-uri ARTICLE TITLE
        article_title_pattern = re.compile(r'<h1 class="den_articol" itemprop="name">(.*?)</h1>')
        article_title = re.findall(article_title_pattern, text_articol_model_old)
        if len(article_title) != 0:
            article_title = article_title[0]
            h3_title_pattern = re.compile(r'<h3 class="font-weight-normal" itemprop="name"><a href="javascript:void\(0\)" class="color-black">(.*?)</a></h3>')
            h3_title = re.findall(h3_title_pattern, text_html_model_5)
            if len(h3_title) != 0:
                h3_title = h3_title[0]
                text_html_model_6 = text_html_model_5.replace(h3_title, article_title)
                final_text = text_html_model_6
            else:
                print("No h3 title.")
        else:
            print("Nu gaseste titlul articolului in tagul H3.")

            #UnboundLocalError: cannot access local variable 'text_html_model_6' where it is not associated with a value
            #  DACA AI EROAREA ASTA INSEAMNA CA AI PROBLEME IN FISIERUL index.html la tagul H3 sau H1

        # schimbare DATE
        date_pattern = re.compile(r'<td class="text_dreapta">(.*?), in <a')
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
            else:
                print("No date section: <!--STARTDATES--><!--FINNISHDATES-->")
        else:
            print("No date.")

        # schimbare SECTION
        section_pattern_model = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\" class="color-green font-weight-600 mx-1" id="hidden">(.*?)</a>')
        section_model = re.findall(section_pattern_model, text_html_model_7) #  Incerci sa rulezi codul dintr-o pagina aflata in Principal 2022, in loc de pagin din Website Vechi
        # print(section_model)
        if len(section_model) != 0:
            section_model = section_model[0]
            section_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\" class="external" rel="category tag">(.*?)</a>')
            section = re.findall(section_pattern, text_articol_model_old)
            if len(section) != 0:
                section = section[0]
                text_html_model_8 = text_html_model_7.replace(section_model[0], section[0])
                text_html_model_9 = text_html_model_8.replace(section_model[1], section[1])
                text_html_model_10 = text_html_model_9.replace(section_model[2], section[2])
                final_text = text_html_model_10
            else:
                print("No section.")
        else:
            print("No section model.")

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
                    categories = categories[0]
                    elemente_lista_model_pattern = re.compile(r'<div class="categories-name">([\s\S]*?)</div>')
                    elemente_lista_model = re.findall(elemente_lista_model_pattern, categories)
                    template_category = read_text_from_file('C:\\Folder1\\category-name.txt')

                    for i in range(len(elemente_lista_model)):
                        new_template_category = template_category
                        a_pattern = re.compile(r'<a href=\"(.*?)\" title=\"(.*?)\">')
                        a = re.findall(a_pattern, new_template_category)[0]
                        p_pattern = re.compile(r'<p class="font-16 color-grey text-capitalize"><i class="fa fa-angle-right font-14 color-blue mr-1"></i> (.*?) <span>(.*?)</span> </p>')
                        p = re.findall(p_pattern, new_template_category)[0]
                        new_template_category = new_template_category.replace(a[0], elemente_lista[i][0])
                        new_template_category = new_template_category.replace(a[1], elemente_lista[i][1])
                        new_template_category = new_template_category.replace(p[0], elemente_lista[i][2])
                        new_template_category = new_template_category.replace(p[1], elemente_lista[i][3])
                        # print(final_text)
                        final_text = final_text.replace(elemente_lista_model[i], new_template_category)
                        # print("==========================")
                        # print(final_text)
                    text_html_model_14 = final_text
                else:
                    print("No categories + books start")
            else:
                print("Niciun element <li>.")
        else:
            print("Tag <ul> gol.")

        # Shimbare LINK-URI FLAGS
        flags_pattern = re.compile(r'<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->')
        flags = re.findall(flags_pattern, text_html)
        if len(flags) != 0:
            flags = flags[0]
            links_pattern = re.compile(r'<a href=\"(.*?)\">')
            links = re.findall(links_pattern, flags)
            if len(links) != 0:
                # print("Links: ", links)
                flags_model = re.findall(flags_pattern, text_html_model_14)
                if len(flags_model) != 0:
                    flags_model = flags_model[0]
                    # print("Flags: ", flags_model)
                    links_pattern_model = re.compile(r'<li><a cunt_code=\"\+\d+\" href=\"(.*?)\">')
                    links_model = re.findall(links_pattern_model, flags_model)
                    # print(links_model)
                    text_html_model_15 = text_html_model_14
                    if len(links_model) != 0:
                        for i in range(len(links)):
                            # print(links[i], links_model[i])
                            text_html_model_15 = text_html_model_15.replace(links_model[i], links[i]) # FACE REPLACE
                            final_text = text_html_model_15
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
                text_html_model_16 = text_html_model_15.replace(stars_php_model, stars_php) # FACE REPLACE
                final_text = text_html_model_16
            else:
                print("No stars fisier model")
        else:
            print("No stars fisier original")

        # ULTIMELE ARTICOLE - PĂSTREAZĂ TEMPLATE-UL DIN INDEX.HTML
        print("Template-ul 'Recent Post' din index.html păstrat cu articolele predefinite.")

    file_path = cale_fisiere_gata + "\\" + os.path.basename(cale_fisier_html)
    
    # Verificare finală pentru isa.html înainte de scriere
    if 'isa.html' in final_text:
        warning = f"\n!!! FINAL CHECK: FOUND isa.html IN FINAL_TEXT BEFORE WRITING !!!\n"
        warning += f"File: {file_name}\n"
        warning += f"Output file: {file_path}\n"
        print(warning)
        with open(LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(warning)
            # Caută toate aparițiile isa.html
            matches = list(re.finditer(r'.{0,200}isa\.html.{0,200}', final_text))
            f.write(f"Found {len(matches)} occurrences of 'isa.html'\n")
            for idx, match in enumerate(matches[:5]):  # Primele 5 apariții
                f.write(f"Occurrence {idx+1}: {match.group()}\n")
                f.write(f"Position: {match.start()}-{match.end()}\n")
        
        # Caută dacă există triplicis.html (corect) în final_text
        if 'triplicis.html' in final_text:
            warning2 = f"\n!!! ALSO FOUND triplicis.html (CORRECT) IN FINAL_TEXT !!!\n"
            print(warning2)
            with open(LOG_FILE, 'a', encoding='utf-8') as f:
                f.write(warning2)
                matches2 = list(re.finditer(r'.{0,200}triplicis\.html.{0,200}', final_text))
                f.write(f"Found {len(matches2)} occurrences of 'triplicis.html' (correct)\n")
                for idx, match in enumerate(matches2[:5]):
                    f.write(f"Occurrence {idx+1}: {match.group()}\n")
    
    write_to_file(final_text, file_path)
    
    log_replace("FINAL WRITE", f"File: {file_name}", f"Written to: {file_path}", file_name, "Final file write")
    print("Scriere efectuata cu succes.")



def creare_fisiere_html(cale_folder_html, cale_fisiere_gata):
    """
    Functia itereaza printr-un folder care contine fisiere txt si creeaza fisiere html corespunzatoare
    """
    count = 0
    
    # Inițializează fișierul de log
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"REPLACE LOG STARTED: {timestamp}\n")
        f.write(f"Source folder: {cale_folder_html}\n")
        f.write(f"Destination folder: {cale_fisiere_gata}\n")
        f.write(f"{'='*80}\n\n")
    print(f"\n[LOG] Logging started. Log file: {LOG_FILE}")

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
        "webinarii.html",
        "webinar-un-patrat-negru-in-albul-orbitor.html",
        "webinar-un-rege-pentru-regatul-meu.html",
        "webinar-totul-unitar-al-leadershipului.html",
        "webinar-taina-leadershipului.html",
        "webinar-progresul-dirijabil-al-leadershipului.html",
        "webinar-scara-prea-ingusta-a-leadershipului.html",
        "webinar-in-gol-se-ascunde-plinul.html",
        "webinar-omul-care-a-facut-26-iunie.html",
        "webinar-drumul-adevarului.html",
        "webinar-dulcele-izvor-al-perfectiunii.html",
        "webinar-culoarea-distincta-a-leadershipului.html",
        "webinar-culoarul-ingust-spre-culmile-desavarsirii.html",
        "webinar-constructia-subreda-a-leadershipului.html",
        "webinar-convinge-ma-ca-esti-in-viata.html",
        "webinar-cercul-care-inchide-toate-sensurile.html",
        "webinar-avantul-spre-excelenta.html",
        "search.html"
    ]

    for f in os.listdir(cale_folder_html):
        if f.endswith('.html'):
            if f in fisiere_de_ignorat:
                print(f"Ignorăm fișierul: {f}")
                continue
            cale_fisier_html = cale_folder_html + "\\" + f
            print("FISIER CURENT: ", cale_fisier_html)
            copiaza_continut_html(cale_fisier_html, cale_fisiere_gata)
            count += 1
        else:
            continue
    print("Numarul de fisiere modificate: ", count)

def main():
    creare_fisiere_html("C:\\Folder1\\fisiere_html", "C:\\Folder1\\fisiere_gata")

if __name__ == '__main__':
    main()