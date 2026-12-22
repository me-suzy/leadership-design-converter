import os
import re
from bs4 import BeautifulSoup, Comment
import time

def normalize_leads_in_articles(articles_folder):
    """Pasul 1: Normalizează toate lead-urile la formatul H2 cu <em>"""

    print("\n" + "="*60)
    print("PASUL 1: NORMALIZARE LEAD-URI ÎN ARTICOLE")
    print("="*60)

    fixed_count = 0

    for filename in os.listdir(articles_folder):
        if not filename.endswith('.html'):
            continue

        file_path = os.path.join(articles_folder, filename)

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            original_content = content
            modified = False

            # Pattern 1: <h3 class="text_obisnuit2"> → <h2 class="text_obisnuit2"><em>
            # Doar prima apariție după articleBody
            if '<h3 class="text_obisnuit2">' in content:
                # Dacă H3 deja are <em>, doar schimbă h3 în h2
                if '<h3 class="text_obisnuit2"><em>' in content:
                    content = content.replace('<h3 class="text_obisnuit2"><em>', '<h2 class="text_obisnuit2"><em>', 1)
                    content = content.replace('</em></h3>', '</em></h2>', 1)
                else:
                    # Dacă H3 nu are <em>, adaugă-l
                    # Găsește primul h3 class="text_obisnuit2" după articleBody
                    pattern = r'(<div itemprop="articleBody">[\s\S]*?)<h3 class="text_obisnuit2">(.*?)</h3>'
                    match = re.search(pattern, content)
                    if match:
                        before = match.group(1)
                        lead_text = match.group(2)
                        # Verifică dacă textul deja are <em>
                        if not lead_text.strip().startswith('<em>'):
                            replacement = f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
                        else:
                            replacement = f'{before}<h2 class="text_obisnuit2">{lead_text}</h2>'
                        content = re.sub(pattern, replacement, content, count=1)
                modified = True

            # Pattern 2: <p class="text_obisnuit"><em><span class="text_obisnuit2">
            # Transformă în <h2 class="text_obisnuit2"><em>
            pattern_p = r'(<div itemprop="articleBody">[\s\S]*?)<p class="text_obisnuit"><em><span class="text_obisnuit2">(.*?)</span></em></p>'
            match_p = re.search(pattern_p, content)
            if match_p:
                before = match_p.group(1)
                lead_text = match_p.group(2)
                replacement = f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
                content = re.sub(pattern_p, replacement, content, count=1)
                modified = True

            # Pattern 3: <h2 class="text_obisnuit2"> fără <em> → adaugă <em>
            pattern_h2_no_em = r'(<div itemprop="articleBody">[\s\S]*?)<h2 class="text_obisnuit2">(?!<em>)(.*?)</h2>'
            match_h2 = re.search(pattern_h2_no_em, content)
            if match_h2:
                before = match_h2.group(1)
                lead_text = match_h2.group(2)
                # Verifică dacă textul nu are deja <em> la început
                if not lead_text.strip().startswith('<em>'):
                    replacement = f'{before}<h2 class="text_obisnuit2"><em>{lead_text}</em></h2>'
                    content = re.sub(pattern_h2_no_em, replacement, content, count=1)
                    modified = True

            # Salvează doar dacă s-a modificat
            if modified and content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                fixed_count += 1
                if fixed_count <= 10:
                    print(f"  ✓ Normalizat: {filename}")

        except Exception as e:
            continue

    print(f"\n  Total normalizat: {fixed_count} fișiere")
    return fixed_count

def get_image_from_local_file(file_path):
    """Extrage imaginea din fișierul HTML local"""
    try:
        if not os.path.exists(file_path):
            return None, None

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        feature_img = soup.find('div', class_='feature-img-wrap')
        if feature_img:
            img = feature_img.find('img')
            if img and img.get('src'):
                return img.get('src'), img.get('alt', '')

            iframe = feature_img.find('iframe')
            if iframe and 'youtube.com/embed/' in str(iframe.get('src', '')):
                iframe_src = iframe.get('src')
                video_id = iframe_src.split('/embed/')[-1].split('?')[0]
                thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
                title = iframe.get('title', 'Video YouTube')
                return thumbnail_url, title

            embed_div = feature_img.find('div', class_='embed-responsive')
            if embed_div:
                iframe = embed_div.find('iframe')
                if iframe and 'youtube.com/embed/' in str(iframe.get('src', '')):
                    iframe_src = iframe.get('src')
                    video_id = iframe_src.split('/embed/')[-1].split('?')[0]
                    thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
                    title = iframe.get('title', 'Video YouTube')
                    return thumbnail_url, title

        for img in soup.find_all('img'):
            src = img.get('src', '')
            if 'images/' in src and not src.endswith('.gif'):
                return src, img.get('alt', '')

        return None, None

    except Exception as e:
        return None, None

