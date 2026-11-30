from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database as db
from config import ADMIN_IDS
from keyboards import (
    competitions_list_kb, competition_detail_kb, main_menu
)
from utils.helpers import format_competition, get_sport_label

router = Router()


# ─── COMPETITIONS LIST ────────────────────────────────────────────────────────

@router.message(F.text == "🏆 Musobaqalar")
async def show_competitions(message: Message):
    competitions = await db.get_active_competitions()
    if not competitions:
        await message.answer(
            "🏆 <b>Musobaqalar</b>\n\nHozircha faol musobaqalar mavjud emas.\n"
            "Tez orada yangi musobaqalar e'lon qilinadi! 🔔"
        )
        return

    await message.answer(
        f"🏆 <b>Faol musobaqalar</b>\n\n"
        f"Jami: <b>{len(competitions)}</b> ta musobaqa\n\n"
        f"Ko'rish uchun tanlang 👇",
        reply_markup=competitions_list_kb(competitions, page=0, prefix="comp"),
    )


@router.callback_query(F.data.startswith("comp_page:"))
async def competitions_page(call: CallbackQuery):
    page = int(call.data.split(":")[1])
    competitions = await db.get_active_competitions()
    await call.message.edit_reply_markup(
        reply_markup=competitions_list_kb(competitions, page=page, prefix="comp")
    )
    await call.answer()


@router.callback_query(F.data.startswith("comp:"))
async def competition_detail(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    if not comp:
        await call.answer("Musobaqa topilmadi!", show_alert=True)
        return

    is_admin = call.from_user.id in ADMIN_IDS
    is_reg = await db.is_registered(call.from_user.id, comp_id)
    count = await db.get_participants_count(comp_id)
    text = format_competition(comp, participants_count=count)

    kb = competition_detail_kb(
        comp_id=comp_id,
        is_registered=is_reg,
        status=comp["status"],
        is_admin=is_admin,
    )

    if comp["photo_id"]:
        try:
            await call.message.answer_photo(
                photo=comp["photo_id"],
                caption=text,
                reply_markup=kb,
            )
        except Exception:
            await call.message.answer(text, reply_markup=kb)
    else:
        await call.message.answer(text, reply_markup=kb)

    await call.answer()


# ─── CALENDAR ─────────────────────────────────────────────────────────────────

@router.message(F.text == "📅 Musobaqa taqvimi")
async def show_calendar(message: Message):
    competitions = await db.get_upcoming_competitions()
    if not competitions:
        await message.answer(
            "📅 <b>Musobaqa taqvimi</b>\n\n"
            "Hozircha rejalashtirilgan musobaqalar yo'q."
        )
        return

    text = "📅 <b>Musobaqa taqvimi</b>\n\n"
    for comp in competitions:
        sport = get_sport_label(comp["sport_type"])
        text += (
            f"🏆 <b>{comp['name']}</b>\n"
            f"  {sport}\n"
            f"  📅 {comp['start_date']} — 🕐 {comp['start_time']}\n"
            f"  📍 {comp['location'] or 'Belgilanmagan'}\n\n"
        )

    await message.answer(text)


# ─── RESULTS HISTORY ─────────────────────────────────────────────────────────

@router.message(F.text == "📜 Natijalar tarixi")
async def results_history(message: Message):
    competitions = await db.get_all_competitions()
    finished = [c for c in competitions if c["status"] == "finished"]

    if not finished:
        await message.answer(
            "📜 <b>Natijalar tarixi</b>\n\n"
            "Hali tugagan musobaqalar yo'q."
        )
        return

    await message.answer(
        f"📜 <b>Natijalar tarixi</b>\n\n"
        f"Tugagan musobaqalar: <b>{len(finished)}</b> ta\n\n"
        f"Ko'rish uchun tanlang 👇",
        reply_markup=competitions_list_kb(finished, page=0, prefix="hist"),
    )


@router.callback_query(F.data.startswith("hist:"))
async def history_detail(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    results = await db.get_competition_results(comp_id)

    if not results:
        await call.message.answer(
            f"📜 <b>{comp['name']}</b>\n\nNatijalar hali kiritilmagan."
        )
    else:
        from utils.helpers import format_results
        text = format_results(results, comp["name"])
        await call.message.answer(text)

    await call.answer()


@router.callback_query(F.data.startswith("comp_rating:"))
async def competition_rating(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    results = await db.get_competition_results(comp_id)

    if not results:
        await call.answer(
            f"📊 {comp['name']} uchun hali natijalar yo'q.", show_alert=True
        )
        return

    from utils.helpers import format_results
    text = format_results(results, comp["name"])
    await call.message.answer(text)
    await call.answer()


# ─── BRACKET ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("bracket:"))
async def show_bracket(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    matches = await db.get_bracket(comp_id)

    from utils.helpers import format_bracket
    text = format_bracket(matches, comp["name"])
    await call.message.answer(text)
    await call.answer()


# ─── ALREADY REGISTERED ───────────────────────────────────────────────────────

@router.callback_query(F.data == "already_registered")
async def already_registered(call: CallbackQuery):
    await call.answer(
        "✅ Siz allaqachon bu musobaqaga ro'yxatdan o'tgansiz!",
        show_alert=True,
    )
