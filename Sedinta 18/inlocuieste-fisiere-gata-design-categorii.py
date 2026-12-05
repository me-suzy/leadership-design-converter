
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import os
import re
import sys
import io

# Verifică dacă stdout există și are un buffer
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
else:
    # Creează un fișier de log pentru output
    log_file = open('script_output.log', 'w', encoding='utf-8')
    sys.stdout = log_file

def update_html_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()

    # Găsește secțiunea între ARTICOL START și ARTICOL FINAL
    pattern = r'(<!-- ARTICOL START -->.*?<!-- ARTICOL FINAL -->)'
    main_section = re.search(pattern, content, re.DOTALL)

    if main_section:
        main_section_content = main_section.group(1)

        # Găsește toate instanțele de articole în secțiunea principală
        article_pattern = r'<div class="blog-box heading-space-half">.*?</div>\s*</div>\s*</div>'
        articles = re.findall(article_pattern, main_section_content, re.DOTALL)

        updated_content = main_section_content

        for article in articles:
            # Extrage informațiile necesare din articol
            title_match = re.search(r'<h3.*?><a href="(.*?)".*?>(.*?)</a></h3>', article)
            date_match = re.search(r'<a href="javascript:void\(0\)" class="color-black">(.*?)</a>', article)
            category_match = re.search(r'<a href="(.*?)" title="(.*?)" class="color-green.*?>(.*?)</a>', article)
            description_match = re.search(r'<p class="mb-35px.*?>(.*?)</p>', article)
            read_more_match = re.search(r'<a href="(.*?)" class="btn-setting.*?>(.*?)</a>', article)

            if all([title_match, date_match, category_match, description_match, read_more_match]):
                # Creează noua structură HTML
                new_article = f'''<article class="blog-box heading-space-half">
    <div class="blog-listing-inner news_item">
        <div class="news_desc">
            <h2 class="custom-h1" itemprop="name">
                <a href="{title_match.group(1)}" class="color-black">{title_match.group(2)}</a>
            </h2>
            <div class="blog-post mt-25px mb-20px d-flex align-items-center flex-wrap flex-lg-row justify-content-start">
                <!--STARTDATES-->
                <i class="fa fa-calendar mx-1"></i>
                <time datetime="{date_match.group(1).split()[-1]}" class="color-black">{date_match.group(1)}</time>
                <div class="color-black mt-lg-0" id="hidden">, in</div>
                <a href="{category_match.group(1)}" title="{category_match.group(2)}" class="color-green font-weight-600 mx-1" id="hidden">{category_match.group(3)}</a>
                <span id="hidden2" class="color-black mr-2 mt-lg-0">by Neculai Fantanaru</span>
                <!--FINNISHDATES-->
            </div>
            <p class="mb-35px color-grey line-height-25px">{description_match.group(1)}</p>
            <a href="{read_more_match.group(1)}" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink">
                {read_more_match.group(2)}<span class="sr-only"> despre {title_match.group(2)}</span>
            </a>
        </div>
    </div>
</article>'''

                # Înlocuiește articolul vechi cu cel nou
                updated_content = updated_content.replace(article, new_article)

        # Înlocuiește întreaga secțiune în conținutul original
        content = content.replace(main_section_content, updated_content)

        # Scrie conținutul actualizat înapoi în fișier
        with open(file_path, 'w', encoding='utf-8') as file:
            file.write(content)

        return True

    return False

# Lista fișierelor de procesat
html_files = [
    'index.html',
    'leadership-and-attitude.html',
    'leadership-magic.html',
    'successful-leadership.html',
    'hr-human-resources.html',
    'leadership-laws.html',
    'total-leadership.html',
    'leadership-that-lasts.html',
    'leadership-principles.html',
    'leadership-plus.html',
    'qualities-of-a-leader.html',
    'top-leadership.html',
    'leadership-impact.html',
    'personal-development.html',
    'leadership-skills-and-abilities.html',
    'real-leadership.html',
    'basic-leadership.html',
    'leadership-360.html',
    'leadership-pro.html',
    'leadership-expert.html',
    'leadership-know-how.html',
    'leadership-journal.html',
    'alpha-leadership.html',
    'leadership-on-off.html',
    'leadership-deluxe.html',
    'leadership-xxl.html',
    'leadership-50-extra.html',
    'leadership-fusion.html',
    'leadership-v8.html',
    'leadership-x3-silver.html',
    'leadership-q2-sensitive.html',
    'leadership-t7-hybrid.html',
    'leadership-n6-celsius.html',
    'leadership-s4-quartz.html',
    'leadership-gt-accent.html',
    'leadership-fx-intensive.html',
    'leadership-iq-light.html',
    'leadership-7th-edition.html',
    'leadership-xs-analytics.html',
    'leadership-z3-extended.html',
    'leadership-ex-elite.html',
    'leadership-w3-integra.html',
    'leadership-sx-experience.html',
    'leadership-y5-superzoom.html',
    'performance-ex-flash.html',
    'leadership-mindware.html',
    'leadership-r2-premiere.html',
    'leadership-y4-titanium.html',
    'leadership-quantum-xx.html',
    'python-scripts-examples.html',
    'lideri-si-atitudine.html',
    'leadership-de-succes.html',
    'hr-resurse-umane.html',
    'legile-conducerii.html',
    'leadership-total.html',
    'leadership-de-durata.html',
    'principiile-conducerii.html',
    'calitatile-unui-lider.html',
    'leadership-de-varf.html',
    'dezvoltare-personala.html',
    'aptitudini-si-abilitati-de-leadership.html',
    'leadership-real.html',
    'leadership-de-baza.html',
    'jurnal-de-leadership.html'
]

# Procesează fiecare fișier
for file_name in html_files:
    file_path = os.path.join(str(WORK_ROOT / 'fisiere_gata'), file_name)
    if os.path.exists(file_path):
        if update_html_file(file_path):
            print(f"Actualizat: {file_name}")
        else:
            print(f"Nu s-au găsit articole de actualizat în: {file_name}")
    else:
        print(f"Fișierul nu a fost găsit: {file_name}")

print("Procesare completă.")

# Închide fișierul de log dacă a fost creat
if 'log_file' in locals():
    log_file.close()