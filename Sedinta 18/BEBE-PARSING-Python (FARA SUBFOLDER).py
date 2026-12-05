
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import requests
import re


# Path to english folder 1

english_folder2 = str(WORK_ROOT / 'fisiere_gata')
# english_folder2 = r"e:\\Carte\\BB\\17 - Site Leadership\\Principal 2022\\ro"
# english_folder2 = r"e:\\Carte\\BB\\17 - Site Leadership\\Principal\\2024 - TRADUCERI\\si"

# english_folder2 = r"e:\\Carte\\BB\\17 - Site Leadership\\NOU WEBSITE\\trinketbox.ro"
# english_folder2 = r"c:\\Folder-Oana\\extracted\\salvate\\"

extension_file = ".html"

use_parse_folder = True

import os

en1_directory = os.fsencode(english_folder2)
en2_directory = os.fsencode(english_folder2)

# 01.02.2022: creare lista keywords care nu trebuie sa intre in keywords
LISTA_CUVINTE_LEGATURA = [
    'in', 'la', 'unei', 'si', 'sa', 'se', 'de', 'prin', 'unde', 'care', 'a', 'sale', 'eu', 'ele', 'noi', 'insele', 'insisi', 'spre', 'catre', 'mine', 'mea', 'meu', 'atunci', 'cand', 'pe', 'insumi', 'proprie', 'propria', 'propriul', 'propriei', 'propriului', 'printre', 'fiindca', 'deoarece', 'incat', 'avea', 'avea', 'avand', 'vor', 'ar', 'inca',
    'al', 'prea', 'lui', 'din', 'ai', 'unui', 'acei', 'un', 'doar', 'tine', 'mult', 'putin', 'deci', 'al', 'primul', 'doilea', 'precum', 'fel', 'deoarece', 'pentru', 'asa', 'tot', 'cu', 'ale', 'sau', 'dintre', 'intre', 'cu', 'ce', 'va', 'fi', 'este', 'cand', 'o',
    'cine', 'aceasta', 'ca', 'dar', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII',
    'to', 'was', 'your', 'you', 'is', 'are', 'iar', 'fara', 'asta', 'pe', 'tu',
    'nu', 'mai', 'ne', 'le', 'intr', 'cum', 'e', 'for', 'she', 'it', 'esti',
    'this', 'that', 'how', 'can', 't', 'must', 'be', 'the', 'and', 'do', 'so', 'or', 'ori',
    'who', 'what', 'if', 'of', 'on', 'i', 'we', 'they', 'them', 'but', 'where', 'by', 'an',
    'mi', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', 'made', 'my', 'me',
    'vom', 'voi', 'ei', 'cat', 'ar', 'putea', 'poti', 'sunteti', 'inca', 'still', 'noi', 'l',
    'ma', 's', 'dupa', 'after', 'under', 'sub', 'niste', 'some', 'those', 'he', 'no', 'too',
    'fac', 'made', 'make', 'cei', 'most', 'face', 'pentru', 'cat', 'cate', 'much', 'more', 'many',
    'sale', 'tale', 'tau', 'has', 'sunt', 'his', 'yours', 'only', 'as', 'toate', 'all', 'tot', 'incat',
    'which', 'ti', 'asa', 'like', 'these', 'because', 'unor', 'caci', 'ele', 'have', 'haven', 'te',
    'cea', 'else', 'imi', 'iti', 'should', 'could', 'not', 'even', 'chiar', 'when', 'ci', 'ne', 'ni',
    'her', 'our', 'alta', 'another', 'other', 'decat', 'acelasi', 'same', 'au', 'had', 'haven', 'hasn',
    'alte', 'alt', 'others', 'ceea', 'cel', 'cele', 'alte', 'despre', 'about', 'acele', 'acel', 'acea',
    'decit', 'with', '_', 'fata', 'towards', 'against', 'cind', 'dinspre', 'fost', 'been', 'era', 'daca',
    'eu', 'el', 'him', 'ea', 'will', 'am', 'cannot', 'between', 'cause', 'may', 'couldn',
    'IN', 'LA', 'UNEI', 'SI', 'SA', 'SE', 'DE', 'PRIN', 'UNDE', 'CARE', 'A',
    'AL', 'PREA', 'LUI', 'DIN', 'AI', 'UNUI', 'ACEI', 'UN', 'DOAR', 'TINE',
    'ALE', 'SAU', 'DINTRE', 'INTRE', 'CU', 'CE', 'VA', 'FI', 'ESTE', 'CAND', 'O',
    'CINE', 'ACEASTA', 'CA', 'DAR', 'TO', 'WAS', 'YOUR', 'YOU', 'IS', 'ARE', 'IAR', 'FARA', 'ASTA', 'PE', 'TU',
    'NU', 'MAI', 'NE', 'LE', 'INTR', 'CUM', 'E', 'FOR', 'SHE', 'IT', 'ESTI',
    'THIS', 'THAT', 'HOW', 'CAN', 'T', 'MUST', 'BE', 'THE', 'AND', 'DO', 'SO', 'OR', 'ORI',
    'WHO', 'WHAT', 'IF', 'OF', 'ON', 'I', 'WE', 'THEY', 'THEM', 'BUT', 'WHERE', 'BY', 'AN',
    'MI', 'MADE', 'MY', 'ME', 'VOM', 'VOI', 'EI', 'CAT', 'AR', 'PUTEA', 'POTI', 'SUNTETI', 'INCA', 'STILL', 'NOI', 'L',
    'MA', 'S', 'DUPA', 'AFTER', 'UNDER', 'SUB', 'NISTE', 'SOME', 'THOSE', 'HE', 'NO', 'TOO',
    'FAC', 'MADE', 'MAKE', 'CEI', 'MOST', 'FACE', 'PENTRU', 'CAT', 'CATE', 'MUCH', 'MORE', 'MANY',
    'SALE', 'TALE', 'TAU', 'HAS', 'SUNT', 'HIS', 'YOURS', 'ONLY', 'AS', 'TOATE', 'ALL', 'TOT', 'INCAT',
    'WHICH', 'TI', 'ASA', 'LIKE', 'THESE', 'BECAUSE', 'UNOR', 'CACI', 'ELE', 'HAVE', 'HAVEN', 'TE',
    'CEA', 'ELSE', 'IMI', 'ITI', 'SHOULD', 'COULD', 'NOT', 'EVEN', 'CHIAR', 'WHEN', 'CI', 'NE', 'NI',
    'HER', 'OUR', 'ALTA', 'ANOTHER', 'OTHER', 'DECAT', 'ACELASI', 'SAME', 'AU', 'HAD', 'HAVEN', 'HASN',
    'ALTE', 'ALT', 'OTHERS', 'CEEA', 'CEL', 'CELE', 'ALTE', 'DESPRE', 'ABOUT', 'ACELE', 'ACEL', 'ACEA',
    'DECIT', 'WITH', '_', 'FATA', 'TOWARDS', 'AGAINST', 'CIND', 'DINSPRE', 'FOST', 'BEEN', 'ERA', 'DACA',
    'EU', 'EL', 'HIM', 'EA', 'WILL', 'AM', 'CANNOT', 'BETWEEN', 'CAUSE', 'MAY', 'COULDN',
    'In', 'La', 'Unei', 'Si', 'Sa', 'Se', 'De', 'Prin', 'Unde', 'Care', 'Al', 'Prea', 'Lui', 'Din', 'Ai', 'Unui',
    'Acei', 'Un', 'Doar', 'Tine', 'Ale', 'Sau', 'Dintre', 'Intre', 'Cu', 'Ce', 'Va', 'Fi', 'Este', 'Cand', 'Cine', 'Aceasta', 'Ca',
    'Dar', 'Ii', 'Iii', 'Iv', 'V', 'Vi', 'Vii', 'Viii', 'To', 'Was', 'Your', 'You', 'Is', 'Are', 'Iar', 'Fara', 'Asta', 'Pe', 'Tu',
    'Nu', 'Mai', 'Ne', 'Le', 'Intr', 'Cum', 'For', 'She', 'It', 'Esti',
    'This', 'That', 'How', 'Can', 'Must', 'Be', 'The', 'And', 'Do', 'So', 'Or', 'Ori',
    'Who', 'What', 'If', 'Of', 'On', 'We', 'They', 'Them', 'But', 'Where', 'By', 'An',
    'Mi', 'Made', 'My', 'Me', 'Vom', 'Voi', 'Ei', 'Cat', 'Ar', 'Putea', 'Poti', 'Sunteti', 'Inca', 'Still', 'Noi',
    'Ma', 'Dupa', 'After', 'Under', 'Sub', 'Niste', 'Some', 'Those', 'He', 'No', 'Too',
    'Fac', 'Made', 'Make', 'Cei', 'Most', 'Face', 'Pentru', 'Cat', 'Cate', 'Much', 'More', 'Many',
    'Sale', 'Tale', 'Tau', 'Has', 'Sunt', 'His', 'Yours', 'Only', 'As', 'Toate', 'All', 'Tot', 'Incat',
    'Which', 'Ti', 'Asa', 'Like', 'These', 'Because', 'Unor', 'Caci', 'Ele', 'Have', 'Haven', 'Te',
    'Cea', 'Else', 'Imi', 'Iti', 'Should', 'Could', 'Not', 'Even', 'Chiar', 'When', 'Ci', 'Ne', 'Ni',
    'Her', 'Our', 'Alta', 'Another', 'Other', 'Decat', 'Acelasi', 'Same', 'Au', 'Had', 'Haven', 'Hasn',
    'Alte', 'Alt', 'Others', 'Ceea', 'Cel', 'Cele', 'Alte', 'Despre', 'About', 'Acele', 'Acel', 'Acea',
    'Decit', 'With', 'Fata', 'Towards', 'Against', 'Cind', 'Dinspre', 'Fost', 'Been', 'Era', 'Daca',
    'Eu', 'El', 'Him', 'Ea', 'Will', 'Am', 'Cannot', 'Between', 'Cause', 'May', 'Couldn', 'destul', 'enough',
    'Destul', 'Enough', 'from', 'FROM', 'From', 'ia', 'Ia', 'IA', 'n', 'N', 'm', 'M'
]