def get_lead_from_local_file(file_path):
    """Extrage DOAR primul <h2 class='text_obisnuit2'> după <div itemprop='articleBody'>"""
    try:
        if not os.path.exists(file_path):
            return ""

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        article_body = soup.find('div', itemprop='articleBody')
        if not article_body:
            return ""

        lead_h2 = article_body.find('h2', class_='text_obisnuit2')
        if lead_h2:
            lead_text = lead_h2.get_text(strip=True)
            if lead_text and len(lead_text) > 20:
                return lead_text

        first_p = article_body.find('p', class_='text_obisnuit')
        if first_p:
            text = first_p.get_text(strip=True)
            if text and 30 < len(text) < 300:
                return text

        return ""

    except Exception as e:
        return ""

def check_if_has_thumbnails(file_path):
    """Verifică dacă fișierul categorii are deja imagini miniatură în articole"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        start_comment = None
        end_comment = None

        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            if 'ARTICOL START' in str(comment):
                start_comment = comment
            elif 'ARTICOL FINAL' in str(comment):
                end_comment = comment
                break

        if not start_comment or not end_comment:
            return False

        current = start_comment.next_sibling
        articles = []

        while current and current != end_comment:
            if hasattr(current, 'name') and current.name == 'article':
                if current.get('class') and 'blog-box' in current.get('class'):
                    articles.append(current)
            current = current.next_sibling

        if not articles:
            return False

        first_article = articles[0]

        has_desktop_img = first_article.find('div', class_='article-image-container') is not None
        has_mobile_img = first_article.find('div', class_='mobile-image-container') is not None
        has_new_format = first_article.find('div', class_='article-card-new') is not None

        return has_desktop_img or has_mobile_img or has_new_format

    except Exception as e:
        return False

def get_image_and_lead_from_article(url, articles_folder):
    """Extrage imaginea și lead-ul din fișierul articol individual"""
    try:
        if url.startswith('https://neculaifantanaru.com/'):
            file_name = url.replace('https://neculaifantanaru.com/', '')
        else:
            return None, None, ""

        if not file_name.endswith('.html'):
            file_name += '.html'

        article_path = os.path.join(articles_folder, file_name)

        if not os.path.exists(article_path):
            return None, None, ""

        img_src, img_alt = get_image_from_local_file(article_path)
        lead = get_lead_from_local_file(article_path)

        return img_src, img_alt, lead

    except Exception as e:
        return None, None, ""

def process_category_file(file_path, articles_folder, base_url="https://neculaifantanaru.com", force=False):
    """Procesează un fișier categorii și adaugă imagini miniatură"""

    print(f"\n{'='*60}")
    print(f"Procesez: {os.path.basename(file_path)}")
    print(f"{'='*60}")

    if not force and check_if_has_thumbnails(file_path):
        print(f"  ⚠ SKIP - Fișierul are deja imagini miniatură!")
        return

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        original_content = content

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

        soup = BeautifulSoup(content, 'html.parser')

        start_comment = None
        end_comment = None

        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            if 'ARTICOL START' in str(comment):
                start_comment = comment
            elif 'ARTICOL FINAL' in str(comment):
                end_comment = comment
                break

        if not start_comment or not end_comment:
            print(f"  ✗ Nu găsesc comentariile ARTICOL START/FINAL")
            return

        current = start_comment.next_sibling
        articles = []

        while current and current != end_comment:
            if hasattr(current, 'name') and current.name == 'article':
                if current.get('class') and 'blog-box' in current.get('class'):
                    articles.append(current)
            current = current.next_sibling

        print(f"  Găsite {len(articles)} articole")

        if not articles:
            print(f"  ✗ Nu am găsit articole")
            return

        new_articles = []

        for i, article in enumerate(articles, 1):
            print(f"\n  Articolul {i}/{len(articles)}")
            print(f"  {'-'*40}")

            try:
                title_h2 = article.find('h2', class_='custom-h1')
                if not title_h2:
                    continue

                link_tag = title_h2.find('a')
                if not link_tag:
                    continue

                title = link_tag.get_text(strip=True)
                url = link_tag.get('href')
                print(f"  Titlu: {title}")

                time_elem = article.find('time')
                date_text = time_elem.get_text(strip=True) if time_elem else ""
                date_text = date_text.replace('On ', '').replace('Pe ', '')

                category_link = article.find('a', class_='color-green')
                category = category_link.get_text(strip=True) if category_link else ""
                category_url = category_link.get('href') if category_link else ""

                author_elem = article.find('span', id='hidden2')
                author = author_elem.get_text(strip=True).replace('by ', '').replace('de ', '') if author_elem else "Neculai Fantanaru"

                desc_p = article.find('p', class_='mb-35px')
                current_desc = desc_p.get_text(strip=True) if desc_p else ""

                if url.startswith('/'):
                    full_url = base_url + url
                elif not url.startswith('http'):
                    full_url = base_url + '/' + url
                else:
                    full_url = url

                img_src, img_alt, lead = get_image_and_lead_from_article(full_url, articles_folder)

                description = lead if lead else current_desc

                print(f"    Lead: {description[:80]}..." if len(description) > 80 else f"    Lead: {description}")

                if not img_src:
                    print(f"    ⚠ Nu am găsit imagine")
                    img_src = "https://neculaifantanaru.com/images/default-article.jpg"
                    img_alt = title

                if img_src and not img_src.startswith('http'):
                    if img_src.startswith('/'):
                        img_src = base_url + img_src
                    else:
                        img_src = base_url + '/' + img_src

                print(f"    ✓ Imagine: {img_src[:60]}...")

                new_article_html = f'''                    <article class="blog-box heading-space-half">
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
                            <time datetime="{date_text.split()[-1] if date_text else ''}" class="color-black">{date_text}, in</time>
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
                    <time datetime="{date_text.split()[-1] if date_text else ''}" class="color-black">{date_text}, in</time>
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
                time.sleep(0.05)

            except Exception as e:
                print(f"    ✗ Eroare: {e}")
                continue

        if new_articles:
            start_pos = content.find('<!-- ARTICOL START -->')
            end_pos = content.find('<!-- ARTICOL FINAL -->')

            if start_pos != -1 and end_pos != -1:
                start_replace = start_pos + len('<!-- ARTICOL START -->')
                new_content = '\n' + '\n'.join(new_articles) + '\n\t\t\t\t\t'
                final_content = (
                    content[:start_replace] +
                    new_content +
                    content[end_pos:]
                )

                if final_content != original_content:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(final_content)
                    print(f"\n  ✓✓✓ SALVAT cu succes!")
                else:
                    print(f"\n  - Nicio modificare")
            else:
                print(f"\n  ✗ Nu găsesc pozițiile comentariilor")

    except Exception as e:
        print(f"  ✗ EROARE: {e}")

def main():
    """Funcția principală"""

    categories_folder = r"e:\Carte\BB\17 - Site Leadership\Principal 2022\ro"
    articles_folder = r"e:\Carte\BB\17 - Site Leadership\Principal 2022\ro"

    # PASUL 1: Normalizează toate lead-urile în articole
    fixed = normalize_leads_in_articles(articles_folder)

    # PASUL 2: Procesează fișierele categorii
    category_files = [
        "lideri-si-atitudine.html", "leadership-magic.html", "leadership-de-succes.html",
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
        "leadership-quantum-xx.html", "python-scripts-examples.html"
    ]

    print("\n" + "="*60)
    print("PASUL 2: PROCESARE FIȘIERE CATEGORII")
    print("="*60)

    files_to_reprocess = ["leadership-xxl.html", "leadership-50-extra.html"]

    processed = 0
    skipped = 0
    reprocessed = 0

    for file_name in category_files:
        file_path = os.path.join(categories_folder, file_name)
        if os.path.exists(file_path):
            if file_name in files_to_reprocess:
                print(f"\n🔄 REPROCESARE FORȚATĂ: {file_name}")
                process_category_file(file_path, articles_folder, force=True)
                reprocessed += 1
            elif check_if_has_thumbnails(file_path):
                print(f"\n⊘ SKIP: {file_name} (are deja imagini)")
                skipped += 1
            else:
                process_category_file(file_path, articles_folder)
                processed += 1
        else:
            print(f"\n✗ Nu există: {file_name}")

    print("\n" + "="*60)
    print(f"FINALIZAT!")
    print(f"  Articole normalizate: {fixed}")
    print(f"  Categorii procesate nou: {processed}")
    print(f"  Categorii reprocesate: {reprocessed}")
    print(f"  Categorii sărite: {skipped}")
    print("="*60)

if __name__ == "__main__":
    main()