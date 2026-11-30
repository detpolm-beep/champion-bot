from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Filter

import database as db
from config import ADMIN_IDS, SPORT_TYPES, COMPETITION_STATUS
from keyboards import (
    admin_panel_kb, cancel_kb, main_menu, sport_types_kb,
    competition_status_kb, admin_edit_kb, competitions_list_kb,
    confirm_kb, match_winner_kb,
)
from utils.helpers import format_competition, get_sport_label, generate_bracket

router = Router()


# ─── ADMIN FILTER ─────────────────────────────────────────────────────────────

class IsAdmin(Filter):
    async def __call__(self, event) -> bool:
        user_id = getattr(event.from_user, "id", None)
        return user_id in ADMIN_IDS


# ─── ADMIN PANEL ─────────────────────────────────────────────────────────────

@router.message(IsAdmin(), F.text == "⚙️ Admin panel")
async def admin_panel(message: Message):
    stats = await db.get_stats()
    await message.answer(
        f"⚙️ <b>Admin Panel</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{stats['total_users']}</b>\n"
        f"🏆 Jami musobaqalar: <b>{stats['total_comps']}</b>\n"
        f"🔵 Faol musobaqalar: <b>{stats['active_comps']}</b>\n"
        f"📝 Jami ro'yxatlar: <b>{stats['total_regs']}</b>",
        reply_markup=admin_panel_kb(),
    )


# ─── CREATE COMPETITION ───────────────────────────────────────────────────────

class CreateCompState(StatesGroup):
    name = State()
    sport_type = State()
    location = State()
    start_date = State()
    start_time = State()
    registration_deadline = State()
    prize_info = State()
    requirements = State()
    description = State()
    max_participants = State()
    photo = State()
    confirm = State()


@router.message(IsAdmin(), F.text == "➕ Musobaqa yaratish")
async def create_competition_start(message: Message, state: FSMContext):
    await state.set_state(CreateCompState.name)
    await message.answer(
        "➕ <b>Yangi musobaqa yaratish</b>\n\n"
        "<b>1-qadam:</b> Musobaqa nomini kiriting:",
        reply_markup=cancel_kb(),
    )