def creeaza_lista_keywords(titlu):
    # imparte titlul in 2 in functie de bara verticala |
    prima_parte_titlu = titlu.split('|')[0]
    # extrage toate cuvintele din prima parte a titlului
    keywords = re.findall(r'(?:\w|-*\!)+', prima_parte_titlu)
    # extrage keyword-urile care nu se gasesc in lista de cuvinte de legatura
    keywords_OK = list()
    for keyword in keywords:
        if keyword not in LISTA_CUVINTE_LEGATURA:
            # adauga keyword-ul cu litere mici
            keywords_OK.append(keyword.lower())
    # returneaza un string in care toate keyword-urile sunt alaturate prin ', '
    return ", ".join(keywords_OK)


def custom_replace(html_content):
    # Ajustați șablonul de căutare pentru a ignora entitățile HTML în conținut
    find_pattern = r'<h3 class="font-weight-normal" itemprop="name"><a href="javascript:void\(0\)" class="color-black">(.*?)</a></h3>'
    replace_pattern = r'<h1 class="custom-h1" itemprop="name">\1</h1>'

    # Înlocuiți fiecare apariție a șablonului de căutare cu șablonul de înlocuire
    replaced_html = re.sub(find_pattern, replace_pattern, html_content)

    return replaced_html

print('Going through english folder')
amount = 1
for file in os.listdir(en1_directory):
    filename = os.fsdecode(file)
    print(filename)
    if filename == 'y_key_e479323ce281e459.html' or filename == 'directory.html':
        continue
    if filename.endswith(extension_file):
        with open(os.path.join(english_folder2, filename), encoding='utf-8') as html:
            html = html.read()

            try:
                with open(os.path.join(english_folder2, filename), encoding='utf-8') as en_html:
                    en_html = en_html.read()

                    # title to meta
                    try:
                        title = re.search('<title.+/title>', html)[0]
                        title_content = re.search('>(.+)<', title)[1]
                    except:
                        pass

                    try:
                        meta_og_title = re.search('<meta property="og:title".*>', en_html)[0]
                        new_meta_og_title = re.sub(r'content=".+"', f'content="{title_content}"', meta_og_title)
                        en_html = en_html.replace(meta_og_title, new_meta_og_title)
                    except:
                        pass

                    try:
                        meta_keywords = re.search('<meta name="keywords".*>', en_html)[0]
                        keywords = creeaza_lista_keywords(title_content)
                        new_meta_keywords = re.sub(r'content=".+"', f'content="{keywords}"', meta_keywords)
                        en_html = en_html.replace(meta_keywords, new_meta_keywords)
                    except:
                        pass

                    try:
                        meta_abstract = re.search('<meta name="abstract".*>', en_html)[0]
                        new_meta_abstract = re.sub(r'content=".+"', f'content="{title_content}"', meta_abstract)
                        en_html = en_html.replace(meta_abstract, new_meta_abstract)
                    except:
                        pass

                    try:
                        meta_Subject = re.search('<meta name="Subject".*>', en_html)[0]
                        new_meta_Subject = re.sub(r'content=".+"', f'content="{title_content}"', meta_Subject)
                        en_html = en_html.replace(meta_Subject, new_meta_Subject)
                    except:
                        pass

                    try:
                        script_pattern = re.compile(r'<script type="application\/ld\+json">([\s\S]*?)</script>')
                        scripts = re.findall(script_pattern, en_html)
                        if len(scripts) == 2:
                            script = scripts[1]
                            name = re.search('"name":.+', script)[0]
                            new_name = re.sub(r':.+"', f': "{title_content}"', name)
                            en_html = en_html.replace(name, new_name)
                        else:
                            print("Nu exista al doilea script")
                    except:
                        print("Scripts not found")

                    try:
                        headline = re.search('"headline":.+', en_html)[0]
                        new_headline = re.sub(r':.+', f': "{title_content}",', headline)
                        en_html = en_html.replace(headline, new_headline)
                    except:
                        pass

                    try:
                        keywords = re.search('"keywords":.+', en_html)[0]
                        new_keywords = re.sub(r':.+', f': "{title_content}",', keywords)
                        en_html = en_html.replace(keywords, new_keywords)
                    except:
                        pass

                    # canonical to meta og:url and @id
                    try:
                        canonical_content = re.search('<link rel="canonical" href="(.+)".*>', html)[1]
                    except:
                        pass

                    try:
                        og_url = re.search('<meta property="og:url".*>', en_html)[0]
                        new_og_url = re.sub(r'content=".+"', f'content="{canonical_content}"', og_url)
                        en_html = en_html.replace(og_url, new_og_url)
                    except:
                        pass

                    try:
                        id = re.search('"@id":.+', en_html)[0]
                        new_id = re.sub(r':.+', f': "{canonical_content}"', id)
                        en_html = en_html.replace(id, new_id)
                    except:
                        pass

                    try:
                        url2 = re.search('"url":.+",', en_html)[0]
                        new_url2 = re.sub(r':.+', f': "{canonical_content}",', url2)
                        en_html = en_html.replace(url2, new_url2)
                    except:
                        pass

                    # meta description to og:description and description
                    try:
                        meta = re.search('<meta name="description".+>', html)[0]
                        meta_description = re.search('<meta name="description" content="(.+)".*>', html)[1]
                    except:
                        pass

                    try:
                        og_description = re.search('<meta property="og:description".+>', en_html)[0]
                        new_og_description = re.sub(r'content=".+"', f'content="{meta_description}"', og_description)
                        en_html = en_html.replace(og_description, new_og_description)
                    except:
                        pass

                    try:
                        result = re.findall('"description":.+', en_html)
                        for match in result:
                            new_description = re.sub(r':.+', f': "{meta_description}",', match, 1)
                            en_html = en_html.replace(match, new_description)
                    except:
                        pass

                    try:
                        en_html = re.sub('<meta name="description".+>', meta, en_html)
                    except:
                        pass

                    try:
                        en_html = re.sub('<title.+/title>', title, en_html)
                    except:
                        pass

                    # Aplicați funcția de înlocuire personalizată
                    en_html = custom_replace(en_html)

                    # Adăugați aici noile operațiuni de find and replace
                    # 1. Ștergerea liniei cu comentariul item_id
                    en_html = re.sub(r'<!-- \$item_id(.*?) -->\n?', '', en_html)

                    # 2. Înlocuirea tag-ului meta viewport
                    old_viewport = '<meta content="width=device-width, initial-scale=1, shrink-to-fit=no" name="viewport">'
                    new_viewport = '<meta name="viewport" content="width=device-width, initial-scale=1">'
                    en_html = en_html.replace(old_viewport, new_viewport)

                    # 3. Înlocuirea http:// cu https://
                    en_html = en_html.replace('http://', 'https://')
                    en_html = en_html.replace('© 2022 Copyright', '© 2024 Copyright')
                    en_html = en_html.replace('<li><a href="#">Privacy</a></li>', '')
                    en_html = en_html.replace('<li><a href="#">Terms and Conditions</a></li>', '')
                    en_html = en_html.replace('<a href="#">', '<a href="javascript:void(0);" role="button" aria-expanded="false">')
                    en_html = en_html.replace('&copy; 2022 Neculai Fantanaru', '&copy; 2024 Neculai Fantanaru')
                    en_html = en_html.replace('<br /></p>', '</p>')


                    # 4. Înlocuirea link-ului logo-ului
                    old_logo_link = '''<a href="#." class="banner-logo">
                        <img src="creative-studio/img/logo.png" alt="img">
                    </a>'''
                    new_logo_link = '''<a href="javascript:void(0);" class="banner-logo" role="button" aria-expanded="false">
                        <img src="creative-studio/img/logo.png" alt="Logo">
                    </a>'''
                    en_html = en_html.replace(old_logo_link, new_logo_link)

            except FileNotFoundError:
                continue

        print(f'{filename} parsed ({amount})')
        amount += 1
        if use_parse_folder:
            try:
                with open(os.path.join(english_folder2+r'', ''+filename), 'w', encoding='utf-8') as new_html:
                    new_html.write(en_html)
            except:
                os.mkdir(english_folder2+r'')
                with open(os.path.join(english_folder2+r'', ''+filename), 'w', encoding='utf-8') as new_html:
                    new_html.write(en_html)
        else:
            with open(os.path.join(english_folder2, 'parsed_'+filename), 'w', encoding='utf-8') as html:
                html.write(en_html)

print("Processing complete. All files have been updated with the new changes.")