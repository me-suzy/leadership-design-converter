
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
SITE_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_SITE_ROOT", str(SCRIPT_DIR.parent / "site")))
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import os
import re
from html import escape
from pathlib import Path
from bs4 import BeautifulSoup, Comment
import time

def get_ro_equivalent_from_flags(file_path):
    """Extrage link-ul RO din secțiunea FLAGS a fișierului EN"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        # Caută secțiunea FLAGS
        flags_section = soup.find('div', class_='country-wrapper')
        if not flags_section:
            return None

        # Caută primul link cu cunt_code="+40" (România)
        ro_link = flags_section.find('a', attrs={'cunt_code': '+40'})
        if ro_link and ro_link.get('href'):
            ro_url = ro_link.get('href')
            # Extrage numele fișierului
            if 'neculaifantanaru.com/' in ro_url:
                ro_filename = ro_url.split('neculaifantanaru.com/')[-1]
                return ro_filename

        return None
    except Exception as e:
        print(f"    Eroare la extragerea link-ului RO: {e}")
        return None

def get_image_from_ro_equivalent(en_file_path, ro_folder):
    """Extrage imaginea din fișierul RO echivalent"""
    try:
        if not os.path.isfile(en_file_path):
            return None, None

        ro_filename = get_ro_equivalent_from_flags(en_file_path)
        if not ro_filename:
            return None, None

        current = Path(ro_folder)
        archive = current.parent / "----------OLD" / "ro"
        for folder in (current, archive):
            img_src, img_alt = get_image_from_local_file(folder / ro_filename)
            if img_src:
                return img_src, img_alt
        return None, None

    except Exception as e:
        return None, None

def get_image_from_local_file(file_path):
    """Extrage imaginea din fișierul HTML local"""
    try:
        if not os.path.exists(file_path):
            return None, None

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        # Caută imaginea în feature-img-wrap
        feature_img = soup.find('div', class_='feature-img-wrap')
        if feature_img:
            img = feature_img.find('img')
            if img and img.get('src'):
                img_src = img.get('src')
                img_alt = img.get('alt', '')
                return img_src, img_alt

            # Caută iframe pentru video YouTube
            iframe = feature_img.find('iframe')
            if iframe and 'youtube.com/embed/' in str(iframe.get('src', '')):
                iframe_src = iframe.get('src')
                video_id = iframe_src.split('/embed/')[-1].split('?')[0]
                thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
                title = iframe.get('title', 'Video YouTube')
                return thumbnail_url, title

        # Fallback - caută orice imagine cu 'images/'
        for img in soup.find_all('img'):
            src = img.get('src', '')
            if 'images/' in src and not src.endswith('.gif'):
                return src, img.get('alt', '')

        return None, None

    except Exception as e:
        return None, None

def get_image_and_lead_from_local_folders(url, priority_folder, individual_files_folder, ro_folder):
    """Extrage imaginea și lead-ul din fișiere locale"""
    try:
        # Extrage numele fișierului din URL
        if url.startswith('https://neculaifantanaru.com/en/'):
            file_name = url.replace('https://neculaifantanaru.com/en/', '')
        elif url.startswith('https://neculaifantanaru.com/'):
            file_name = url.replace('https://neculaifantanaru.com/', '')
        else:
            return None, None, ""

        if not file_name.endswith('.html'):
            file_name += '.html'

        # Caută fișierul EN în folder prioritar
        priority_path = os.path.join(priority_folder, file_name)

        individual = Path(individual_files_folder)
        archive = individual.parent / "----------OLD" / "en"
        for article in (priority_path, individual / file_name, archive / file_name):
            img_src, img_alt = get_image_from_ro_equivalent(article, ro_folder)
            if not img_src:
                img_src, img_alt = get_image_from_local_file(article)
            if img_src:
                return img_src, img_alt, ""

        return None, None, ""

    except Exception as e:
        return None, None, ""

def process_html_file(file_path, priority_folder, individual_files_folder, ro_folder, base_url="https://neculaifantanaru.com"):
    """Procesează fișierul HTML - identifică articolele cu structura simplă și le transformă"""
    
    print(f"\n{'='*60}")
    print(f"Procesez: {os.path.basename(file_path)}")
    print(f"{'='*60}")

    try:
        # Citește fișierul
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content

        # Verifică dacă există deja structura cu imagini
        if 'article-card-new' in content:
            print(f"  → Fișierul are deja structura cu imagini. Skip.")
            return

        source_images = {}
        if Path(file_path).name == "python-scripts-examples.html":
            source = Path(str(WORK_ROOT / 'fisiere_html')) / Path(file_path).name
            if source.is_file():
                source_page = BeautifulSoup(source.read_text(encoding="utf-8-sig"), "html.parser")
                thumbnail = "images/python-scripts-examples-en-thumb.jpg"
                for image in source_page.select(f'a[href] > img[src="{base_url}/{thumbnail}"]'):
                    source_images[image.parent["href"]] = thumbnail, image.get("alt", "")

        # Adaugă CSS dacă nu există
        css_code = '''    <style type="text/css">
        .article-card-new { padding: 15px; margin-bottom: 20px; border-bottom: 1px solid #eee; }
        .desktop-layout .article-header { display: flex; gap: 20px; align-items: flex-start; }
        .desktop-layout .article-image-container { flex-shrink: 0; width: 180px; }
        .desktop-layout .article-card-img { width: 100%; height: 135px; object-fit: cover; border-radius: 8px; box-shadow: 0 3px 15px rgba(0,0,0,0.12); }
        .desktop-layout .article-header-content { flex: 1; padding-top: 10px; }
        .desktop-layout .article-spacing { height: 10px; }
        .desktop-layout .article-body { margin-top: 10px; }
        .mobile-layout { text-align: left; }
        .mobile-image-container { width: 100%; margin-bottom: 15px; }
        .mobile-article-img { width: 100%; height: 200px; object-fit: cover; border-radius: 8px; }
        .mobile-title { margin-bottom: 15px; }
        .mobile-lead { margin-bottom: 15px; }
        .mobile-date { margin-bottom: 20px; }
    </style>'''

        if 'article-card-new' not in content:
            head_pos = content.find('</head>')
            if head_pos != -1:
                content = content[:head_pos] + css_code + '\n' + content[head_pos:]

        # Găsește secțiunea între comentarii
        start_pattern = r'<!-- ARTICOL START -->'
        end_pattern = r'<!-- ARTICOL FINAL -->'
        
        match = re.search(start_pattern + r'(.*?)' + end_pattern, content, re.DOTALL)
        if not match:
            print(f"  ✗ Nu găsesc secțiunea ARTICOL START/FINAL")
            return

        articles_section = match.group(1)
        
        # Parsează secțiunea cu articole folosind BeautifulSoup
        soup_section = BeautifulSoup(articles_section, 'html.parser')
        
        # Găsește toate articolele (pot fi article sau div cu clasa blog-box)
        found_articles = soup_section.find_all(['article', 'div'], class_='blog-box')
        
        print(f"  → Găsite {len(found_articles)} articole (article/div)")

        if not found_articles:
            print(f"  ✗ Nu am găsit articole")
            return

        # Procesează fiecare articol
        new_articles = []
        processed_count = 0

        for i, article_tag in enumerate(found_articles):
            article_html = str(article_tag)

            # Verifică dacă articolul are deja structura cu imagini
            if 'article-card-new' in article_html:
                print(f"  → Articolul {i+1} are deja structura cu imagini. Skip.")
                new_articles.append(article_html)
                continue

            try:
                # Extrage datele direct din tag-ul găsit (soup)
                
                # Titlu: h2 sau h3
                title_link = article_tag.find(['h2', 'h3'], class_='custom-h1')
                if not title_link:
                    title_link = article_tag.find(['h2', 'h3'])
                
                if not title_link:
                    # Încearcă să găsească link direct care conține un h2/h3
                    link_tag = article_tag.find('a')
                    if link_tag and link_tag.find(['h2', 'h3']):
                        title_link = link_tag.find(['h2', 'h3'])
                    else:
                        new_articles.append(article_html)
                        continue

                # Extrage link-ul și titlul
                link_tag = title_link.find('a')
                if not link_tag:
                    if title_link.parent.name == 'a':
                        link_tag = title_link.parent
                    else:
                        # Poate titlul e doar text în h2? Căutăm primul a din articol
                        link_tag = article_tag.find('a')
                        if not link_tag:
                            new_articles.append(article_html)
                            continue

                title = link_tag.get_text(strip=True)
                url = link_tag.get('href', '')
                
                # Data
                time_elem = article_tag.find('time')
                date = time_elem.get_text(strip=True).replace('On ', '') if time_elem else ""
                
                # Categoria
                category_link = article_tag.find('a', class_='color-green')
                category = category_link.get_text(strip=True) if category_link else ""
                category_url = category_link.get('href', '') if category_link else ""
                
                # Autorul - Logica nouă
                # 1. Caută span hidden2
                author_elem = article_tag.find('span', id='hidden2')
                if author_elem:
                    author = author_elem.get_text(strip=True).replace('by ', '')
                else:
                    # 2. Caută textul "by" sau link către autor
                    author = "Neculai Fantanaru" # Default
                    # Caută linkuri care conțin 'neculai-fantanaru' sau 'ionel-balauta' etc
                    for a_tag in article_tag.find_all('a'):
                        href = a_tag.get('href', '').lower()
                        if 'neculai-fantanaru' in href or 'autor' in href:
                             author = a_tag.get_text(strip=True)
                             break
                
                # Descrierea
                desc_p = article_tag.find('p', class_='mb-35px')
                if not desc_p:
                    desc_p = article_tag.find('p', class_='color-grey line-height-25px')
                # Fallback descriere - primul paragraf consistent
                if not desc_p:
                    for p in article_tag.find_all('p'):
                         if len(p.get_text(strip=True)) > 30:
                             desc_p = p
                             break
                
                description = desc_p.get_text(strip=True) if desc_p else ""

                # URL complet
                if url.startswith('/'):
                    full_url = base_url + url
                elif not url.startswith('http'):
                    full_url = base_url + '/' + url
                else:
                    full_url = url

                # Extrage imaginea
                img_src, img_alt, _ = get_image_and_lead_from_local_folders(
                    full_url, priority_folder, individual_files_folder, ro_folder
                )

                # URL complet pentru imagine
                if img_src and img_src.startswith('/'):
                    img_src = base_url + img_src
                elif img_src and not img_src.startswith('http'):
                    img_src = base_url + '/' + img_src
                elif not img_src:
                    # The final design stage stages relative assets for file:// previews.
                    img_src, img_alt = source_images.get(full_url, (None, None))
                    if not img_src:
                        print(f"    Imagine indisponibilă pentru {title}")

                # Extrage anul din dată pentru datetime
                datetime_year = ""
                if date:
                    year_match = re.search(r'\d{4}', date)
                    if year_match:
                        datetime_year = year_match.group(0)

                # Folosim tag-ul original (article sau div)
                tag_name = article_tag.name

                # Creează noul HTML
                url = escape(url, quote=True)
                category_url = escape(category_url, quote=True)
                desktop_image = mobile_image = ""
                if img_src:
                    img_src = escape(img_src, quote=True)
                    img_alt = escape(img_alt or title, quote=True)
                    desktop_image = f'''                    <div class="article-image-container">
                        <a href="{url}">
                            <img src="{img_src}" alt="{img_alt}" class="article-card-img">
                        </a>
                    </div>
'''
                    mobile_image = f'''                <div class="mobile-image-container">
                    <a href="{url}">
                        <img src="{img_src}" alt="{img_alt}" class="mobile-article-img">
                    </a>
                </div>
'''

                title = escape(title, quote=False)
                description = escape(description, quote=False)
                date = escape(date, quote=False)
                category = escape(category, quote=False)
                author = escape(author, quote=False)
                new_article_html = f'''                    <{tag_name} class="blog-box heading-space-half">
    <div class="blog-listing-inner news_item">
        <div class="article-card-new">
            <!-- Layout DESKTOP -->
            <div class="desktop-layout d-none d-md-block">
                <div class="article-header d-flex">
{desktop_image}                    <div class="article-header-content">
                        <h2 class="custom-h1" itemprop="name">
                            <a href="{url}" class="color-black">{title}</a>
                        </h2>
                        <div class="article-spacing"></div>
                        <div class="article-spacing"></div>
                        <div class="blog-post d-flex align-items-center flex-wrap">
                            <i class="fa fa-calendar mx-1"></i>
                            <time datetime="{datetime_year}" class="color-black">{date}, in</time>
                            <a href="{category_url}" class="color-green font-weight-600 mx-1">{category}</a>
                        </div>
                        <div class="author-info color-black">by {author}</div>
                    </div>
                </div>
                <div class="article-body">
                    <div class="article-spacing"></div>
                    <div class="article-spacing"></div>
                    <p class="color-grey line-height-25px">{description}</p>
                    <a href="{url}" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink">
                        read more<span class="sr-only"> about {title}</span>
                    </a>
                </div>
            </div>
            <!-- Layout MOBIL -->
            <div class="mobile-layout d-block d-md-none">
{mobile_image}                <h2 class="custom-h1 mobile-title">
                    <a href="{url}" class="color-black">{title}</a>
                </h2>
                <p class="color-grey line-height-25px mobile-lead">{description}</p>
                <div class="blog-post mobile-date">
                    <i class="fa fa-calendar mx-1"></i>
                    <time datetime="{datetime_year}" class="color-black">{date}, in</time>
                    <a href="{category_url}" class="color-green font-weight-600 mx-1">{category}</a>
                </div>
                <a href="{url}" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink mobile-read-more">
                    Read More<span class="sr-only"> about {title}</span>
                </a>
            </div>
        </div>
    </div>
</{tag_name}>'''

                new_articles.append(new_article_html)
                processed_count += 1
                print(f"  ✓ Articol {i+1} procesat: {title[:50]}...")

            except Exception as e:
                print(f"  ✗ Eroare la articolul {i+1}: {e}")
                new_articles.append(article_html)
                continue

        # Înlocuiește secțiunea cu articolele noi
        if processed_count > 0:
            new_articles_content = '\n' + '\n'.join(new_articles) + '\n\t\t\t\t\t'
            new_content = content.replace(articles_section, new_articles_content)

            if new_content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"\n  ✓ SALVAT: {processed_count} articole procesate în {os.path.basename(file_path)}")
            else:
                print(f"\n  - Neschimbat: {os.path.basename(file_path)}")
        else:
            print(f"\n  - Niciun articol procesat în {os.path.basename(file_path)}")

    except Exception as e:
        print(f"  ✗ Eroare la procesarea {file_path}: {e}")
        import traceback
        traceback.print_exc()

def main():
    # Lista fișierelor categorii EN
    category_files = [
        "index.html", "leadership-and-attitude.html", "leadership-magic.html",
        "successful-leadership.html", "hr-human-resources.html", "leadership-laws.html",
        "total-leadership.html", "leadership-that-lasts.html", "leadership-principles.html",
        "leadership-plus.html", "qualities-of-a-leader.html", "top-leadership.html",
        "leadership-impact.html", "personal-development.html", "leadership-skills-and-abilities.html",
        "real-leadership.html", "basic-leadership.html", "leadership-360.html",
        "leadership-pro.html", "leadership-expert.html", "leadership-know-how.html",
        "leadership-journal.html", "alpha-leadership.html", "leadership-on-off.html",
        "leadership-deluxe.html", "leadership-xxl.html", "leadership-50-extra.html",
        "leadership-fusion.html", "leadership-v8.html", "leadership-x3-silver.html",
        "leadership-q2-sensitive.html", "leadership-t7-hybrid.html", "leadership-n6-celsius.html",
        "leadership-s4-quartz.html", "leadership-gt-accent.html", "leadership-fx-intensive.html",
        "leadership-iq-light.html", "leadership-7th-edition.html", "leadership-xs-analytics.html",
        "leadership-z3-extended.html", "leadership-ex-elite.html", "leadership-w3-integra.html",
        "leadership-sx-experience.html", "leadership-y5-superzoom.html", "performance-ex-flash.html",
        "leadership-mindware.html", "leadership-r2-premiere.html", "leadership-y4-titanium.html",
        "leadership-quantum-xx.html", "python-scripts-examples.html"
    ]

    # Căile folderelor
    priority_folder = str(WORK_ROOT / 'fisiere_gata')
    individual_files_folder = str(SITE_ROOT / 'Principal 2022' / 'en')
    ro_folder = str(SITE_ROOT / 'Principal 2022' / 'ro')

    print("="*60)
    print("SCRIPT: Adaugă imagini în categorii EN (FIX)")
    print("="*60)
    print(f"Folder prioritar (categorii): {priority_folder}")
    print(f"Folder fișiere individuale EN: {individual_files_folder}")
    print(f"Folder fișiere RO (pentru imagini): {ro_folder}")
    print("="*60)

    # Procesez doar fișierele din lista categorii care există în folderul prioritar
    processed_files = 0
    for file_name in category_files:
        file_path = os.path.join(priority_folder, file_name)
        if os.path.exists(file_path):
            process_html_file(file_path, priority_folder, individual_files_folder, ro_folder)
            processed_files += 1
        else:
            print(f"\n- Nu există în folder prioritar: {file_name}")
        print("-" * 60)

    print(f"\n{'='*60}")
    print(f"Finalizat! Procesate {processed_files} fișiere.")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()



