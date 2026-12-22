import re
from pathlib import Path

# Fișierul MODEL (sursa numerelor)
model_file = r"e:\Carte\BB\17 - Site Leadership\alte\Ionel Balauta\Aryeht\Task 1 - Traduce tot site-ul\Doar Google Web\Andreea\Meditatii\Sedinta 18\MODEL-PRINCIPAL-2022.html"

# Fișierele țintă
target_files = [
    r"e:\Carte\BB\17 - Site Leadership\alte\Ionel Balauta\Aryeht\Task 1 - Traduce tot site-ul\Doar Google Web\Andreea\Meditatii\Sedinta 18\index.html",
    r"e:\Carte\BB\17 - Site Leadership\alte\Ionel Balauta\Aryeht\Task 1 - Traduce tot site-ul\Doar Google Web\Andreea\Meditatii\Sedinta 18\index2.html"
]

def extract_url_path(href):
    """Extrage calea din URL (ex: 'hr-resurse-umane.html' din 'https://neculaifantanaru.com/hr-resurse-umane.html')"""
    match = re.search(r'/([^/]+\.html)', href)
    if match:
        return match.group(1)
    return None

def extract_categories_from_model(content):
    """Extrage perechile URL-path -> număr din MODEL"""
    start = content.find('<!-- Categories -->')
    end = content.find('<!-- BOOKS START -->')
    if start == -1 or end == -1:
        print("Nu am găsit markerii în MODEL!")
        return {}

    section = content[start:end]

    # Pattern: găsește <a href="..."> urmat de <span>număr</span>
    pattern = r'<a\s+href="([^"]+)"[^>]*>.*?<span>(\d+)</span>'
    matches = re.findall(pattern, section, re.DOTALL)

    categories = {}
    for href, number in matches:
        url_path = extract_url_path(href)
        if url_path:
            categories[url_path] = number
            print(f"  MODEL: '{url_path}' -> {number}")

    return categories

def replace_in_target(content, categories):
    """Înlocuiește numerele în fișierul țintă bazat pe URL-path"""
    start = content.find('<!-- Categories -->')
    end = content.find('<!-- BOOKS START -->')

    if start == -1 or end == -1:
        print("  Nu am găsit markerii în fișierul țintă!")
        return content, 0

    before = content[:start]
    section = content[start:end]
    after = content[end:]

    count = 0
    new_section = section

    # Pattern: găsește blocul complet cu href și span
    pattern = r'(<a\s+href="([^"]+)"[^>]*>.*?<span>)(\d+)(</span>)'

    def replacer(match):
        nonlocal count
        full_prefix = match.group(1)
        href = match.group(2)
        old_number = match.group(3)
        suffix = match.group(4)

        url_path = extract_url_path(href)
        if url_path and url_path in categories:
            new_number = categories[url_path]
            if old_number != new_number:
                count += 1
                print(f"  Înlocuiesc '{url_path}': {old_number} -> {new_number}")
                return full_prefix + new_number + suffix
        return match.group(0)

    new_section = re.sub(pattern, replacer, new_section, flags=re.DOTALL)

    return before + new_section + after, count

def main():
    print("=== Citesc MODEL ===")
    with open(model_file, 'r', encoding='utf-8') as f:
        model_content = f.read()

    categories = extract_categories_from_model(model_content)
    print(f"\nTotal categorii găsite: {len(categories)}\n")

    for target_file in target_files:
        print(f"=== Procesez: {Path(target_file).name} ===")

        try:
            with open(target_file, 'r', encoding='utf-8') as f:
                content = f.read()

            new_content, count = replace_in_target(content, categories)

            if count > 0:
                with open(target_file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"  ✓ {count} înlocuiri efectuate\n")
            else:
                print(f"  - Nicio înlocuire necesară\n")

        except FileNotFoundError:
            print(f"  ✗ Fișierul nu a fost găsit!\n")
        except Exception as e:
            print(f"  ✗ Eroare: {e}\n")

if __name__ == "__main__":
    main()