from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

import database as db
from keyboards import notification_toggle_kb, main_menu
from config import ADMIN_IDS
from utils.helpers import format_profile, format_results, get_sport_label

router = Router()


@router.message(F.text == "👤 Mening profilim")
async def show_profile(message: Message):
    user = await db.get_user(message.from_user.id)
    if not user:
        await message.answer("❌ Profil topilmadi. /start buyrug'ini yuboring.")
        return

    # Get user rank
    leaderboard = await db.get_global_leaderboard(limit=1000)
    rank = None
    for entry in leaderboard:
        if entry["telegram_id"] == message.from_user.id:
            rank = entry["rank"]
            break

    text = format_profile(user, rank=rank)

    # Add registered competitions
    registrations = await db.get_user_registrations(message.from_user.id)
    if registrations:
        text += f"\n📅 <b>Ro'yxatdan o'tgan musobaqalar ({len(registrations)}):</b>\n"
        for reg in registrations[:5]:
            sport = get_sport_label(reg["sport_type"])
            text += f"  • {reg['name']} — {reg['start_date']}\n"
        if len(registrations) > 5:
            text += f"  <i>...va yana {len(registrations) - 5} ta</i>\n"

    notif_enabled = bool(user["notifications_enabled"])
    notif_status = "✅ Yoqilgan" if notif_enabled else "❌ O'chirilgan"
    text += f"\n🔔 Eslatmalar: {notif_status}"

    await message.answer(
        text,
        reply_markup=notification_toggle_kb(notif_enabled),
    )


@router.callback_query(F.data.startswith("notif:"))
async def toggle_notifications(call: CallbackQuery):
    action = call.data.split(":")[1]
    enabled = 1 if action == "on" else 0

    async with __import__("aiosqlite").connect(__import__("config").DATABASE_PATH) as db_conn:
        await db_conn.execute(
            "UPDATE users SET notifications_enabled = ? WHERE telegram_id = ?",
            (enabled, call.from_user.id),
        )
        await db_conn.commit()

    status = "yoqildi ✅" if enabled else "o'chirildi ❌"
    await call.answer(f"Eslatmalar {status}", show_alert=True)
    await call.message.edit_reply_markup(
        reply_markup=notification_toggle_kb(bool(enabled))
    )


@router.message(F.text == "📊 Reyting")
async def show_rating_menu(message: Message):
    competitions = await db.get_all_competitions()
    finished_or_ongoing = [c for c in competitions if c["status"] in ("ongoing", "finished")]

    if not finished_or_ongoing:
        await message.answer(
            "📊 <b>Reyting</b>\n\nHali natijali musobaqalar yo'q."
        )
        return

    from keyboards import competitions_list_kb
    await message.answer(
        "📊 <b>Reyting</b>\n\nQaysi musobaqa reytingini ko'rmoqchisiz?",
        reply_markup=competitions_list_kb(finished_or_ongoing, page=0, prefix="rating"),
    )


@router.callback_query(F.data.startswith("rating:"))
async def show_competition_rating(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    results = await db.get_competition_results(comp_id)

    text = format_results(results, comp["name"])
    await call.message.answer(text)
    await call.answer()


@router.message(F.text == "🥇 Yetakchilar")
async def show_leaderboard(message: Message):
    users = await db.get_global_leaderboard(limit=20)
    from utils.helpers import format_leaderboard
    text = format_leaderboard(users)

    # Show user's own rank
    user = await db.get_user(message.from_user.id)
    if user and user["total_points"] > 0:
        for entry in users:
            if entry["telegram_id"] == message.from_user.id:
                text += f"\n━━━━━━━━━━━━\n👤 <b>Sizning o'rningiz: #{entry['rank']}</b>\n"
                break

    await message.answer(text)


@router.message(F.text == "🔔 Eslatmalar")
async def show_notifications_info(message: Message):
    user = await db.get_user(message.from_user.id)
    notif_enabled = bool(user["notifications_enabled"]) if user else True

    registrations = await db.get_user_registrations(message.from_user.id)

    notif_text = "✅ Yoqilgan" if notif_enabled else "❌ O'chirilgan"
    text = "🔔 <b>Eslatmalar</b>\n\n"
    text += f"Holat: {notif_text}\n\n"

    if registrations:
        text += "<b>Musobaqa eslatmalari:</b>\n"
        text += "Bot quyidagi vaqtlarda sizga eslatma yuboradi:\n"
        text += "  • Musobaqadan <b>1 kun</b> oldin\n"
        text += "  • Musobaqadan <b>1 soat</b> oldin\n"
        text += "  • Musobaqa <b>boshlanishida</b>\n\n"

        text += "<b>Sizning musobaqalaringiz:</b>\n"
        for reg in registrations:
            text += f"  🏆 {reg['name']} — {reg['start_date']}\n"
    else:
        text += "Hali hech qanday musobaqaga ro'yxatdan o'tmagansiz.\n"
        text += "Musobaqaga ro'yxatdan o'tsangiz, eslatmalar keladi! 🏆"

    await message.answer(
        text,
        reply_markup=notification_toggle_kb(notif_enabled),
    )
