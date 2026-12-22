#-------------------------------------------------------------------------------
# Name:        module1
# Purpose:
#
# Author:      Castel
#
# Created:     22/01/2022
# Copyright:   (c) Castel 2022
# Licence:     <your licence>
#-------------------------------------------------------------------------------

import os
import re

def read_text_from_file(file_path):
    """
    Aceasta functie returneaza continutul unui fisier.
    file_path: calea catre fisierul din care vrei sa citesti
    """
    with open(file_path, encoding='utf8') as f:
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
    # template = read_text_from_file("c:\\Folder1\\template-art.txt")
    final_text = ''

    # === citire fisier model - index.html ===
    text_html_model = read_text_from_file("c:\\Folder1\\index-art.html")
    
    # ARTICOL START - FINAL
    articol_pattern = re.compile('<!-- ARTICOL START -->([\s\S]*?)<!-- ARTICOL FINAL -->[\s\S]*?')
    text_articol = re.findall(articol_pattern, text_html)
    text_articol_model = re.findall(articol_pattern, text_html_model)

    if len(text_articol) != 0 and len(text_articol_model) != 0:
        text_articol = text_articol[0]
        text_articol_model = text_articol_model[0]
        text_html_model_1 = text_html_model.replace(text_articol_model, text_articol)
        final_text = text_html_model_1
    else:
        print("Fisier html fara ARTICOL START/FINAL: {}".format(cale_fisier_html))
    '''
    # modificare IN
    dates_section_index_pattern = re.compile('<!--STARTDATES-->([\s\S]*?)<!--FINNISHDATES-->')
    dates_section_index = re.findall(dates_section_index_pattern, template)
    dates_section_index = dates_section_index[0]
    date_index_pattern = re.compile('<a href="javascript:void\(0\)" class="color-black">(.*?)</a>')
    date_index = re.findall(date_index_pattern, dates_section_index)
    date_index = date_index[0]

    new_template = template
    # === facem replace cu informatiile din articolul original ===
    new_template_1 = new_template.replace(date_index, categ_date_link_title_desc[i][0].replace(', in', '').strip())
    '''
    # TITLE
    title_pattern = re.compile('<title>([\s\S]*?)</title>')
    text_title = re.findall(title_pattern, text_html)
    text_title_model = re.findall(title_pattern, text_html_model_1)
    if len(text_title) != 0 and len(text_title_model) != 0:
        text_title = text_title[0]
        text_title_model = text_title_model[0]
        text_html_model_2 = text_html_model_1.replace(text_title_model, text_title)
        final_text = text_html_model_2
    else:
        print("Fisier html fara tag title: {}".format(cale_fisier_html))

    # DESCRIPTION
    description_pattern = re.compile('<meta name="description"[\s\S]*?content="([\s\S]*?)">')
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
    canonical_pattern = re.compile('<link rel="canonical"[\s\S]*?href="([\s\S]*?)" />')
    text_canonical = re.findall(canonical_pattern, text_html)
    text_canonical_model = re.findall(canonical_pattern, text_html_model_3)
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

    table_pattern = re.compile('<table[\s\S]*?</table>')
    text_table = re.findall(table_pattern, text_articol_model)
    if len(text_table) != 0:
        text_table = text_table[0]
        text_articol_model = text_articol_model.replace(text_table, '')
        text_html_model_5 = text_html_model_4.replace(text_articol_model_old, text_articol_model)
        final_text = text_html_model_5
    else:
        print("No text table")

    # schimbare tag-uri ARTICLE TITLE
    article_title_pattern = re.compile('<td><span class="den_articol" itemprop="name">(.*?)</span></td>')
    article_title = re.findall(article_title_pattern, text_articol_model_old)
    if len(article_title) != 0:
        article_title = article_title[0]
        h3_title_pattern = re.compile('<h3 class="font-weight-normal" itemprop="name"><a href="javascript:void\(0\)" class="color-black">(.*?)</a></h3>')
        h3_title = re.findall(h3_title_pattern, text_html_model_5)
        if len(h3_title) != 0:
            h3_title = h3_title[0]
            text_html_model_6 = text_html_model_5.replace(h3_title, article_title)
            final_text = text_html_model_6
        else:
            print("No h3 title.")
    else:
        print("No article title.")
    
    # schimbare DATE
    date_pattern = re.compile('<td class="text_dreapta">(.*?), by Neculai Fantanaru</td>')
    date = re.findall(date_pattern, text_articol_model_old)
    if len(date) != 0:
        date = date[0]
        date_section_pattern = re.compile('<!--STARTDATES-->([\s\S]*?)<!--FINNISHDATES-->')
        date_section = re.findall(date_section_pattern, text_html_model_6)
        if len(date_section) > 0:
            date_section = date_section[0]
            date_pattern_model = re.compile('<a href="javascript:void\(0\)" class="color-black">(.*?)</a>')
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

    # Shimbare LINK-URI FLAGS
    flags_pattern = re.compile('<!-- FLAGS_1 -->([\s\S]*?)<!-- FLAGS -->')
    flags = re.findall(flags_pattern, text_html)
    if len(flags) != 0:
        flags = flags[0]
        links_pattern = re.compile('<a href=\"(.*?)\">')
        links = re.findall(links_pattern, flags)
        if len(links) != 0:
            # print("Links: ", links)
            flags_model = re.findall(flags_pattern, text_html_model_7)
            if len(flags_model) != 0:
                flags_model = flags_model[0]
                # print("Flags: ", flags_model)
                links_pattern_model = re.compile('<li><a cunt_code=\"\+\d+\" href=\"(.*?)\">')
                links_model = re.findall(links_pattern_model, flags_model)
                # print(links_model)
                text_html_model_8 = text_html_model_7
                if len(links_model) != 0:
                    for i in range(len(links)):
                        # print(links[i], links_model[i])
                        text_html_model_8 = text_html_model_8.replace(links_model[i], links[i]) # FACE REPLACE
                        final_text = text_html_model_8
                else:
                    print("Fara links in flags model")
            else:
                print("Fara links in flags model")
        else:
            print("Fara linkuri in flags.")
    else:
        print("Fara flags in articol original.")
    
    # adaugare link-uri in sectiunile APROPIERE  REALITATE  FANTEZIE  PERMANENTA  VIZIBILITATE
    link_sectiune_pattern = re.compile('coords="(.*?)" href="(.*?)"')
    link_sectiune = re.findall(link_sectiune_pattern, text_html)
    # print(link_sectiune, len(link_sectiune))
    model_link_UNU = '<a class="nav-link UNU " href="https://neculaifantanaru.com/{}">APROPIERE<span class="sr-only">(current)</span></a>'
    model_link_DOI = '<a style="visibility: visible; animation-name: fadeInUp;" class="nav-link DOI" href="https://neculaifantanaru.com/{}">REALITATE</a>'
    model_link_TREI = '<a class="nav-link TREI" href="https://neculaifantanaru.com/{}">FANTEZIE</a>'
    model_link_PATRU = '<a class="nav-link PATRU" href="https://neculaifantanaru.com/{}">PERMANENTA</a>'
    model_link_CINCI = '<a class="nav-link CINCI" href="https://neculaifantanaru.com/{}">VIZIBILITATE</a>'

    for link in link_sectiune:
        if link[0] == '13,3,197,49':
            model_link_UNU = model_link_UNU.format(link[1])
        elif link[0] == '224,3,408,49':
            model_link_DOI = model_link_DOI.format(link[1])
        elif link[0] == '437,3,621,49':
            model_link_TREI = model_link_TREI.format(link[1])
        elif link[0] == '649,3,833,49':
            model_link_PATRU = model_link_PATRU.format(link[1])
        elif link[0] == '862,3,1046,49':
            model_link_CINCI = model_link_CINCI.format(link[1])

    final_text = re.sub(r'(<a class="nav-link UNU " href="#">APROPIERE<span class="sr-only">\(current\)</span></a>)', model_link_UNU, final_text)
    final_text = re.sub(r'(<a style="visibility: visible; animation-name: fadeInUp;" class="nav-link DOI" href="#">REALITATE</a>)', model_link_DOI, final_text)
    final_text = re.sub(r'(<a class="nav-link TREI" href="#">FANTEZIE</a>)', model_link_TREI, final_text)
    final_text = re.sub(r'(<a class="nav-link PATRU" href="#">PERMANENTA</a>)', model_link_PATRU, final_text)
    final_text = re.sub(r'(<a class="nav-link CINCI" href="#">VIZIBILITATE</a>)', model_link_CINCI, final_text)

    file_path = cale_fisiere_gata + "\\" + os.path.basename(cale_fisier_html)
    write_to_file(final_text, file_path)
    print("Scriere efectuata cu succes.")


def creare_fisiere_html(cale_folder_html, cale_fisiere_gata):
    """
    Functia itereaza printr-un folder care contine fisiere txt si creeaza fisiere html corespunzatoare
    """
    count = 0
    for f in os.listdir(cale_folder_html):
            if f.endswith('.html'):
                cale_fisier_html = cale_folder_html + "\\" + f
                print("FISIER CURENT: ", cale_fisier_html)
                copiaza_continut_html(cale_fisier_html, cale_fisiere_gata)
                count += 1
            else:
                continue
    print("Numarul de fisiere modificate: ", count)

def main():
    creare_fisiere_html("c:\\Folder1\\fisiere_html", "c:\\Folder1\\fisiere_gata")

if __name__ == '__main__':
    main()
