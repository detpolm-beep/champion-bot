@echo off
echo ============================================
echo   Competition Pro Bot - O'rnatish
echo ============================================
echo.

:: Python tekshirish
python --version >nul 2>&1
if errorlevel 1 (
    echo [XATO] Python topilmadi! https://python.org dan yuklab oling.
    pause
    exit /b 1
)
echo [OK] Python topildi.

:: Virtual muhit yaratish
if not exist "venv" (
    echo [*] Virtual muhit yaratilmoqda...
    python -m venv venv
    echo [OK] Virtual muhit yaratildi.
) else (
    echo [OK] Virtual muhit mavjud.
)

:: Faollashtirish
call venv\Scripts\activate.bat

:: Kutubxonalarni o'rnatish
echo [*] Kutubxonalar o'rnatilmoqda...
pip install -r requirements.txt --quiet
echo [OK] Kutubxonalar o'rnatildi.

:: .env fayl yaratish
if not exist ".env" (
    copy .env.example .env >nul
    echo [!] .env fayli yaratildi. Uni to'ldiring!
    echo     Notepad bilan ochish uchun Enter bosing...
    pause
    notepad .env
) else (
    echo [OK] .env fayli mavjud.
)

:: data papkasini yaratish
if not exist "data" mkdir data

echo.
echo ============================================
echo   O'rnatish tugadi!
echo.
echo   Botni ishga tushirish:
echo     python main.py
echo ============================================
echo.
pause
