
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

import os
import re

folder_path = str(WORK_ROOT / 'fisiere_gata')

pattern = re.compile(
    r'(                <!-- FLAGS_1 -->\s*'
    r'<div class="wrapper country-wrapper">\s*'
    r'<dl id="country-select" class="dropdown country-select">\s*'
    r'<dt><a href="javascript:void\(0\);"><span><span style="background-position:0px -671px"></span><span>United States</span></span><i class="fa fa-chevron-down"></i></a></dt>\s*'
    r'<dd>\s*'
    r'<ul style="display: none;">\s*)'
    r'(<li><a cunt_code="\+40" href="https://neculaifantanaru\.com/[^"]*"><span style="background-position:0px -671px"></span><span>Romania</span></a></li>\s*)'
    r'<li><a cunt_code="\+594"[^<]*<span[^<]*</span><span>French</span></a></li>\s*'
    r'(<li><a cunt_code="\+1" href="https://neculaifantanaru\.com/en/[^"]*"><span style="background-position:0px -44px"></span><span>United States</span></a></li>\s*)'
    r'<li><a cunt_code="\+34"[^<]*<span[^<]*</span><span>Spain</span></a></li>\s*'
    r'<li><a cunt_code="\+351"[^<]*<span[^<]*</span><span>Portugal</span></a></li>\s*'
    r'<li><a cunt_code="\+966"[^<]*<span[^<]*</span><span>Saudi Arabia</span></a></li>\s*'
    r'<li><a cunt_code="\+86"[^<]*<span[^<]*</span><span>China</span></a></li>\s*'
    r'<li><a cunt_code="\+91"[^<]*<span[^<]*</span><span>India</span></a></li>\s*'
    r'<li><a cunt_code="\+49"[^<]*<span[^<]*</span><span>Germany</span></a></li>\s*'
    r'<li><a cunt_code="\+7"[^<]*<span[^<]*</span><span>Russia</span></a></li>\s*'
    r'(</ul>\s*'
    r'</dd>\s*'
    r'</dl>\s*'
    r'</div>\s*'
    r'<!-- FLAGS -->)',
    re.DOTALL
)

def replace_flags(match):
    header = match.group(1)
    romania_li = match.group(2).strip()
    us_li = match.group(3).strip()
    footer = match.group(4)

    return (header +
            romania_li + '\n                                ' +
            us_li + '\n                            ' +
            footer)

def read_file(filepath):
    encodings = ['utf-8', 'latin-1', 'cp1252']
    for enc in encodings:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    return None, None

count = 0
for filename in os.listdir(folder_path):
    if filename.endswith(".html"):
        filepath = os.path.join(folder_path, filename)
        content, encoding = read_file(filepath)
        if content is None:
            print(f"Eroare la citire: {filename}")
            continue
        new_content = pattern.sub(replace_flags, content)
        if new_content != content:
            with open(filepath, "w", encoding=encoding) as f:
                f.write(new_content)
            count += 1
            print(f"Modificat: {filename}")

print(f"\nTotal fișiere modificate: {count}")