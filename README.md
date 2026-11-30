# 🏆 Competition Pro — Universal Musobaqalar Telegram Boti

Professional, to'liq ishlaydigan Telegram bot — sport musobaqalarini boshqarish, ro'yxatdan o'tkazish, reyting yuritish va natijalarni kuzatish uchun.

---

## ⚙️ O'rnatish

### 1. Talablar
- Python 3.10 yoki undan yuqori
- pip

### 2. Bot tokeni olish
1. Telegram da [@BotFather](https://t.me/BotFather) ga yozing
2. `/newbot` buyrug'ini yuboring
3. Bot nomini va username'ini kiriting
4. Tokenni nusxalab oling

### 3. Admin ID olish
1. [@userinfobot](https://t.me/userinfobot) ga `/start` yuboring
2. Chiqgan `Id` raqamini nusxalab oling

### 4. Loyihani sozlash

```bash
# Loyiha papkasiga o'ting
cd competition_pro

# Virtual muhit yarating (tavsiya etiladi)
python -m venv venv

# Virtual muhitni faollashtiring
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Kutubxonalarni o'rnating
pip install -r requirements.txt
```

### 5. .env faylini yaratish

`.env.example` faylini `.env` nomi bilan nusxalang:

```bash
cp .env.example .env
```

`.env` faylini oching va to'ldiring:

```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_IDS=123456789,987654321
DATABASE_PATH=data/competition_pro.db
TIMEZONE=Asia/Tashkent
```

### 6. Botni ishga tushirish

```bash
python main.py
```

---

## 📁 Fayl Tuzilmasi

```
competition_pro/
├── main.py               — Botni ishga tushirish
├── config.py             — Sozlamalar va konstantalar
├── database.py           — SQLite ma'lumotlar bazasi
├── keyboards.py          — Barcha tugmalar
├── scheduler.py          — Avtomatik eslatmalar
├── requirements.txt      — Kutubxonalar
├── .env                  — Maxfiy sozlamalar (yarating)
├── .env.example          — Namuna
├── handlers/
│   ├── start.py          — /start va asosiy menyu
│   ├── competitions.py   — Musobaqalar ro'yxati va tafsilot
│   ├── registration.py   — Ro'yxatdan o'tish
│   ├── profile.py        — Profil, reyting, yetakchilar
│   └── admin.py          — Admin panel
├── utils/
│   └── helpers.py        — Yordamchi funksiyalar
└── data/
    ├── competition_pro.db  — Ma'lumotlar bazasi (avtomatik yaratiladi)
    └── bot.log             — Log fayli (avtomatik yaratiladi)
```

---

## 🚀 Funksiyalar

### Foydalanuvchilar uchun
| Funksiya | Tavsif |
|---|---|
| 🏆 Musobaqalar | Faol musobaqalar ro'yxati |
| 📝 Ro'yxatdan o'tish | Musobaqaga yozilish (ism, telefon) |
| 📊 Reyting | Musobaqa bo'yicha reyting |
| 🥇 Yetakchilar | Umumiy reyting jadvali |
| 📅 Taqvim | Kelgusi musobaqalar |
| 🔔 Eslatmalar | Bildirishnomalarni boshqarish |
| 👤 Profil | Shaxsiy statistika |
| 📜 Tarix | Tugagan musobaqalar natijalari |

### Admin uchun
| Funksiya | Tavsif |
|---|---|
| ➕ Musobaqa yaratish | 11 qadamli master |
| 📋 Barcha musobaqalar | Tahrirlash, o'chirish |
| 👥 Qatnashchilar | To'liq ro'yxat |
| 🏅 Natija kiritish | Har bir qatnashchi uchun |
| 🎯 Turnir jadvali | Bracket avtomatik generatsiya |
| 📢 Xabar yuborish | Barcha foydalanuvchilarga broadcast |
| 📈 Statistika | Bot hisobotlari |

### Avtomatik tizimlar
- ⏰ Musobaqadan **1 kun** oldin eslatma
- ⏰ Musobaqadan **1 soat** oldin eslatma
- 🚀 Musobaqa **boshlanishida** eslatma
- 🔒 Ro'yxatdan o'tish muddati tugaganda **avtomatik yopiladi**
- 📢 Yangi musobaqa yaratilganda **barcha foydalanuvchilarga** xabar

---

## 🔄 Fon rejimida ishlatish (Linux/Server)

### systemd servisi

`/etc/systemd/system/competition_bot.service` faylini yarating:

```ini
[Unit]
Description=Competition Pro Telegram Bot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/competition_pro
ExecStart=/path/to/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable competition_bot
sudo systemctl start competition_bot
sudo systemctl status competition_bot
```

### screen yoki tmux (oddiy usul)

```bash
screen -S bot
python main.py
# Ctrl+A, D — botni fonda qoldirish
```

---

## 📝 Muhim eslatmalar

- `.env` faylini hech kim bilan ulashmang
- `data/` papkasini muntazam zaxiralang
- Adminlar faqat `ADMIN_IDS` da ko'rsatilgan ID lar
- Bot to'xtatilganda barcha ma'lumotlar saqlanib qoladi
