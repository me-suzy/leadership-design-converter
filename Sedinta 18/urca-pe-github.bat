@echo off
chcp 65001 >nul
setlocal
:: ============================================================
::  Urca pe GitHub tot ce s-a schimbat in acest folder
::  (fisiere noi, modificate sau sterse, cu tot cu subfoldere)
::  Repository: https://github.com/me-suzy/Parsing-WEBSITE---FINAL-2026
::
::  Folosire: dublu-clic pe acest fisier.
::  Optional, din CMD:  urca-pe-github.bat "mesajul tau"
:: ============================================================
cd /d "%~dp0"

where git >nul 2>&1 || (echo EROARE - git nu este instalat sau nu e in PATH. & pause & exit /b 1)

if not exist ".git" (
    echo EROARE - Folderul nu este legat de GitHub ^(lipseste .git^).
    echo Ruleaza o singura data, in acest folder:
    echo   git init -b main
    echo   gh repo create Parsing-WEBSITE---FINAL-2026 --private --source . --remote origin --push
    pause
    exit /b 1
)

:: mesajul commit-ului: cel dat ca parametru, altfel data si ora
for /f %%a in ('powershell -NoProfile -Command "Get-Date -Format \"yyyy-MM-dd HH:mm\""') do set DATA=%%a
for /f "tokens=2" %%a in ('powershell -NoProfile -Command "Get-Date -Format \"yyyy-MM-dd HH:mm\""') do set ORA=%%a
set "MESAJ=%~1"
if "%MESAJ%"=="" set "MESAJ=Actualizare %DATA% %ORA%"

echo ============================================================
echo  Folder: %CD%
echo ============================================================
echo.
echo [1/3] Adaug toate schimbarile...
git add -A
if errorlevel 1 (echo EROARE - git add a esuat. & pause & exit /b 1)

git diff --cached --quiet
if not errorlevel 1 (
    echo.
    echo Nimic nou de urcat - GitHub are deja ultima versiune.
    echo.
    pause
    exit /b 0
)

echo.
echo Fisiere schimbate:
git -c core.quotepath=false diff --cached --name-status
echo.
echo [2/3] Salvez schimbarile: "%MESAJ%"
git commit -q -m "%MESAJ%"
if errorlevel 1 (echo EROARE - git commit a esuat. & pause & exit /b 1)

echo.
echo [3/3] Urc pe GitHub...
git push
if errorlevel 1 (
    echo.
    echo EROARE - Urcarea pe GitHub a esuat. Verifica internetul sau ruleaza "gh auth login".
    pause
    exit /b 1
)

echo.
echo [SUCCES] Gata. Vezi: https://github.com/me-suzy/Parsing-WEBSITE---FINAL-2026
echo.
pause
