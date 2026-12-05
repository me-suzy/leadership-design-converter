import sys
from pathlib import Path

# Use the same image-selection module as the Romanian pipeline.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from imagini_articole_pasul_07 import OUTPUT, update_html_files


SKIP_FILES = [
    'index.html', 'leadership-and-attitude.html', 'leadership-magic.html',
    'successful-leadership.html', 'hr-human-resources.html', 'leadership-laws.html',
    'total-leadership.html', 'leadership-that-lasts.html', 'leadership-principles.html',
    'leadership-plus.html', 'qualities-of-a-leader.html', 'top-leadership.html',
    'leadership-impact.html', 'personal-development.html', 'leadership-skills-and-abilities.html',
    'real-leadership.html', 'basic-leadership.html', 'leadership-360.html',
    'leadership-pro.html', 'leadership-expert.html', 'leadership-know-how.html',
    'leadership-journal.html', 'alpha-leadership.html', 'leadership-on-off.html',
    'leadership-deluxe.html', 'leadership-xxl.html', 'leadership-50-extra.html',
    'leadership-fusion.html', 'leadership-v8.html', 'leadership-x3-silver.html',
    'leadership-q2-sensitive.html', 'leadership-t7-hybrid.html', 'leadership-n6-celsius.html',
    'leadership-s4-quartz.html', 'leadership-gt-accent.html', 'leadership-fx-intensive.html',
    'leadership-iq-light.html', 'leadership-7th-edition.html', 'leadership-xs-analytics.html',
    'leadership-z3-extended.html', 'leadership-ex-elite.html', 'leadership-w3-integra.html',
    'leadership-sx-experience.html', 'leadership-y5-superzoom.html', 'performance-ex-flash.html',
    'leadership-mindware.html', 'leadership-r2-premiere.html', 'leadership-y4-titanium.html',
    'leadership-quantum-xx.html', 'python-scripts-examples.html', 'lideri-si-atitudine.html',
    'leadership-de-succes.html', 'hr-resurse-umane.html', 'legile-conducerii.html',
    'leadership-total.html', 'leadership-de-durata.html', 'principiile-conducerii.html',
    'calitatile-unui-lider.html', 'leadership-de-varf.html', 'dezvoltare-personala.html',
    'aptitudini-si-abilitati-de-leadership.html', 'leadership-real.html',
    'leadership-de-baza.html', 'jurnal-de-leadership.html'
]


if __name__ == "__main__":
    # Webinar covers are already rendered inside the article.
    webinars = [
        page.name for page in OUTPUT.glob("webinar*.html")
        if '<section class="webinar-content">' in page.read_text(encoding="utf-8", errors="replace")
    ]
    update_html_files(OUTPUT, SKIP_FILES + webinars, "en")
