# Leadership Design Converter

Convertește articolele, categoriile și webinariile RO/EN de pe site-ul Leadership la designul 2026. Ambele lansatoare păstrează ordinea celor 13 etape.

## Rulare pe Windows

1. Instalează Python 3.12 și adaugă-l în PATH.
2. Din dosarul repository-ului, rulează `python -m pip install -r requirements.txt`.
3. Pune fișierele HTML într-un lot pentru o singură limbă, în `C:\Folder1\fisiere_html`. Păstrează același nume de fișier la reconversie.
4. Pornește `Sedinta 18\ENGLEZA\bebe-metoda-1-ro-NOU.bat` pentru RO sau `Sedinta 18\ENGLEZA\bebe-metoda-1-en-NOU.bat` pentru EN. Rezultatele și jurnalul se scriu în `C:\Folder1\fisiere_gata`.

Lansatoarele creează folderele de lucru dacă lipsesc. Poți seta `WEBSITE_WORK_ROOT` pentru alt dosar de lucru și `WEBSITE_CONVERTER_PYTHON` pentru alt executabil Python. Folosește foldere de lucru separate pentru rulări simultane.

## Fișiere incluse

- `Sedinta 18` conține pașii RO, pașii comuni, șabloanele de articol și categorie și fragmentele de șablon.
- `Sedinta 18\ENGLEZA` conține pașii și șabloanele EN, împreună cu cele două BAT-uri.
- `Sedinta 18\design-2026-assets` conține resursele de design pe care pasul final le instalează în folderul de ieșire.

Paginile sursă, arhivele site-ului și rezultatele conversiei se țin local. Pentru verificarea perechilor RO–EN și pentru preluarea imaginilor specifice articolelor, setează `WEBSITE_SITE_ROOT` la dosarul părinte care conține `Principal\ro`, `Principal\en`, `Principal 2022\ro` și `Principal 2022\en`. Valoarea implicită este dosarul local `site` din repository. Pentru imagini proprii unei pagini, păstrează resursele site-ului la căile relative originale.