@router.message(CreateCompState.name)
async def comp_get_name(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    if len(message.text.strip()) < 3:
        await message.answer("⚠️ Nom juda qisqa. Qayta kiriting:")
        return
    await state.update_data(name=message.text.strip())
    await state.set_state(CreateCompState.sport_type)
    await message.answer(
        "<b>2-qadam:</b> Sport turini tanlang:",
        reply_markup=sport_types_kb(),
    )


@router.callback_query(CreateCompState.sport_type, F.data.startswith("sport:"))
async def comp_get_sport(call: CallbackQuery, state: FSMContext):
    sport_key = call.data.split(":")[1]
    await state.update_data(sport_type=sport_key)
    await state.set_state(CreateCompState.location)
    await call.message.answer(
        f"✅ Sport turi: <b>{get_sport_label(sport_key)}</b>\n\n"
        f"<b>3-qadam:</b> Manzilni kiriting (shahar, stadion va h.k.):",
        reply_markup=cancel_kb(),
    )
    await call.answer()


@router.message(CreateCompState.location)
async def comp_get_location(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    await state.update_data(location=message.text.strip())
    await state.set_state(CreateCompState.start_date)
    await message.answer(
        "<b>4-qadam:</b> Musobaqa sanasini kiriting:\n"
        "Format: <code>YYYY-MM-DD</code>\n"
        "Masalan: <code>2025-03-15</code>"
    )


@router.message(CreateCompState.start_date)
async def comp_get_date(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    import re
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", message.text.strip()):
        await message.answer("⚠️ Noto'g'ri format. Masalan: <code>2025-03-15</code>")
        return
    await state.update_data(start_date=message.text.strip())
    await state.set_state(CreateCompState.start_time)
    await message.answer(
        "<b>5-qadam:</b> Musobaqa vaqtini kiriting:\n"
        "Format: <code>HH:MM</code>\n"
        "Masalan: <code>10:00</code>"
    )


@router.message(CreateCompState.start_time)
async def comp_get_time(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    import re
    if not re.match(r"^\d{2}:\d{2}$", message.text.strip()):
        await message.answer("⚠️ Noto'g'ri format. Masalan: <code>10:00</code>")
        return
    await state.update_data(start_time=message.text.strip())
    await state.set_state(CreateCompState.registration_deadline)
    await message.answer(
        "<b>6-qadam:</b> Ro'yxatdan o'tish muddatini kiriting:\n"
        "Format: <code>YYYY-MM-DD HH:MM</code>\n"
        "Masalan: <code>2025-03-10 23:59</code>\n"
        "O'tkazib yuborish uchun: <code>-</code>"
    )


@router.message(CreateCompState.registration_deadline)
async def comp_get_deadline(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    deadline = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(registration_deadline=deadline)
    await state.set_state(CreateCompState.prize_info)
    await message.answer(
        "<b>7-qadam:</b> Sovrin ma'lumotlarini kiriting:\n"
        "Masalan:\n<i>1-o'rin: 1 000 000 so'm\n2-o'rin: 500 000 so'm</i>\n\n"
        "O'tkazib yuborish: <code>-</code>"
    )


@router.message(CreateCompState.prize_info)
async def comp_get_prize(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    prize = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(prize_info=prize)
    await state.set_state(CreateCompState.requirements)
    await message.answer(
        "<b>8-qadam:</b> Qatnashish talablarini kiriting:\n"
        "Masalan: <i>Yoshi 18+, o'z sport kiyimlari</i>\n\n"
        "O'tkazib yuborish: <code>-</code>"
    )


@router.message(CreateCompState.requirements)
async def comp_get_requirements(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    req = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(requirements=req)
    await state.set_state(CreateCompState.description)
    await message.answer(
        "<b>9-qadam:</b> Qo'shimcha ta'rif kiriting:\n"
        "O'tkazib yuborish: <code>-</code>"
    )


@router.message(CreateCompState.description)
async def comp_get_description(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    desc = None if message.text.strip() == "-" else message.text.strip()
    await state.update_data(description=desc)
    await state.set_state(CreateCompState.max_participants)
    await message.answer(
        "<b>10-qadam:</b> Maksimal qatnashchilar sonini kiriting:\n"
        "Cheklovsiz uchun: <code>0</code>"
    )


@router.message(CreateCompState.max_participants)
async def comp_get_max(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    try:
        max_p = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting. Masalan: <code>32</code>")
        return
    await state.update_data(max_participants=max_p)
    await state.set_state(CreateCompState.photo)
    await message.answer(
        "<b>11-qadam:</b> Musobaqa rasmini yuboring (ixtiyoriy):\n"
        "O'tkazib yuborish: <code>-</code>"
    )


@router.message(CreateCompState.photo)
async def comp_get_photo(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return

    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.text and message.text.strip() != "-":
        await message.answer("⚠️ Rasm yuboring yoki '-' kiriting.")
        return

    await state.update_data(photo_id=photo_id)
    data = await state.get_data()
    await state.set_state(CreateCompState.confirm)

    # Show summary
    sport = get_sport_label(data.get("sport_type", ""))
    summary = (
        f"📋 <b>Musobaqa ma'lumotlari:</b>\n\n"
        f"📛 Nomi: <b>{data.get('name')}</b>\n"
        f"🏅 Sport: <b>{sport}</b>\n"
        f"📍 Manzil: <b>{data.get('location')}</b>\n"
        f"📅 Sana: <b>{data.get('start_date')}</b>\n"
        f"🕐 Vaqt: <b>{data.get('start_time')}</b>\n"
        f"⏰ Muddat: <b>{data.get('registration_deadline') or 'Belgilanmagan'}</b>\n"
        f"🥇 Sovrin: <b>{data.get('prize_info') or '—'}</b>\n"
        f"📋 Talablar: <b>{data.get('requirements') or '—'}</b>\n"
        f"👥 Maks. qatnashchi: <b>{data.get('max_participants') or 'Cheksiz'}</b>\n\n"
        f"Saqlashni tasdiqlaysizmi?"
    )

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Saqlash", callback_data="save_comp")
    builder.button(text="❌ Bekor qilish", callback_data="cancel_comp")
    builder.adjust(2)

    await message.answer(summary, reply_markup=builder.as_markup())


@router.callback_query(CreateCompState.confirm, F.data == "save_comp")
async def save_competition(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    data["created_by"] = call.from_user.id
    data["status"] = "registration"

    comp_id = await db.create_competition(data)

    # Schedule notifications
    await _schedule_notifications(comp_id, data.get("start_date"), data.get("start_time"))

    await state.clear()
    await call.message.answer(
        f"✅ <b>Musobaqa muvaffaqiyatli yaratildi!</b>\n\n"
        f"🆔 ID: <b>{comp_id}</b>\n"
        f"🏆 Nom: <b>{data.get('name')}</b>\n\n"
        f"Barcha foydalanuvchilarga xabar yuborilmoqda...",
        reply_markup=admin_panel_kb(),
    )

    # Broadcast to all users
    comp = await db.get_competition(comp_id)
    await _broadcast_new_competition(call.bot, comp)
    await call.answer()


async def _schedule_notifications(comp_id: int, start_date: str, start_time: str):
    from datetime import datetime, timedelta
    try:
        dt_str = f"{start_date} {start_time}"
        comp_dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")

        one_day_before = comp_dt - timedelta(days=1)
        one_hour_before = comp_dt - timedelta(hours=1)

        await db.add_notification(comp_id, "1_day", one_day_before.strftime("%Y-%m-%d %H:%M"))
        await db.add_notification(comp_id, "1_hour", one_hour_before.strftime("%Y-%m-%d %H:%M"))
        await db.add_notification(comp_id, "start", comp_dt.strftime("%Y-%m-%d %H:%M"))
    except Exception as e:
        print(f"Notification scheduling error: {e}")


async def _broadcast_new_competition(bot, comp):
    from keyboards import InlineKeyboardMarkup, InlineKeyboardButton
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    users = await db.get_all_users()
    sport = get_sport_label(comp["sport_type"])

    text = (
        f"🔔 <b>Yangi musobaqa e'lon qilindi!</b>\n\n"
        f"🏆 <b>{comp['name']}</b>\n\n"
        f"🏅 <b>Sport turi:</b> {sport}\n"
        f"📅 <b>Sana:</b> {comp['start_date']}\n"
        f"🕐 <b>Vaqt:</b> {comp['start_time']}\n"
        f"📍 <b>Manzil:</b> {comp['location'] or 'Belgilanmagan'}\n"
    )
    if comp["prize_info"]:
        text += f"🥇 <b>Sovrinlar:</b>\n{comp['prize_info']}\n"

    builder = InlineKeyboardBuilder()
    builder.button(
        text="📝 Ro'yxatdan o'tish",
        callback_data=f"register:{comp['id']}"
    )

    sent = 0
    for user in users:
        try:
            if comp["photo_id"]:
                await bot.send_photo(
                    chat_id=user["telegram_id"],
                    photo=comp["photo_id"],
                    caption=text,
                    reply_markup=builder.as_markup(),
                )
            else:
                await bot.send_message(
                    chat_id=user["telegram_id"],
                    text=text,
                    reply_markup=builder.as_markup(),
                )
            sent += 1
        except Exception:
            pass

    return sent


@router.callback_query(CreateCompState.confirm, F.data == "cancel_comp")
async def cancel_competition_creation(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("❌ Musobaqa yaratish bekor qilindi.", reply_markup=admin_panel_kb())
    await call.answer()


# ─── ALL COMPETITIONS (ADMIN) ─────────────────────────────────────────────────

@router.message(IsAdmin(), F.text == "📋 Barcha musobaqalar")
async def admin_all_competitions(message: Message):
    competitions = await db.get_all_competitions()
    if not competitions:
        await message.answer("Hali musobaqalar yaratilmagan.")
        return
    await message.answer(
        f"📋 <b>Barcha musobaqalar</b> ({len(competitions)} ta)\n\nTanlang:",
        reply_markup=competitions_list_kb(competitions, page=0, prefix="admin_comp"),
    )


@router.callback_query(IsAdmin(), F.data.startswith("admin_comp:"))
async def admin_competition_detail(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    if not comp:
        await call.answer("Topilmadi!", show_alert=True)
        return
    count = await db.get_participants_count(comp_id)
    text = format_competition(comp, participants_count=count)

    from keyboards import competition_detail_kb
    kb = competition_detail_kb(
        comp_id=comp_id,
        is_registered=False,
        status=comp["status"],
        is_admin=True,
    )
    await call.message.answer(text, reply_markup=kb)
    await call.answer()


# ─── EDIT COMPETITION ─────────────────────────────────────────────────────────

class EditCompState(StatesGroup):
    choosing_field = State()
    entering_value = State()


@router.callback_query(IsAdmin(), F.data.startswith("admin_edit:"))
async def admin_edit_competition(call: CallbackQuery, state: FSMContext):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    await state.update_data(comp_id=comp_id)
    await state.set_state(EditCompState.choosing_field)
    await call.message.answer(
        f"✏️ <b>{comp['name']}</b> musobaqasini tahrirlash\n\nNimani o'zgartirmoqchisiz?",
        reply_markup=admin_edit_kb(comp_id),
    )
    await call.answer()


@router.callback_query(EditCompState.choosing_field, F.data.startswith("edit_field:"))
async def admin_edit_field(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    comp_id = int(parts[1])
    field = parts[2]

    field_names = {
        "name": "nomi", "sport_type": "sport turi", "location": "manzili",
        "start_date": "sanasi (YYYY-MM-DD)", "start_time": "vaqti (HH:MM)",
        "prize_info": "sovrin ma'lumoti", "requirements": "talablari",
        "registration_deadline": "ro'yxatdan o'tish muddati",
        "status": "holati", "description": "ta'rifi",
    }

    await state.update_data(field=field, comp_id=comp_id)
    await state.set_state(EditCompState.entering_value)

    if field == "sport_type":
        await call.message.answer(
            f"Sport turini tanlang:", reply_markup=sport_types_kb()
        )
    elif field == "status":
        await call.message.answer(
            f"Yangi holatni tanlang:", reply_markup=competition_status_kb()
        )
    else:
        await call.message.answer(
            f"Musobaqaning yangi <b>{field_names.get(field, field)}</b>ini kiriting:",
            reply_markup=cancel_kb(),
        )
    await call.answer()


@router.message(EditCompState.entering_value)
async def admin_save_edit(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    data = await state.get_data()
    await db.update_competition(data["comp_id"], {data["field"]: message.text.strip()})
    await state.clear()
    await message.answer(
        f"✅ Musobaqa muvaffaqiyatli yangilandi!",
        reply_markup=admin_panel_kb(),
    )


@router.callback_query(EditCompState.entering_value, F.data.startswith("sport:"))
async def admin_save_sport_edit(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    sport_key = call.data.split(":")[1]
    await db.update_competition(data["comp_id"], {"sport_type": sport_key})
    await state.clear()
    await call.message.answer(
        "✅ Sport turi yangilandi!", reply_markup=admin_panel_kb()
    )
    await call.answer()


@router.callback_query(EditCompState.entering_value, F.data.startswith("status:"))
async def admin_save_status_edit(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    status_key = call.data.split(":")[1]
    await db.update_competition(data["comp_id"], {"status": status_key})
    await state.clear()
    await call.message.answer(
        "✅ Holat yangilandi!", reply_markup=admin_panel_kb()
    )
    await call.answer()


# ─── DELETE COMPETITION ───────────────────────────────────────────────────────

@router.callback_query(IsAdmin(), F.data.startswith("admin_delete:"))
async def admin_delete_confirm(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    await call.message.answer(
        f"🗑️ <b>{comp['name']}</b> musobaqasini o'chirishni tasdiqlaysizmi?\n\n"
        f"⚠️ Bu amalni ortga qaytarib bo'lmaydi!",
        reply_markup=confirm_kb("delete", comp_id),
    )
    await call.answer()


@router.callback_query(IsAdmin(), F.data.startswith("confirm_delete:"))
async def admin_delete_competition(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    name = comp["name"] if comp else "Noma'lum"
    await db.delete_competition(comp_id)
    await call.message.answer(
        f"✅ <b>{name}</b> musobaqasi o'chirildi.",
        reply_markup=admin_panel_kb(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("cancel_delete:"))
async def cancel_delete(call: CallbackQuery):
    await call.message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
    await call.answer()


# ─── PARTICIPANTS ─────────────────────────────────────────────────────────────

@router.callback_query(IsAdmin(), F.data.startswith("admin_participants:"))
async def admin_view_participants(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)
    participants = await db.get_competition_participants(comp_id)

    if not participants:
        await call.answer("Hali ro'yxatdan o'tganlar yo'q.", show_alert=True)
        return

    text = f"👥 <b>{comp['name']} — Qatnashchilar</b>\n\n"
    text += f"Jami: <b>{len(participants)}</b> kishi\n\n"

    for i, p in enumerate(participants, 1):
        username = f" (@{p['username']})" if p["username"] else ""
        text += f"{i}. <b>{p['full_name']}</b>{username}\n"
        text += f"   📱 {p['phone']}\n"
        text += f"   📅 {p['registered_at'][:10]}\n\n"

    # Split long messages
    if len(text) > 4000:
        chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
        for chunk in chunks:
            await call.message.answer(chunk)
    else:
        await call.message.answer(text)
    await call.answer()


# ─── ENTER RESULTS ────────────────────────────────────────────────────────────

class ResultState(StatesGroup):
    choosing_participant = State()
    entering_position = State()
    entering_points = State()
    entering_wins = State()
    entering_losses = State()
    entering_draws = State()
    entering_notes = State()


@router.callback_query(IsAdmin(), F.data.startswith("admin_result:"))
async def admin_enter_result(call: CallbackQuery, state: FSMContext):
    comp_id = int(call.data.split(":")[1])
    participants = await db.get_competition_participants(comp_id)

    if not participants:
        await call.answer("Qatnashchilar yo'q!", show_alert=True)
        return

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    for p in participants:
        builder.button(
            text=p["full_name"],
            callback_data=f"res_user:{comp_id}:{p['user_id']}"
        )
    builder.adjust(2)

    await state.set_state(ResultState.choosing_participant)
    await state.update_data(comp_id=comp_id)
    await call.message.answer(
        f"🏅 <b>Natija kiritish</b>\n\nQatnashchini tanlang:",
        reply_markup=builder.as_markup(),
    )
    await call.answer()


@router.callback_query(ResultState.choosing_participant, F.data.startswith("res_user:"))
async def result_choose_user(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    comp_id = int(parts[1])
    user_id = int(parts[2])

    user = await db.get_user(user_id)
    await state.update_data(result_user_id=user_id, result_user_name=user["full_name"] if user else "?")
    await state.set_state(ResultState.entering_position)
    await call.message.answer(
        f"👤 <b>{user['full_name'] if user else '?'}</b>\n\n"
        f"<b>O'rnini kiriting</b> (1, 2, 3, ...):",
        reply_markup=cancel_kb(),
    )
    await call.answer()


@router.message(ResultState.entering_position)
async def result_position(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return
    try:
        pos = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(result_position=pos)
    await state.set_state(ResultState.entering_points)
    await message.answer("<b>Ball sonini kiriting:</b>")


@router.message(ResultState.entering_points)
async def result_points(message: Message, state: FSMContext):
    try:
        pts = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(result_points=pts)
    await state.set_state(ResultState.entering_wins)
    await message.answer("<b>G'alabalar sonini kiriting:</b>")


@router.message(ResultState.entering_wins)
async def result_wins(message: Message, state: FSMContext):
    try:
        w = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(result_wins=w)
    await state.set_state(ResultState.entering_losses)
    await message.answer("<b>Mag'lubiyatlar sonini kiriting:</b>")


@router.message(ResultState.entering_losses)
async def result_losses(message: Message, state: FSMContext):
    try:
        l = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(result_losses=l)
    await state.set_state(ResultState.entering_draws)
    await message.answer("<b>Duranglar sonini kiriting (0 bo'lsa 0):</b>")


@router.message(ResultState.entering_draws)
async def result_draws(message: Message, state: FSMContext):
    try:
        d = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting:")
        return
    await state.update_data(result_draws=d)
    await state.set_state(ResultState.entering_notes)
    await message.answer("<b>Izoh kiriting (ixtiyoriy, o'tkazish uchun '-'):</b>")


@router.message(ResultState.entering_notes)
async def result_notes(message: Message, state: FSMContext):
    notes = None if message.text.strip() == "-" else message.text.strip()
    data = await state.get_data()

    await db.add_result(
        comp_id=data["comp_id"],
        user_id=data["result_user_id"],
        position=data["result_position"],
        points=data["result_points"],
        wins=data["result_wins"],
        losses=data["result_losses"],
        draws=data["result_draws"],
        notes=notes,
    )

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    medal = medals.get(data["result_position"], f"{data['result_position']}.")

    await state.clear()
    await message.answer(
        f"✅ <b>Natija saqlandi!</b>\n\n"
        f"{medal} <b>{data['result_user_name']}</b>\n"
        f"⭐ Ball: {data['result_points']}\n"
        f"🥇 G'alabalar: {data['result_wins']}\n"
        f"❌ Mag'lubiyatlar: {data['result_losses']}\n"
        f"🤝 Duranglar: {data['result_draws']}",
        reply_markup=admin_panel_kb(),
    )


# ─── BRACKET GENERATION ───────────────────────────────────────────────────────

@router.callback_query(IsAdmin(), F.data.startswith("admin_bracket:"))
async def admin_generate_bracket(call: CallbackQuery):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)

    if comp["bracket_generated"]:
        await call.answer("Jadval allaqachon yaratilgan!", show_alert=True)
        return

    participants = await db.get_competition_participants(comp_id)
    if len(participants) < 2:
        await call.answer("Kamida 2 qatnashchi kerak!", show_alert=True)
        return

    matches = generate_bracket(participants)

    for i, (p1, p2) in enumerate(matches, 1):
        if p1 is not None:  # Skip BYE vs BYE
            await db.create_bracket_match(comp_id, 1, i, p1, p2)

    await db.update_competition(comp_id, {"bracket_generated": 1, "status": "ongoing"})

    await call.message.answer(
        f"✅ <b>Turnir jadvali yaratildi!</b>\n\n"
        f"🎯 1-bosqich: <b>{len(matches)}</b> ta o'yin\n\n"
        f"O'yin natijalarini kiritish uchun musobaqa sahifasiga o'ting.",
        reply_markup=admin_panel_kb(),
    )
    await call.answer()


# ─── MATCH RESULTS ────────────────────────────────────────────────────────────

class MatchResultState(StatesGroup):
    entering_score = State()


@router.callback_query(IsAdmin(), F.data.startswith("match_win:"))
async def admin_match_winner(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    match_id = int(parts[1])
    winner_id = int(parts[2])

    await state.update_data(match_id=match_id, winner_id=winner_id)
    await state.set_state(MatchResultState.entering_score)
    await call.message.answer(
        "Natijani kiriting (masalan: <code>3:1</code>):",
        reply_markup=cancel_kb(),
    )
    await call.answer()


@router.message(MatchResultState.entering_score)
async def admin_match_score(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return

    data = await state.get_data()
    await db.update_match_result(data["match_id"], data["winner_id"], message.text.strip())
    await state.clear()
    await message.answer("✅ O'yin natijasi saqlandi!", reply_markup=admin_panel_kb())


# ─── BROADCAST ────────────────────────────────────────────────────────────────

class BroadcastState(StatesGroup):
    entering_message = State()
    confirming = State()


@router.message(IsAdmin(), F.text == "📢 Xabar yuborish")
async def broadcast_start(message: Message, state: FSMContext):
    await state.set_state(BroadcastState.entering_message)
    await message.answer(
        "📢 <b>Barcha foydalanuvchilarga xabar yuborish</b>\n\n"
        "Xabar matnini kiriting (rasm ham yuborishingiz mumkin):",
        reply_markup=cancel_kb(),
    )


@router.message(BroadcastState.entering_message)
async def broadcast_get_message(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
        return

    photo_id = None
    text = message.text or message.caption or ""

    if message.photo:
        photo_id = message.photo[-1].file_id

    await state.update_data(broadcast_text=text, broadcast_photo=photo_id)
    await state.set_state(BroadcastState.confirming)

    users_count = await db.get_all_users_count()

    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Yuborish", callback_data="confirm_broadcast")
    builder.button(text="❌ Bekor qilish", callback_data="cancel_broadcast")
    builder.adjust(2)

    await message.answer(
        f"📢 <b>Xabarni tasdiqlang</b>\n\n"
        f"👥 Qabul qiluvchilar: <b>{users_count}</b> kishi\n\n"
        f"Xabar:\n{text[:500]}{'...' if len(text) > 500 else ''}",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(BroadcastState.confirming, F.data == "confirm_broadcast")
async def do_broadcast(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    text = data.get("broadcast_text", "")
    photo_id = data.get("broadcast_photo")

    users = await db.get_all_users()
    sent = 0
    failed = 0

    await call.message.answer("⏳ Xabar yuborilmoqda...")

    for user in users:
        try:
            if photo_id:
                await call.bot.send_photo(
                    chat_id=user["telegram_id"],
                    photo=photo_id,
                    caption=text,
                )
            else:
                await call.bot.send_message(
                    chat_id=user["telegram_id"],
                    text=text,
                )
            sent += 1
        except Exception:
            failed += 1

    await state.clear()
    await call.message.answer(
        f"✅ <b>Xabar yuborildi!</b>\n\n"
        f"✅ Muvaffaqiyatli: <b>{sent}</b>\n"
        f"❌ Xato: <b>{failed}</b>",
        reply_markup=admin_panel_kb(),
    )
    await call.answer()


@router.callback_query(BroadcastState.confirming, F.data == "cancel_broadcast")
async def cancel_broadcast(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_kb())
    await call.answer()


# ─── STATISTICS ───────────────────────────────────────────────────────────────

@router.message(IsAdmin(), F.text == "📈 Statistika")
async def admin_statistics(message: Message):
    stats = await db.get_stats()
    competitions = await db.get_all_competitions()

    by_status = {}
    for comp in competitions:
        s = comp["status"]
        by_status[s] = by_status.get(s, 0) + 1

    text = (
        f"📈 <b>Bot Statistikasi</b>\n\n"
        f"👥 <b>Jami foydalanuvchilar:</b> {stats['total_users']}\n"
        f"📝 <b>Jami ro'yxatlar:</b> {stats['total_regs']}\n\n"
        f"🏆 <b>Musobaqalar:</b>\n"
        f"  🟢 Ro'yxat ochiq: {by_status.get('registration', 0)}\n"
        f"  🟡 Kutilmoqda: {by_status.get('upcoming', 0)}\n"
        f"  🔵 Davom etmoqda: {by_status.get('ongoing', 0)}\n"
        f"  ⚫ Tugagan: {by_status.get('finished', 0)}\n"
        f"  🔴 Bekor qilingan: {by_status.get('cancelled', 0)}\n"
        f"  📊 Jami: {stats['total_comps']}\n"
    )
    await message.answer(text)
