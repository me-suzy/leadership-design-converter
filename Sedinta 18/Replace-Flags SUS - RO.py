
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import os
import re

folder_path = str(WORK_ROOT / 'fisiere_gata')

# Inlocuieste continutul <ul> din combo-ul de limi (intre FLAGS_1 si FLAGS).
# Nu presupune textul din <dt> (RO vs EN) si nici ordinea/existenta tuturor tarilor.
FLAGS_UL = re.compile(
    r"(<!-- FLAGS_1 -->[\s\S]*?<ul style=\"display: none;\">\s*)"
    r"([\s\S]*?)"
    r"(\s*</ul>[\s\S]*?<!-- FLAGS -->)",
    re.DOTALL,
)

# Ordinea atributelor pe <a> poate varia (href inainte de cunt_code etc.)
LI_RO = re.compile(
    r"<li>\s*<a\b(?=[^>]*cunt_code=\"\+40\")[^>]*>[\s\S]*?</a>\s*</li>",
    re.IGNORECASE,
)
# EN: href poate fi .../en sau .../en/... (index foloseste uneori doar .../en" fara slash suplimentar)
LI_EN = re.compile(
    r"<li>\s*<a\b(?=[^>]*cunt_code=\"\+1\")(?=[^>]*href=\"https://neculaifantanaru\.com/en(?:/[^\"]*)?\")[^>]*>[\s\S]*?</a>\s*</li>",
    re.IGNORECASE,
)


def trim_country_list(content):
    m = FLAGS_UL.search(content)
    if not m:
        return content, False

    prefix, inner, suffix = m.group(1), m.group(2), m.group(3)

    # Deja cel mult 2 optiuni in lista
    if len(re.findall(r"<li\b", inner, re.IGNORECASE)) <= 2:
        return content, False

    ro_m = LI_RO.search(inner)
    en_m = LI_EN.search(inner)
    if not ro_m or not en_m:
        return content, False

    ro_li = ro_m.group(0).strip()
    en_li = en_m.group(0).strip()
    new_block = (
        prefix
        + ro_li
        + "\n                                "
        + en_li
        + "\n                            "
        + suffix
    )
    return content[: m.start()] + new_block + content[m.end() :], True


def read_file(filepath):
    encodings = ["utf-8", "latin-1", "cp1252"]
    for enc in encodings:
        try:
            with open(filepath, "r", encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    return None, None


count = 0
skipped_no_match = []

for filename in os.listdir(folder_path):
    if not filename.endswith(".html"):
        continue
    filepath = os.path.join(folder_path, filename)
    content, encoding = read_file(filepath)
    if content is None:
        print(f"Eroare la citire: {filename}")
        continue

    new_content, changed = trim_country_list(content)
    if changed:
        with open(filepath, "w", encoding=encoding) as f:
            f.write(new_content)
        count += 1
        print(f"Modificat: {filename}")
    else:
        mflags = FLAGS_UL.search(content)
        if mflags:
            inner = mflags.group(2)
            n_li = len(re.findall(r"<li\b", inner, re.IGNORECASE))
            # Doar daca lista are inca >2 limbi dar nu s-a putut tăia (nu: deja ok cu 2 <li>)
            if n_li > 2:
                skipped_no_match.append(filename)

print(f"\nTotal fisiere modificate: {count}")
if skipped_no_match:
    print(
        f"Atentie: {len(skipped_no_match)} fisiere au FLAGS dar nu s-au modificat "
        f"(verifica cunt_code sau href /en/). Exemplu: {skipped_no_match[:5]}"
    )
