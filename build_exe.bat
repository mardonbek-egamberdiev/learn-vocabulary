@echo off
chcp 65001 >nul
title English-Uzbek Game - EXE Builder
echo.
echo ============================================
echo   English-Uzbek Game - EXE yasash
echo ============================================
echo.

:: Python topish: py / python3 / python
set PYTHON=

py --version >nul 2>&1
if not errorlevel 1 set PYTHON=py

if "%PYTHON%"=="" (
    python3 --version >nul 2>&1
    if not errorlevel 1 set PYTHON=python3
)

if "%PYTHON%"=="" (
    python --version >nul 2>&1
    if not errorlevel 1 set PYTHON=python
)

if "%PYTHON%"=="" (
    echo [XATO] Python topilmadi!
    echo.
    echo https://www.python.org/downloads/ dan yuklab ornatng.
    echo Ornatishda "Add Python to PATH" belgisini qoying!
    echo.
    pause
    exit /b 1
)

echo [OK] Python topildi: %PYTHON%
%PYTHON% --version
echo.

:: Paketlarni ornatish
echo [1/3] pygame va pyinstaller ornatilmoqda...
%PYTHON% -m pip install pygame pyinstaller --quiet --no-warn-script-location
if errorlevel 1 (
    echo [XATO] Paketlar ornatilmadi. Internet aloqasini tekshiring.
    pause
    exit /b 1
)
echo [OK] Paketlar tayyor.
echo.

:: EXE yasash
echo [2/3] EXE yaratilmoqda (1-3 daqiqa)...
%PYTHON% -m PyInstaller --onefile --windowed --name EnglishUzbek english_uzbek_game.py
if errorlevel 1 (
    echo [XATO] EXE yasashda xato.
    pause
    exit /b 1
)
echo [OK] EXE tayyor.
echo.

:: vocabulary.txt ko'chirish
echo [3/3] vocabulary.txt kochirimoqda...
if exist vocabulary.txt (
    copy /Y vocabulary.txt dist\vocabulary.txt >nul
    echo [OK] vocabulary.txt kochiridi.
) else (
    echo [OGOHLANTIRISH] vocabulary.txt topilmadi, qolda dist\ ga kochiring.
)

echo.
echo ============================================
echo   TAYYOR!
echo   dist\ papkasini oching:
echo     EnglishUzbek.exe
echo     vocabulary.txt
echo   Ikkalasi bir papkada turishi shart!
echo ============================================
echo.
explorer dist
pause
