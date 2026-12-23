Rulează python verifica_liste_ro.py pentru lotul RO cu index.html și leadership-pro.html. Opțiunea --corecteaza elimină doar H1.category-title dinaintea listei în cele două rezultate și în index2.html.
Dublu clic pe Verifica.bat pentru testul complet. Fereastra rămâne deschisă.
În PowerShell, din acest folder, rulează python check_template49.py --rapid pentru cele două șabloane.
Fără --rapid se testează și patru conversii în directorul temporar al sistemului, plus citirea datelor. Nu se rulează întregul flux BAT de publicare. Codul de ieșire 0 înseamnă succes, 1 indică erori.
Reperul este lista sidebarNavigation din sa-daruim-cateva-clipe-studiului-perspectivei.html. Numărul de categorii se citește din reper. Pentru altă locație folosește --ro "calea către folderul ro".
Necesită Python 3.12, beautifulsoup4 și html5lib. Conversia folosește scripturile din Sedinta 18 și C:\Folder1\template_categorie.txt.
Pentru reproducerea reparațiilor inițiale rulează python recreeaza_corectiile_49.py. Folosește exclusiv backup-sabloane-49 din Sedinta 18 și creează câte un folder Reconstituire cu data și ora. Nu aplică modificări proiectului actual. Este specific versiunii din backup.

EN: dublu clic pe Verifica_EN.bat sau python check_template49_en.py --rapid pentru șabloane. Testul complet verifică sintaxa celor 13 scripturi, rulează primul pas pe 3 pagini temporare și testează funcția comună de la SCRIPTS[5] pe liste în ambele limbi. Nu rulează integral BAT-ul.
Pentru datele din toate paginile HTML/HTM din Principal\en rulează python verifica_date_en.py. Raport_date_EN.txt se actualizează la fiecare rulare.
