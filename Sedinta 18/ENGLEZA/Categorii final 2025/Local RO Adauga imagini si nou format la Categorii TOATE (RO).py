import os
import requests
from bs4 import BeautifulSoup, Comment
import time

def get_local_file_path_from_url(url, base_local_path):
    """Convertește URL-ul într-o cale de fișier local pentru versiunea RO"""
    if 'neculaifantanaru.com/' in url:
        # Pentru RO, URL-urile nu au /en/ în cale
        if '/en/' in url:
            filename = url.split('/en/')[-1]
        else:
            # Extrage direct numele fișierului din URL
            filename = url.split('neculaifantanaru.com/')[-1]
        
        if not filename.endswith('.html'):
            filename += '.html'
        return os.path.join(base_local_path, filename)
    return None

def get_image_from_local_file(local_file_path):
    """Extrage imaginea din fișierul local"""
    print(f"    Citesc fișierul local: {local_file_path}")
    
    try:
        if not os.path.exists(local_file_path):
            print(f"    Fișierul local nu există: {local_file_path}")
            return None, None
            
        with open(local_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        print(f"    Fișier local citit cu succes, lungime: {len(content)} caractere")
        soup = BeautifulSoup(content, 'html.parser')

        # Caută imaginea în feature-img-wrap
        feature_img = soup.find('div', class_='feature-img-wrap')
        if not feature_img:
            print(f"    Nu s-a găsit div class='feature-img-wrap'")
            return None, None
        
        print(f"    Găsit feature-img-wrap")
        
        # Mai întâi caută imagine directă
        img = feature_img.find('img')
        if img and img.get('src'):
            img_src = img.get('src')
            img_alt = img.get('alt', '')
            print(f"    Găsită imagine directă: {img_src}")
            print(f"    Alt text: '{img_alt}'")
            return img_src, img_alt

        # Caută iframe pentru video - atât direct cât și înglobat
        print(f"    Nu s-a găsit imagine directă, caut iframe...")
        
        # Caută iframe direct în feature-img-wrap
        iframe = feature_img.find('iframe')
        if iframe:
            print(f"    Găsit iframe direct în feature-img-wrap")
            iframe_src = iframe.get('src', '')
            if 'youtube.com/embed/' in iframe_src:
                video_id = iframe_src.split('/embed/')[-1].split('?')[0]
                thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
                title = iframe.get('title', 'Video YouTube')
                print(f"    Video YouTube găsit:")
                print(f"        Video ID: {video_id}")
                print(f"        Thumbnail: {thumbnail_url}")
                print(f"        Title: {title}")
                return thumbnail_url, title
        
        # Caută iframe înglobat în div-uri
        print(f"    Nu s-a găsit iframe direct, caut iframe înglobat...")
        embed_div = feature_img.find('div', class_='embed-responsive')
        if embed_div:
            print(f"    Găsit div class='embed-responsive'")
            iframe = embed_div.find('iframe')
            if iframe:
                print(f"    Găsit iframe în embed-responsive")
                iframe_src = iframe.get('src', '')
                print(f"    Iframe src: {iframe_src}")
                if 'youtube.com/embed/' in iframe_src:
                    video_id = iframe_src.split('/embed/')[-1].split('?')[0]
                    thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
                    title = iframe.get('title', 'Video YouTube')
                    print(f"    Video YouTube înglobat găsit:")
                    print(f"        Video ID: {video_id}")
                    print(f"        Thumbnail: {thumbnail_url}")
                    print(f"        Title: {title}")
                    return thumbnail_url, title
                else:
                    print(f"    Iframe nu conține YouTube embed")
            else:
                print(f"    Nu s-a găsit iframe în embed-responsive")
        else:
            print(f"    Nu s-a găsit div class='embed-responsive'")

        # Fallback - caută orice imagine în pagină
        print(f"    Fallback: caut orice imagine cu 'images/' în src...")
        all_images = soup.find_all('img')
        print(f"    Total imagini găsite în pagină: {len(all_images)}")
        
        for i, img in enumerate(all_images):
            src = img.get('src', '')
            alt = img.get('alt', '')
            print(f"        Imaginea {i+1}: src='{src}' alt='{alt}'")
            if 'images/' in src and not src.endswith('.gif'):
                print(f"    Găsită imagine fallback validă: {src}")
                return src, alt
                
        print(f"    Nicio imagine validă găsită în pagină")
        return None, None
        
    except Exception as e:
        print(f"    Eroare la citirea fișierului local: {str(e)}")
        return None, None

def get_lead_from_local_file(local_file_path):
    """Extrage lead-ul din fișierul local"""
    try:
        print(f"    Extrag lead din fișier local: {local_file_path}")
        
        if not os.path.exists(local_file_path):
            print(f"    Fișierul local nu există pentru lead")
            return ""
            
        with open(local_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        soup = BeautifulSoup(content, 'html.parser')
        
        # Caută lead-ul în <h2 class="text_obisnuit2">
        lead_h2 = soup.find('h2', class_='text_obisnuit2')
        if lead_h2:
            lead_text = lead_h2.get_text(strip=True)
            print(f"    Lead găsit în h2: {lead_text[:100]}...")
            return lead_text
        
        # Fallback: caută în div cu itemprop="articleBody"
        article_body = soup.find('div', itemprop='articleBody')
        if article_body:
            # Caută primul paragraf cu text
            for p in article_body.find_all(['p', 'h2']):
                if p.get_text(strip=True) and len(p.get_text(strip=True)) > 20:
                    lead_text = p.get_text(strip=True)
                    print(f"    Lead găsit în articleBody: {lead_text[:100]}...")
                    return lead_text
        
        print(f"    Nu s-a găsit lead în fișierul local")
        return ""
        
    except Exception as e:
        print(f"    Eroare la extragerea lead-ului din fișier local: {str(e)}")
        return ""

def has_default_image(content):
    """Verifică dacă fișierul conține deja imaginea default"""
    return 'https://neculaifantanaru.com/images/default-article.jpg' in content

def process_html_file(file_path, local_files_base_path, base_url="https://neculaifantanaru.com"):
    """Procesează fișierul HTML pentru versiunea română"""

    print(f"\n{'='*60}")
    print(f"Procesez: {os.path.basename(file_path)}")
    print(f"{'='*60}")

    try:
        # Citește fișierul
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content
        
        # Verifică dacă fișierul are imagini corecte (nu default)
        if not has_default_image(content):
            print(f"SKIP: Fișierul are deja imagini corecte, nu necesită procesare")
            return

        print(f"Fișierul conține imagini default, necesită procesare")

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
                print(f"CSS adăugat în <head>")

        # Parsează HTML pentru a găsi articolele
        soup = BeautifulSoup(content, 'html.parser')
        print(f"HTML parsat pentru căutarea articolelor")

        # Găsește comentariile
        start_comment = None
        end_comment = None

        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment_text = str(comment).strip()
            if 'ARTICOL START' in comment_text:
                start_comment = comment
                print(f"Găsit comentariu START: {comment_text}")
            elif 'ARTICOL FINAL' in comment_text:
                end_comment = comment
                print(f"Găsit comentariu FINAL: {comment_text}")

        if not start_comment or not end_comment:
            print(f"Nu găsesc comentariile necesare în {file_path}")
            return

        # Găsește toate articolele între comentarii
        current = start_comment.next_sibling
        articles = []

        print(f"Caut articole între comentarii...")
        while current and current != end_comment:
            if hasattr(current, 'name') and current.name:
                element_class = current.get('class', []) if hasattr(current, 'get') else []
                if current.name == 'article' and element_class and 'blog-box' in element_class:
                    articles.append(current)
                    print(f"    Articol găsit #{len(articles)}")
                    
            current = current.next_sibling

        print(f"Total articole găsite: {len(articles)}")

        if not articles:
            print(f"Nu am găsit articole în {file_path}")
            return

        # Procesează fiecare articol
        new_articles = []

        for i, article in enumerate(articles):
            print(f"\nProcesez articolul {i+1}/{len(articles)}")
            print(f"{'─'*40}")

            try:
                # Extrage datele din articol
                title_link = article.find('h2', class_='custom-h1')
                if not title_link:
                    print(f"Nu s-a găsit h2 class='custom-h1'")
                    continue

                link_tag = title_link.find('a')
                if not link_tag:
                    print(f"Nu s-a găsit tag <a> în h2")
                    continue

                title = link_tag.get_text(strip=True)
                url = link_tag.get('href')
                print(f"Titlu: {title}")
                print(f"URL: {url}")

                # Data
                time_elem = article.find('time')
                date = time_elem.get_text(strip=True).replace('On ', '') if time_elem else ""
                print(f"Data: {date}")

                # Categoria
                category_link = article.find('a', class_='color-green')
                category = category_link.get_text(strip=True) if category_link else ""
                category_url = category_link.get('href') if category_link else ""
                print(f"Categorie: {category}")

                # Autorul
                author_elem = article.find('span', id='hidden2')
                author = author_elem.get_text(strip=True).replace('by ', '') if author_elem else "Neculai Fantanaru"
                print(f"Autor: {author}")

                # Convertește URL-ul la cale de fișier local
                local_file_path = get_local_file_path_from_url(url, local_files_base_path)
                if not local_file_path:
                    print(f"Nu pot determina calea fișierului local din URL: {url}")
                    continue

                print(f"Cale fișier local: {local_file_path}")

                # Căutare descriere
                description = ""
                
                # Mai întâi caută în <p class="mb-35px">
                desc_p = article.find('p', class_='mb-35px')
                if desc_p:
                    description = desc_p.get_text(strip=True)
                    print(f"Descriere găsită în p.mb-35px: {description[:100]}...")
                
                # Dacă nu găsește, caută în <h2 class="text_obisnuit2"> în articol
                if not description:
                    desc_h2 = article.find('h2', class_='text_obisnuit2')
                    if desc_h2:
                        description = desc_h2.get_text(strip=True)
                        print(f"Descriere găsită în h2.text_obisnuit2: {description[:100]}...")

                # Dacă încă nu avem descriere, încearcă să o extragă din fișierul local
                if not description:
                    print(f"Nu am găsit descriere în articol, extrag din fișier local...")
                    description = get_lead_from_local_file(local_file_path)

                # Extrage imaginea din fișierul local
                img_src, img_alt = get_image_from_local_file(local_file_path)

                if not img_src:
                    print(f"    Nu am găsit imagine - folosesc default")
                    img_src = "https://neculaifantanaru.com/images/default-article.jpg"
                    img_alt = title
                else:
                    print(f"    Imagine găsită: {img_src}")

                # URL complet pentru imagine
                if img_src and img_src.startswith('/'):
                    img_src = "https://neculaifantanaru.com" + img_src
                elif img_src and not img_src.startswith('http'):
                    img_src = "https://neculaifantanaru.com/" + img_src

                print(f"URL final imagine: {img_src}")
                print(f"Descriere finală: {description[:100]}...")

                # Creează noul HTML cu "despre" în loc de "about"
                new_article_html = f'''					<article class="blog-box heading-space-half">
    <div class="blog-listing-inner news_item">
        <div class="article-card-new">
            <!-- Layout DESKTOP -->
            <div class="desktop-layout d-none d-md-block">
                <div class="article-header d-flex">
                    <div class="article-image-container">
                        <a href="{url}">
                            <img src="{img_src}" alt="{img_alt}" class="article-card-img">
                        </a>
                    </div>
                    <div class="article-header-content">
                        <h2 class="custom-h1" itemprop="name">
                            <a href="{url}" class="color-black">{title}</a>
                        </h2>
                        <div class="article-spacing"></div>
                        <div class="article-spacing"></div>
                        <div class="blog-post d-flex align-items-center flex-wrap">
                            <i class="fa fa-calendar mx-1"></i>
                            <time datetime="{date.split()[-1]}" class="color-black">{date}, in</time>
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
                        read more<span class="sr-only"> despre {title}</span>
                    </a>
                </div>
            </div>
            <!-- Layout MOBIL -->
            <div class="mobile-layout d-block d-md-none">
                <div class="mobile-image-container">
                    <a href="{url}">
                        <img src="{img_src}" alt="{img_alt}" class="mobile-article-img">
                    </a>
                </div>
                <h2 class="custom-h1 mobile-title">
                    <a href="{url}" class="color-black">{title}</a>
                </h2>
                <p class="color-grey line-height-25px mobile-lead">{description}</p>
                <div class="blog-post mobile-date">
                    <i class="fa fa-calendar mx-1"></i>
                    <time datetime="{date.split()[-1]}" class="color-black">{date}, in</time>
                    <a href="{category_url}" class="color-green font-weight-600 mx-1">{category}</a>
                </div>
                <a href="{url}" class="btn-setting color-black btn-hvr-up btn-blue btn-hvr-pink mobile-read-more">
                    Read More<span class="sr-only"> despre {title}</span>
                </a>
            </div>
        </div>
    </div>
</article>'''

                new_articles.append(new_article_html)
                print(f"Articol procesat și adăugat în lista finală")
                time.sleep(0.2)

            except Exception as e:
                print(f"Eroare la procesarea articolului: {str(e)}")
                continue

        # Înlocuiește în conținutul original
        if new_articles:
            print(f"\nSalvez {len(new_articles)} articole procesate...")
            start_pos = content.find('<!-- ARTICOL START -->')
            end_pos = content.find('<!-- ARTICOL FINAL -->')

            if start_pos != -1 and end_pos != -1:
                start_replace = start_pos + len('<!-- ARTICOL START -->')
                new_articles_content = '\n' + '\n'.join(new_articles) + '\n\t\t\t\t\t'
                final_content = (
                    content[:start_replace] +
                    new_articles_content +
                    content[end_pos:]
                )

                if final_content != original_content:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(final_content)
                    print(f"SALVAT: {file_path}")
                else:
                    print(f"NESCHIMBAT: conținutul este identic")

    except Exception as e:
        print(f"Eroare majoră: {str(e)}")

def main():
    files = [
        "index.html", "lideri-si-atitudine.html", "leadership-magic.html", "leadership-de-succes.html",
        "hr-resurse-umane.html", "legile-conducerii.html", "leadership-total.html",
        "leadership-de-durata.html", "principiile-conducerii.html", "leadership-plus.html",
        "calitatile-unui-lider.html", "leadership-de-varf.html", "leadership-impact.html",
        "dezvoltare-personala.html", "aptitudini-si-abilitati-de-leadership.html",
        "leadership-real.html", "leadership-de-baza.html", "leadership-360.html",
        "leadership-pro.html", "leadership-expert.html", "leadership-know-how.html",
        "jurnal-de-leadership.html", "alpha-leadership.html", "leadership-on-off.html",
        "leadership-deluxe.html", "leadership-xxl.html", "leadership-50-extra.html",
        "leadership-fusion.html", "leadership-v8.html", "leadership-x3-silver.html",
        "leadership-q2-sensitive.html", "leadership-t7-hybrid.html", "leadership-n6-celsius.html",
        "leadership-s4-quartz.html", "leadership-gt-accent.html", "leadership-fx-intensive.html",
        "leadership-iq-light.html", "leadership-7th-edition.html", "leadership-xs-analytics.html",
        "leadership-z3-extended.html", "leadership-ex-elite.html", "leadership-w3-integra.html",
        "leadership-sx-experience.html", "leadership-y5-superzoom.html", "performance-ex-flash.html",
        "leadership-mindware.html", "leadership-r2-premiere.html", "leadership-y4-titanium.html",
        "leadership-quantum-xx.html"
    ]

    # Căile pentru fișiere româneşti
    base_path = r"e:\Carte\BB\17 - Site Leadership\Principal 2022\ro"
    local_files_base_path = r"e:\Carte\BB\17 - Site Leadership\Principal 2022\ro"

    print(f"Începe procesarea versiunii române")
    print(f"Folder categorii: {base_path}")
    print(f"Folder fișiere locale: {local_files_base_path}")

    for file_name in files:
        file_path = os.path.join(base_path, file_name)
        if os.path.exists(file_path):
            process_html_file(file_path, local_files_base_path)
        else:
            print(f"Fișier lipsă: {file_path}")

    print(f"Procesare finalizată pentru versiunea română!")

if __name__ == "__main__":
    main()