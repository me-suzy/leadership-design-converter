
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import re
import os


def read_text_from_file(file_path):
    """
    Aceasta functie returneaza continutul unui fisier.
    file_path: calea catre fisierul din care vrei sa citesti
    """
    with open(file_path, encoding='utf8', errors='ignore') as f:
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


def replace_white_spaces(tag_name, file_path):
    """
    Aceasta functie modifica textul dintre un tag dat ca argument.
    """
    # citesti textul din fisier
    text = read_text_from_file(file_path)
    # transformam textul din fisier intr-un string
    text = str(text)
    # aici e pattern-ul pentru expresia regex; (.*?) inseamna ca preia tot ce este intre tag-uri
    # modifici expresia regulata in functie de ce tag dai ca argument pentru functie
    articol_pattern = re.compile(r'<!-- ARTICOL START -->[\s\S]*?<!-- ARTICOL FINAL -->[\s\S]*?')

    text_articol = re.findall(articol_pattern, text)
    if len(text_articol) != 0:
        text_articol = str(text_articol[0])
        pattern = re.compile(r'(<!-- ARTICOL START -->.*?<!-- ARTICOL FINAL -->)(<strong>.*?</strong>)(.*?)', flags=re.DOTALL)
        pattern = re.compile(r'<{} class=\".*?\">(.*?)</{}>'.format(tag_name, tag_name))  #legat de {}, da, este ceva specific Python. Este operatorul de formatare. Practic ce face, este sa introducă tag-ul pe care îl vrei în expresia regulată
        # aici se preiau toate textele dintre tag-uri
        tag_texts = re.findall(pattern, text_articol)
        #text_articol = text_articol.replace(r'&nbsp;', r' ')
        new_text_articol = text_articol
        for tag_text in tag_texts:
            # strip taie toate spatiile de la inceputul si finalul text-ului
            # om (nou) = tunde (om (vechi))
            #pastrez aceeasi variabila doar ca stiu ca am un alt continut modificat
            new_text = tag_text.strip()
            m = re.findall('<em>(.*?)</em>', new_text)
            if len(m) >= 1:
                text_em = str(m[0])
                text_em_new = text_em
                text_em_new = text_em_new.replace(r'&nbsp;', r' ')
                text_em_new = text_em_new.strip()
                new_text = new_text.replace(text_em, text_em_new)
            # facem split la text dupa spatiu si apoi unim cuvintele gasite printr-un singur spatiu


            new_text = new_text.replace(r' ,', r',')  # Virgula
            new_text = new_text.replace(r' .', r'.')  # Punct
            new_text = new_text.replace(r' ;', r';')  # Punct și virgulă
            new_text = new_text.replace(r' :', r':')  # Două puncte
            '''
            if len(re.findall('(?! )(<em>.*?</em>)(?! )', new_text, flags=re.MULTILINE)) != 0:
                new_text =  re.sub(r'(?! )(<em>.*?</em>)(?! )', r' \1\2\3 ', new_text, flags=re.MULTILINE)
            '''
            if len(re.findall('</em>', new_text, flags=re.MULTILINE)) != 0:
                # new_text =  re.sub(r'</em>', r'</em> ', new_text, flags=re.MULTILINE)
                new_text = new_text.replace(r'  ', r' ')
            new_text = new_text.replace(r'<em>', r' <em>')
            new_text = new_text.replace(r'  <em>', r' <em>')


            # new_text = new_text.replace(r'</em><em>', r'')
            # new_text = new_text.replace(r'<em></em>', r'')

            # textul nou va fi textul initial, dar care are textul dintre tag-uri inlocuit cu textul prelucrat
            new_text_articol = new_text_articol.replace(tag_text, new_text)
        # la final suprascriem continutul initial al fisierului cu noul continut
        text = text.replace(text_articol, new_text_articol)

        if ('</em><em>' in text) or ('<em></em>' in text):
            print("---Am gasit <em></em>:---- ", file_path)

        write_to_file(text, file_path)
        print("Fisierul modificat cu succes este: ", file_path)
    else:
        print("Fisierul nu are structura corecta: ", file_path)

# &nbsp  &nbsp&nbsp text_initial | tag_text
#     text_initial | tag_text
#  text_initial | new_text

#


def gaseste_nbsp(file_path):
    text_Reg = f.read()

'''
def printeaza_regex():
    text_fisier = '<p class="text_obisnuit">&nbsp;The entire world finally &nbsp;started to observe through a willful obscurity of a time that does not let you change your mind, what they should have seen clearly earlier. In the universe of truth seekers, whose microcosm I discovered myself to be, forged in the heights of a heaven destined for travel through the ages, they have made the most convincing evidence of an advanced omnipresence.</p>'
    text_Reg = re.sub(r'&nbsp;', r' ', text_fisier)
    print("Type: ", type(text_Reg))
    print ("DONE:", text_Reg)
'''

def replace_white_spaces_only_html_php(tag_name, directory_name):
    for root, dirs, files in os.walk(directory_name):
        for f in files:
            if f.endswith('html'):
                file_path = os.path.join(root, f)
                replace_white_spaces(tag_name, file_path)
            else:
                continue

if __name__ == '__main__':   #inainte doar functii
    # setezi numele folderului
    # nu uita de slash-urile duble
    # directory_name = 'c:\\Folder1\\fisiere_html'
    directory_name = str(WORK_ROOT / 'fisiere_gata')
    # setezi numele tag-ului
    tag_name = 'p'
    # apelezi functia care itereaza prin director
    replace_white_spaces_only_html_php(tag_name, directory_name)

    # Regex1  FIND: &nbsp;  REPLACE BY: 1 EMPTY SPACE

    #printeaza_regex() #inchei instructiunea de care am nevoie sa se rezolve problema
