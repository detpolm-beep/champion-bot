#!/bin/bash
echo "============================================"
echo "  Competition Pro Bot - O'rnatish (Linux)"
echo "============================================"
echo ""

# Python tekshirish
if ! command -v python3 &> /dev/null; then
    echo "[XATO] Python3 topilmadi!"
    exit 1
fi
echo "[OK] Python3 topildi: $(python3 --version)"

# Virtual muhit
if [ ! -d "venv" ]; then
    echo "[*] Virtual muhit yaratilmoqda..."
    python3 -m venv venv
    echo "[OK] Virtual muhit yaratildi."
fi
source venv/bin/activate

# Kutubxonalar
echo "[*] Kutubxonalar o'rnatilmoqda..."
pip install -r requirements.txt -q
echo "[OK] Kutubxonalar tayyor."

# .env
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "[!] .env fayli yaratildi. Quyidagi buyruq bilan tahrirlang:"
    echo "    nano .env"
    echo ""
fi

mkdir -p data

echo "============================================"
echo "  Botni ishga tushirish:"
echo "    source venv/bin/activate"
echo "    python main.py"
echo "============================================"
