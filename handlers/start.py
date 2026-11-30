from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command

import database as db
from config import ADMIN_IDS
from keyboards import main_menu

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    user = message.from_user
    await db.upsert_user(
        telegram_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )
    is_admin = user.id in ADMIN_IDS

    await message.answer(
        f"👋 Assalomu alaykum, <b>{user.first_name}</b>!\n\n"
        f"🏆 <b>Competition Pro</b> ga xush kelibsiz!\n\n"
        f"Bu yerda siz:\n"
        f"• Sport musobaqalarini ko'rishingiz\n"
        f"• Ro'yxatdan o'tishingiz\n"
        f"• Reytinglarni kuzatishingiz\n"
        f"• Natijalarni ko'rishingiz mumkin!\n\n"
        f"Quyidagi menyudan foydalaning 👇",
        reply_markup=main_menu(is_admin=is_admin),
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "ℹ️ <b>Yordam</b>\n\n"
        "🏆 <b>Musobaqalar</b> — faol musobaqalar ro'yxati\n"
        "📝 <b>Ro'yxatdan o'tish</b> — musobaqaga yozilish\n"
        "📊 <b>Reyting</b> — musobaqa reytingi\n"
        "🥇 <b>Yetakchilar</b> — umumiy reyting\n"
        "📅 <b>Taqvim</b> — kelgusi musobaqalar\n"
        "🔔 <b>Eslatmalar</b> — bildirishnomalar\n"
        "👤 <b>Profil</b> — shaxsiy ma'lumotlar\n"
        "📜 <b>Tarix</b> — o'tgan musobaqalar\n\n"
        "Savollar uchun adminlarga murojaat qiling.",
    )


@router.message(F.text == "🏠 Asosiy menyu")
async def back_to_main(message: Message):
    is_admin = message.from_user.id in ADMIN_IDS
    await message.answer(
        "🏠 <b>Asosiy menyu</b>",
        reply_markup=main_menu(is_admin=is_admin),
    )
