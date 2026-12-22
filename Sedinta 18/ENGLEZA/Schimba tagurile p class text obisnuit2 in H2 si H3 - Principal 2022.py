import os
import re
import sys
import io

def log_message(message):
    with open('script_output.log', 'a', encoding='utf-8') as log_file:
        log_file.write(message + '\n')

def should_process_file(content):
    return "https://pastebin.com" not in content and "https://jsfiddle.net" not in content

def process_file(file_path):
    content = ""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
    except UnicodeDecodeError:
        log_message(f"Eroare la citirea fișierului {file_path}. Se încearcă cu encoding-ul 'latin-1'.")
        try:
            with open(file_path, 'r', encoding='latin-1') as file:
                content = file.read()
        except Exception as e:
            log_message(f"Eroare la citirea fișierului {file_path} cu encoding-ul 'latin-1': {str(e)}")
            return

    if not should_process_file(content):
        log_message(f"Fișierul {file_path} conține linkuri excluse și nu va fi procesat.")
        return

    # Salvează conținutul original pentru a verifica dacă s-a modificat ceva
    original_content = content

    # Corectare: dacă există mai multe <h2 class="text_obisnuit2"><em>...</em></h2>, păstrează doar primul, restul devin <h3>
    # Procesăm de la sfârșit spre început pentru a nu afecta pozițiile
    h2_pattern = r'<h2 class="text_obisnuit2"><em>(.*?)</em></h2>'
    h2_matches = list(re.finditer(h2_pattern, content, flags=re.DOTALL))
    if len(h2_matches) > 1:
        # Păstrează primul, convertește restul la <h3> (procesăm de la sfârșit)
        for match in reversed(h2_matches[1:]):  # Skip primul, procesăm de la sfârșit
            content_inside_em = match.group(1)
            old_tag = match.group(0)
            new_tag = f'<h3 class="text_obisnuit2">{content_inside_em}</h3>'
            # Înlocuim folosind pozițiile exacte
            content = content[:match.start()] + new_tag + content[match.end():]

    # Prima modificare: doar prima instanță de <p class="text_obisnuit2"><em>...</em></p> devine <h2>
    # Doar dacă nu există deja un <h2>
    if '<h2 class="text_obisnuit2">' not in content:
        content = re.sub(
            r'<p class="text_obisnuit2"><em>(.*?)</em></p>',
            r'<h2 class="text_obisnuit2"><em>\1</em></h2>',
            content,
            count=1,
            flags=re.DOTALL
        )

    # A doua modificare: toate instanțele rămase de <p class="text_obisnuit2"><em>...</em></p> devin <h3> (fără <em>)
    content = re.sub(
        r'<p class="text_obisnuit2"><em>(.*?)</em></p>',
        r'<h3 class="text_obisnuit2">\1</h3>',
        content,
        flags=re.DOTALL
    )

    # A treia modificare: <p class="text_obisnuit2"><span class="text_obisnuit2">...</span></p> devin <h3>
    content = re.sub(
        r'<p class="text_obisnuit2"><span class="text_obisnuit2">(.*?)</span></p>',
        r'<h3 class="text_obisnuit2">\1</h3>',
        content,
        flags=re.DOTALL
    )

    # A patra modificare: toate instanțele rămase de <p class="text_obisnuit2">...</p> devin <h3>
    content = re.sub(
        r'<p class="text_obisnuit2">(.*?)</p>',
        r'<h3 class="text_obisnuit2">\1</h3>',
        content,
        flags=re.DOTALL
    )

    # Verifică dacă s-a făcut vreo modificare
    if content != original_content:
        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(content)
            print(f"[OK] Fișier procesat: {file_path}")
            log_message(f"Fișierul {file_path} a fost procesat cu succes.")
        except Exception as e:
            print(f"[EROARE] Eroare la scrierea fișierului {file_path}: {str(e)}")
            log_message(f"Eroare la scrierea fișierului {file_path}: {str(e)}")
    else:
        print(f"[SKIP] Nu s-au făcut modificări în: {file_path}")

def process_directory(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.html'):
                file_path = os.path.join(root, file)
                try:
                    process_file(file_path)
                except Exception as e:
                    log_message(f"Eroare la procesarea fișierului {file_path}: {str(e)}")

# Specificați calea către directorul dorit
directory_path = r'e:\Carte\BB\17 - Site Leadership\Principal 2022\ro'
process_directory(directory_path)

