
from pathlib import Path as _PipelinePath
from os import environ as _pipeline_env
SCRIPT_DIR = _PipelinePath(__file__).resolve().parent
WORK_ROOT = _PipelinePath(_pipeline_env.get("WEBSITE_WORK_ROOT", r"C:\Folder1"))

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

    # Adăugarea Find and Replace pentru link-ul <a> în întregul conținut al fișierului
    content = content.replace(
        '<a href="https://neculaifantanaru.com/" title="Lideri &#351;i Atitudine">',
        '<a href="https://neculaifantanaru.com/lideri-si-atitudine.html" title="Lideri &#351;i Atitudine">'
    )

    content = content.replace(
        '<a href="https://neculaifantanaru.com/" title="Leadership and Attitude">',
        '<a href="https://neculaifantanaru.com/en/leadership-and-attitude.html" title="Leadership and Attitude">'
    )

    start_tag = '<!-- ARTICOL START -->'
    end_tag = '<!-- ARTICOL FINAL -->'
    pattern = re.compile(f'{re.escape(start_tag)}(.*?){re.escape(end_tag)}', re.DOTALL)
    match = pattern.search(content)

    if match:
        article_content = match.group(1)

        # #region agent log
        # Hypothesis A: Count instances before first regex
        p_em_before = len(re.findall(r'<p class="text_obisnuit2"><em>(.*?)</em></p>', article_content, flags=re.DOTALL))
        p_all_before = len(re.findall(r'<p class="text_obisnuit2">(.*?)</p>', article_content, flags=re.DOTALL))
        debug_log(f"{file_path}:48", "Before first regex", {"p_em_count": p_em_before, "p_all_count": p_all_before}, "A")
        # #endregion agent log

        # Prima modificare: doar prima instanță de <p class="text_obisnuit2"><em>...</em></p> devine <h2>
        # #region agent log
        article_content_before_first = article_content
        p_em_before = len(re.findall(r'<p class="text_obisnuit2"><em>(.*?)</em></p>', article_content, flags=re.DOTALL))
        # #endregion agent log
        article_content = re.sub(
            r'<p class="text_obisnuit2"><em>(.*?)</em></p>',
            r'<h2 class="text_obisnuit2"><em>\1</em></h2>',
            article_content,
            count=1,
            flags=re.DOTALL
        )
        # #region agent log
        p_em_after_first = len(re.findall(r'<p class="text_obisnuit2"><em>(.*?)</em></p>', article_content, flags=re.DOTALL))
        h2_count_after_first = len(re.findall(r'<h2 class="text_obisnuit2">', article_content))
        debug_log(f"{file_path}:82", "After first regex (h2)", {"p_em_before": p_em_before, "p_em_remaining": p_em_after_first, "h2_count": h2_count_after_first}, "A")
        # #endregion agent log

        # A doua modificare: toate instanțele rămase de <p class="text_obisnuit2"><em>...</em></p> devin <h3>
        # #region agent log
        article_content_before_second_em = article_content
        # #endregion agent log
        article_content = re.sub(
            r'<p class="text_obisnuit2"><em>(.*?)</em></p>',
            r'<h3 class="text_obisnuit2"><em>\1</em></h3>',
            article_content,
            flags=re.DOTALL
        )
        # #region agent log
        p_em_after_second = len(re.findall(r'<p class="text_obisnuit2"><em>(.*?)</em></p>', article_content, flags=re.DOTALL))
        h3_count_after_second_em = len(re.findall(r'<h3 class="text_obisnuit2">', article_content))
        debug_log(f"{file_path}:95", "After second regex (remaining em to h3)", {"p_em_remaining": p_em_after_second, "h3_count": h3_count_after_second_em}, "B")
        # #endregion agent log

        # A treia modificare: <p class="text_obisnuit2"><span class="text_obisnuit2">...</span></p> devin <h3>
        # #region agent log
        article_content_before_third = article_content
        # #endregion agent log
        article_content = re.sub(
            r'<p class="text_obisnuit2"><span class="text_obisnuit2">(.*?)</span></p>',
            r'<h3 class="text_obisnuit2">\1</h3>',
            article_content,
            flags=re.DOTALL
        )
        # #region agent log
        p_span_after_third = len(re.findall(r'<p class="text_obisnuit2"><span class="text_obisnuit2">(.*?)</span></p>', article_content, flags=re.DOTALL))
        h3_count_after_third = len(re.findall(r'<h3 class="text_obisnuit2">', article_content))
        debug_log(f"{file_path}:105", "After third regex (span to h3)", {"p_span_remaining": p_span_after_third, "h3_count": h3_count_after_third}, "C")
        # #endregion agent log

        # A patra modificare: toate instanțele rămase de <p class="text_obisnuit2">...</p> devin <h3>
        # #region agent log
        p_all_before_fourth = len(re.findall(r'<p class="text_obisnuit2">(.*?)</p>', article_content, flags=re.DOTALL))
        article_content_before_fourth = article_content
        # #endregion agent log
        article_content = re.sub(
            r'<p class="text_obisnuit2">(.*?)</p>',
            r'<h3 class="text_obisnuit2">\1</h3>',
            article_content,
            flags=re.DOTALL
        )
        # #region agent log
        p_all_after_fourth = len(re.findall(r'<p class="text_obisnuit2">(.*?)</p>', article_content, flags=re.DOTALL))
        h3_count_final = len(re.findall(r'<h3 class="text_obisnuit2">', article_content))
        h2_count_final = len(re.findall(r'<h2 class="text_obisnuit2">', article_content))
        debug_log(f"{file_path}:119", "After fourth regex (final state)", {"p_remaining": p_all_after_fourth, "h2_final": h2_count_final, "h3_final": h3_count_final, "p_before_fourth": p_all_before_fourth}, "D")
        # #endregion agent log

        modified_content = pattern.sub(f'{start_tag}{article_content}{end_tag}', content)

        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(modified_content)
            log_message(f"Fișierul {file_path} a fost procesat cu succes.")
        except Exception as e:
            log_message(f"Eroare la scrierea fișierului {file_path}: {str(e)}")
    else:
        log_message(f"Nu s-au găsit marcajele în fișierul {file_path}.")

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
directory_path = str(WORK_ROOT / 'fisiere_gata')
process_directory(directory_path)
