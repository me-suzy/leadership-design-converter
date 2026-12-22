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

from cgitb import text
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


def modifica_fisiere_webinar(cale_index, cale_fisier_webinar, cale_descriere_webinar):
    index_text = read_text_from_file(cale_index)
    webinar_text = read_text_from_file(cale_fisier_webinar)
    descriere_webinar_template = read_text_from_file(cale_descriere_webinar)

    # 1. replace coperta
    coperta_pattern = re.compile('<!-- COPERTA START -->([\s\S]*?)<!-- COPERTA FINAL -->')
    coperta = re.findall(coperta_pattern, webinar_text)
    if len(coperta) != 0:
        coperta = coperta[0]
        link_image = re.findall('<td width="214"><a href="(.*?)"><img src="(.*?)" width="196" height="254" /></a></td>', coperta)
        if len(link_image) != 0:
            link_image = link_image[0]
            template_coperta_index = '<a href="{}"><img src="{}" /></a>'.format(link_image[0], link_image[1])
            index_text = re.sub(
                '(<!-- COPERTA START -->[\s\S]*?<!-- COPERTA FINAL -->)',
                '\n\t\t\t\t<!-- COPERTA START -->\n\t\t\t\t\t{}\n\t\t\t\t<!-- COPERTA FINAL -->'.format(template_coperta_index),
                index_text
            )
        else:
            print("Nu am gasit link-ul catre coperta in fisierul: {}".format(cale_fisier_webinar))
    else:
        print("Nu s-a putut inlocui coperta in fisierul: {}".format(cale_fisier_webinar))

    # 1. replace title
    title_pattern = re.compile('<title>(.*?)</title>') # sa modifici aici cu expresia aia care mergea cand titlul era pe mai multe randuri (in cazul in care te astepti ca titlul sa fie asa)
    title = re.findall(title_pattern, webinar_text)
    if len(title) != 0:
        title = title[0]
        index_text = re.sub('(<title>.*?</title>)', '<title>{}</title>'.format(title), index_text)
    else:
        print("Nu s-a putut inlocui titlul in fisierul: {}".format(cale_fisier_webinar))

    # 1. replace canonical
    canonical_pattern = re.compile('<link rel="canonical" href="(.*?)" />')
    canonical = re.findall(canonical_pattern, webinar_text)
    if len(canonical) != 0:
        canonical = canonical[0]
        index_text = re.sub('(<link rel="canonical" href=".*?" />)', '<link rel="canonical" href="{}" />'.format(canonical), index_text)
    else:
        print("Nu s-a putut inlocui canonical in fisierul: {}".format(cale_fisier_webinar))

    # 1. replace description
    description_pattern = re.compile('<meta name="description" content="(.*?)">')
    description = re.findall(description_pattern, webinar_text)
    if len(description) != 0:
        description = description[0]
        index_text = re.sub('(<meta name="description" content=".*?">)', '<meta name="description" content="{}">'.format(description), index_text)
    else:
        print("Nu s-a putut inlocui descrierea in fisierul: {}".format(cale_fisier_webinar))

    # 2. replace article title
    article_title_pattern = re.compile('<h1 class="den_webinar" align="center" itemprop="name">(.*?)</h1>')
    article_title = re.findall(article_title_pattern, webinar_text)
    if len(article_title) != 0:
        article_title = article_title[0]
        index_text = re.sub('<h1 class="den_webinar heading" itemprop="name">.*?</h1>', '<h1 class="den_webinar heading" itemprop="name">{}</h1>'.format(article_title), index_text)
    else:
        print("Nu s-a putut inlocui titlul articolului in fisierul: {}".format(cale_fisier_webinar))

    # 4. replace date
    date_pattern = re.compile('<p class="alertHd">(.*?)</p>')
    date = re.findall(date_pattern, webinar_text)
    if len(date) != 0:
        date = date[0]
        index_text = re.sub('(<h2 class="col2_head"><strong>.*?</strong></h2>)', '<h2 class="col2_head"><strong>{}</strong></h2>'.format(date), index_text)
    else:
        print("Nu s-a putut inlocui data in fisierul: {}".format(cale_fisier_webinar))

    # 5/6. webinar description
    descriere_webinar_pattern = re.compile('<!-- DESCRIERE WEBINAR -->([\s\S]*?)<!-- DESCRIERE WEBINAR -->')
    descriere_webinar = re.findall(descriere_webinar_pattern, webinar_text)
    if len(descriere_webinar) != 0:
        descriere_webinar = descriere_webinar[0]
        paragrafe_webinar = re.findall('<p class="text_obisnuit">(.*?)</p>', descriere_webinar)
        if len(paragrafe_webinar) != 0:
            # 5. replace subtext
            subtext = paragrafe_webinar[0]
            index_text = re.sub('(<!-- SUBTEXT START -->[\s\S]*?<!-- SUBTEXT FINAL -->)', '\n\t\t\t\t\t\t<!-- SUBTEXT START -->\n\t\t\t\t\t\t<p>{}</p>\n\t\t\t\t\t\t<!-- SUBTEXT FINAL -->'.format(subtext), index_text)
            # 6. replace webinar description
            pattern_paragraf_index = '<li> <img src="check-simplu-portocaliu.gif" width="12" height="10" />&nbsp; <strong>{} </strong>{}</li>'
            pattern_paragraf_webinar = re.compile('<p class="text_obisnuit"><img src="index_files/check-simplu-portocaliu.gif" width="12" height="10" /> <span class="text_obisnuit2">(.*?)</span>(.*?)</p>')
            continut_paragrafe_webinar = re.findall(pattern_paragraf_webinar, descriere_webinar)
            text_descriere = ''
            for continut in continut_paragrafe_webinar:
                text_descriere = text_descriere + pattern_paragraf_index.format(continut[0], continut[1]) + '\n\t\t\t\t\t\t\t\t\t'
            descriere_webinar_template = descriere_webinar_template.format(text_descriere)

            index_text = re.sub('(<!-- DESCRIERE WEBINAR -->[\s\S]*?<!-- DESCRIERE WEBINAR -->)', '<!-- DESCRIERE WEBINAR -->\n{}<!-- DESCRIERE WEBINAR -->'.format(descriere_webinar_template), index_text)

        else:
            print("Nu s-au gasit paragrafele in descrierea webinar-ului in fisierul: {}".format(cale_fisier_webinar))
    else:
        print("Nu s-a putut inlocui descrierea webinar-ului in fisierul: {}".format(cale_fisier_webinar))

    write_to_file(index_text, cale_fisier_webinar)

if __name__ == '__main__':
    cale_fisier_index = 'c:\\Folder1\\index-webinar-en.html'
    cale_folder_fisiere_webinar = 'c:\\Folder1\\fisiere_html'
    cale_descriere_webinar = 'c:\\Folder1\\descriere_webinar.txt'
    count = 0

    for f in os.listdir(cale_folder_fisiere_webinar):
            if f.endswith('.html'):
                cale_fisier = cale_folder_fisiere_webinar + "\\" + f
                print("FISIER CURENT: ", cale_fisier)
                modifica_fisiere_webinar(cale_fisier_index, cale_fisier, cale_descriere_webinar)
                count += 1
            else:
                continue
    print("Numarul de fisiere modificate: ", count)
