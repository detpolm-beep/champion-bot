from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards import cancel_kb, phone_share_kb, main_menu, competition_detail_kb
from config import ADMIN_IDS
from utils.helpers import format_competition

router = Router()


class RegisterState(StatesGroup):
    waiting_full_name = State()
    waiting_phone = State()
    confirming = State()


@router.callback_query(F.data.startswith("register:"))
async def start_registration(call: CallbackQuery, state: FSMContext):
    comp_id = int(call.data.split(":")[1])
    comp = await db.get_competition(comp_id)

    if not comp:
        await call.answer("Musobaqa topilmadi!", show_alert=True)
        return

    if comp["status"] != "registration":
        await call.answer(
            "⛔ Ro'yxatdan o'tish hozircha yopiq!", show_alert=True
        )
        return

    if await db.is_registered(call.from_user.id, comp_id):
        await call.answer(
            "✅ Siz allaqachon bu musobaqaga ro'yxatdan o'tgansiz!",
            show_alert=True,
        )
        return

    # Check max participants
    if comp["max_participants"] and comp["max_participants"] > 0:
        count = await db.get_participants_count(comp_id)
        if count >= comp["max_participants"]:
            await call.answer(
                "⛔ Musobaqa to'ldi! Joylar tugagan.", show_alert=True
            )
            return

    await state.set_state(RegisterState.waiting_full_name)
    await state.update_data(comp_id=comp_id, comp_name=comp["name"])

    # Pre-fill from existing user data
    user_data = await db.get_user(call.from_user.id)
    if user_data and user_data["full_name"]:
        await state.update_data(suggested_name=user_data["full_name"])

    await call.message.answer(
        f"📝 <b>{comp['name']}</b> musobaqasiga ro'yxatdan o'tish\n\n"
        f"<b>1-qadam:</b> Ism va familiyangizni kiriting\n\n"
        f"Masalan: <i>Alisher Zokirov</i>",
        reply_markup=cancel_kb(),
    )
    await call.answer()


@router.message(RegisterState.waiting_full_name)
async def process_full_name(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        is_admin = message.from_user.id in ADMIN_IDS
        await message.answer("❌ Ro'yxatdan o'tish bekor qilindi.", reply_markup=main_menu(is_admin))
        return

    full_name = message.text.strip()
    if len(full_name) < 3 or len(full_name) > 60:
        await message.answer(
            "⚠️ Ism va familiya 3 dan 60 gacha belgidan iborat bo'lishi kerak.\n"
            "Iltimos qayta kiriting:"
        )
        return

    await state.update_data(full_name=full_name)
    await state.set_state(RegisterState.waiting_phone)

    # Check if user already has a phone
    user_data = await db.get_user(message.from_user.id)
    if user_data and user_data["phone"]:
        await state.update_data(phone=user_data["phone"])
        await state.set_state(RegisterState.confirming)
        data = await state.get_data()
        await show_confirmation(message, data)
        return

    await message.answer(
        "<b>2-qadam:</b> Telefon raqamingizni yuboring\n\n"
        "Tugma orqali avtomatik yuboring yoki qo'lda kiriting:\n"
        "<i>+998901234567</i>",
        reply_markup=phone_share_kb(),
    )


@router.message(RegisterState.waiting_phone, F.contact)
async def process_phone_contact(message: Message, state: FSMContext):
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await state.update_data(phone=phone)
    await state.set_state(RegisterState.confirming)
    data = await state.get_data()
    await show_confirmation(message, data)


@router.message(RegisterState.waiting_phone, F.text)
async def process_phone_text(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        is_admin = message.from_user.id in ADMIN_IDS
        await message.answer("❌ Bekor qilindi.", reply_markup=main_menu(is_admin))
        return

    phone = message.text.strip().replace(" ", "").replace("-", "")
    if not (phone.startswith("+") and len(phone) >= 10):
        await message.answer(
            "⚠️ Noto'g'ri format. Masalan: <code>+998901234567</code>\n"
            "Qayta kiriting yoki tugmani bosing:"
        )
        return

    await state.update_data(phone=phone)
    await state.set_state(RegisterState.confirming)
    data = await state.get_data()
    await show_confirmation(message, data)


async def show_confirmation(message: Message, data: dict):
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    comp_id = data["comp_id"]
    builder.button(text="✅ Tasdiqlash", callback_data=f"confirm_reg:{comp_id}")
    builder.button(text="❌ Bekor qilish", callback_data=f"cancel_reg:{comp_id}")
    builder.adjust(2)

    await message.answer(
        f"📋 <b>Ro'yxatdan o'tishni tasdiqlang</b>\n\n"
        f"🏆 <b>Musobaqa:</b> {data['comp_name']}\n"
        f"👤 <b>Ism Familiya:</b> {data['full_name']}\n"
        f"📱 <b>Telefon:</b> {data['phone']}\n\n"
        f"Ma'lumotlar to'g'rimi?",
        reply_markup=builder.as_markup(),
    )


@router.callback_query(RegisterState.confirming, F.data.startswith("confirm_reg:"))
async def confirm_registration(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    comp_id = data["comp_id"]

    success = await db.register_participant(
        user_id=call.from_user.id,
        comp_id=comp_id,
        full_name=data["full_name"],
        phone=data["phone"],
    )

    if success:
        # Save name and phone for future use
        await db.update_user_fullname(call.from_user.id, data["full_name"])
        await db.update_user_phone(call.from_user.id, data["phone"])

        await call.message.answer(
            f"🎉 <b>Tabriklaymiz!</b>\n\n"
            f"Siz <b>{data['comp_name']}</b> musobaqasiga muvaffaqiyatli ro'yxatdan o'tdingiz!\n\n"
            f"Musobaqa haqida eslatmalar yuboriladi. 🔔\n\n"
            f"Omad tilaymiz! 🏆",
            reply_markup=main_menu(is_admin=call.from_user.id in ADMIN_IDS),
        )
    else:
        await call.message.answer(
            "⚠️ Siz allaqachon bu musobaqaga ro'yxatdan o'tgansiz!",
            reply_markup=main_menu(is_admin=call.from_user.id in ADMIN_IDS),
        )

    await state.clear()
    await call.answer()


@router.callback_query(F.data.startswith("cancel_reg:"))
async def cancel_registration(call: CallbackQuery, state: FSMContext):
    await state.clear()
    is_admin = call.from_user.id in ADMIN_IDS
    await call.message.answer(
        "❌ Ro'yxatdan o'tish bekor qilindi.",
        reply_markup=main_menu(is_admin=is_admin),
    )
    await call.answer()
