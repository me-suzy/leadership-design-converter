@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
echo Pornirea scripturilor Python...
if not defined WEBSITE_CONVERTER_PYTHON set "WEBSITE_CONVERTER_PYTHON=python"
if not defined WEBSITE_WORK_ROOT set "WEBSITE_WORK_ROOT=C:\Folder1"
if not defined WEBSITE_SITE_ROOT set "WEBSITE_SITE_ROOT=%~dp0..\..\site"
set "PYTHON_PATH=%WEBSITE_CONVERTER_PYTHON%"
if not exist "%WEBSITE_WORK_ROOT%\fisiere_html" mkdir "%WEBSITE_WORK_ROOT%\fisiere_html"
if not exist "%WEBSITE_WORK_ROOT%\fisiere_gata" mkdir "%WEBSITE_WORK_ROOT%\fisiere_gata"
:: Diacriticele din output-ul scripturilor nu mai dau eroare cand output-ul merge in fisier
set PYTHONIOENCODING=utf-8
set LOG_FILE=%WEBSITE_WORK_ROOT%\fisiere_gata\errors.log
:: Data/ora independenta de setarile regionale Windows (ex. 20261026_181218)
for /f %%a in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set TIMESTAMP=%%a
set NEW_LOG_FILE=%WEBSITE_WORK_ROOT%\fisiere_gata\errors_%TIMESTAMP%.log
set OUT_TMP=%TEMP%\bebe_output_%TIMESTAMP%.txt
echo Logfile: %NEW_LOG_FILE% > "%NEW_LOG_FILE%"
echo Pornit: %DATE% %TIME% >> "%NEW_LOG_FILE%"
set "SCRIPTS[0]=%~dp0..\Parsing WEBSITE - FINAL.py"
set "SCRIPTS[1]=%~dp0..\replace_nbsp_cu_un_singur_spatiu_in_tagurile.py"
set "SCRIPTS[2]=%~dp0..\Sterge spatiile goale duble din tagurile (varianta FINALA).py"
set "SCRIPTS[3]=%~dp0..\BEBE-PARSING-Python (FARA SUBFOLDER).py"
set "SCRIPTS[4]=%~dp0..\Schimba tagurile p class text obisnuit2 in H2 si H3.py"
set "SCRIPTS[5]=%~dp0..\inlocuieste-fisiere-gata-design-categorii.py"
set "SCRIPTS[6]=%~dp0..\Inlocuieste fiecare icon-facebook jpg cu imaginea nou creata.py"
set "SCRIPTS[7]=%~dp0..\Ultimul_find_and_replace_1.py"
set "SCRIPTS[8]=%~dp0..\Adauga imagine minimalizata in categorii (ro) Fisiere Gata.py"
set "SCRIPTS[9]=%~dp0..\Replace-Flags SUS - RO.py"
set "SCRIPTS[10]=%~dp0..\sync_article_dates_fisier_curent.py"
set "SCRIPTS[11]=%~dp0..\fix_schema_org_fisier_curent.py"
set "DESIGN_2026_LANG=ro"
set "SCRIPTS[12]=%~dp0..\CHATGPT-trecerea-la-design-2026.py"
set /a count=0
set /a total=13
set /a errors=0
for /L %%i in (0,1,12) do (
    set /a nr=%%i+1
    echo.
    echo ============================================================
    echo Rulare script !nr! din %total%: !SCRIPTS[%%i]!
    echo ============================================================

    >> "%NEW_LOG_FILE%" echo.
    >> "%NEW_LOG_FILE%" echo ============================================================
    >> "%NEW_LOG_FILE%" echo SCRIPT !nr! din %total%: !SCRIPTS[%%i]!
    >> "%NEW_LOG_FILE%" echo ============================================================

    REM output-ul apare imediat in CMD si se salveaza si in log
    "%PYTHON_PATH%" "%~dp0..\ruleaza_live.py" "!SCRIPTS[%%i]!" "%OUT_TMP%"
    set RC=!ERRORLEVEL!

    type "%OUT_TMP%" >> "%NEW_LOG_FILE%"

    if !RC! NEQ 0 (
        >> "%NEW_LOG_FILE%" echo EROARE - Scriptul !SCRIPTS[%%i]! a esuat cu codul !RC!
        echo EROARE - Scriptul a esuat cu codul !RC!
        set /a errors+=1
        if "%EDITOR_AUTOMATION%"=="1" exit /b !RC!
    ) else (
        >> "%NEW_LOG_FILE%" echo [OK] Script finalizat cu succes
        echo [OK] Script finalizat cu succes
    )

    set /a count+=1

    REM Timeout mai lung dupa scriptul 7 (normalizare lead-uri)
    if %%i==7 (
        echo [ASTEPTARE] Pauza de 5 secunde dupa normalizare lead-uri...
        timeout /t 5 >nul
    ) else (
        timeout /t 2 >nul
    )
)
if exist "%OUT_TMP%" del "%OUT_TMP%"
set /a ok=count-errors
call :rezumat
echo.
echo ============================================================
echo RAPORT FINAL
echo ============================================================
echo Total scripturi: %total%
echo Scripturi rulate cu succes: %ok%
echo Scripturi cu erori: %errors%
if %errors% GTR 0 (
    echo.
    echo SCRIPTURI CU ERORI:
    "%PYTHON_PATH%" "%~dp0..\erori_cmd.py" "%NEW_LOG_FILE%"
)
echo.
if %errors% GTR 0 (
    echo [ATENTIE] Au aparut erori. Verificati %NEW_LOG_FILE%
) else (
    echo [SUCCES] Toate scripturile au rulat cu succes!
)
echo.
echo Log file: %NEW_LOG_FILE%
echo (la final are sectiunea REZUMAT PROBLEME: fiecare problema pe un rand, EROARE - descriere)
echo.
if "%EDITOR_AUTOMATION%"=="1" exit /b %errors%
pause
goto :eof

:rezumat
:: Aduna toate problemele din log si le scrie la final, fiecare ca: EROARE - <descriere>
>> "%NEW_LOG_FILE%" echo.
>> "%NEW_LOG_FILE%" echo Total scripturi: %total% / cu erori: %errors%
>> "%NEW_LOG_FILE%" echo Terminat: %DATE% %TIME%
"%PYTHON_PATH%" "%~dp0..\rezumat_log.py" "%NEW_LOG_FILE%"
goto :eof
