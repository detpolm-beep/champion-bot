from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from config import SPORT_TYPES, COMPETITION_STATUS


# ─── MAIN MENU ───────────────────────────────────────────────────────────────

def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="🏆 Musobaqalar"),
        KeyboardButton(text="📊 Reyting"),
    )
    builder.row(
        KeyboardButton(text="🥇 Yetakchilar"),
        KeyboardButton(text="📅 Musobaqa taqvimi"),
    )
    builder.row(
        KeyboardButton(text="🔔 Eslatmalar"),
        KeyboardButton(text="👤 Mening profilim"),
    )
    builder.row(KeyboardButton(text="📜 Natijalar tarixi"))
    if is_admin:
        builder.row(KeyboardButton(text="⚙️ Admin panel"))
    return builder.as_markup(resize_keyboard=True)


# ─── ADMIN PANEL ─────────────────────────────────────────────────────────────

def admin_panel_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="➕ Musobaqa yaratish"),
        KeyboardButton(text="📋 Barcha musobaqalar"),
    )
    builder.row(
        KeyboardButton(text="📢 Xabar yuborish"),
        KeyboardButton(text="📈 Statistika"),
    )
    builder.row(KeyboardButton(text="🏠 Asosiy menyu"))
    return builder.as_markup(resize_keyboard=True)


# ─── CANCEL / BACK ───────────────────────────────────────────────────────────

def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
    )


def back_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🔙 Orqaga")]],
        resize_keyboard=True,
    )


# ─── SPORT TYPES ─────────────────────────────────────────────────────────────

def sport_types_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, label in SPORT_TYPES.items():
        builder.button(text=label, callback_data=f"sport:{key}")
    builder.adjust(2)
    return builder.as_markup()


# ─── COMPETITION STATUS ───────────────────────────────────────────────────────

def competition_status_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, label in COMPETITION_STATUS.items():
        builder.button(text=label, callback_data=f"status:{key}")
    builder.adjust(2)
    return builder.as_markup()


# ─── COMPETITIONS LIST ────────────────────────────────────────────────────────

def competitions_list_kb(competitions, page: int = 0, prefix: str = "comp") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    per_page = 5
    start = page * per_page
    end = start + per_page
    page_comps = competitions[start:end]

    for comp in page_comps:
        status_icons = {"upcoming": "🟡", "registration": "🟢", "ongoing": "🔵",
                        "finished": "⚫", "cancelled": "🔴"}
        icon = status_icons.get(comp["status"], "🏆")
        builder.button(
            text=f"{icon} {comp['name']}",
            callback_data=f"{prefix}:{comp['id']}"
        )
        builder.adjust(1)

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"{prefix}_page:{page-1}"))
    if end < len(competitions):
        nav_row.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"{prefix}_page:{page+1}"))

    if nav_row:
        builder.row(*nav_row)

    return builder.as_markup()


# ─── COMPETITION DETAIL ───────────────────────────────────────────────────────

def competition_detail_kb(comp_id: int, is_registered: bool, status: str,
                           is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    if status == "registration" and not is_registered:
        builder.button(text="📝 Ro'yxatdan o'tish", callback_data=f"register:{comp_id}")
    elif is_registered:
        builder.button(text="✅ Ro'yxatdan o'tgansiz", callback_data="already_registered")

    builder.button(text="📊 Reyting", callback_data=f"comp_rating:{comp_id}")
    builder.button(text="🎯 Turnir jadvali", callback_data=f"bracket:{comp_id}")

    if is_admin:
        builder.row(
            InlineKeyboardButton(text="✏️ Tahrirlash", callback_data=f"admin_edit:{comp_id}"),
            InlineKeyboardButton(text="🗑️ O'chirish", callback_data=f"admin_delete:{comp_id}"),
        )
        builder.button(text="👥 Qatnashchilar", callback_data=f"admin_participants:{comp_id}")
        builder.button(text="🏅 Natija kiritish", callback_data=f"admin_result:{comp_id}")
        builder.button(text="🎯 Jadval yaratish", callback_data=f"admin_bracket:{comp_id}")

    builder.adjust(1)
    return builder.as_markup()


# ─── CONFIRMATION ─────────────────────────────────────────────────────────────

def confirm_kb(action: str, item_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha, tasdiqlash", callback_data=f"confirm_{action}:{item_id}")
    builder.button(text="❌ Yo'q, bekor qilish", callback_data=f"cancel_{action}:{item_id}")
    builder.adjust(2)
    return builder.as_markup()


# ─── PHONE SHARE ─────────────────────────────────────────────────────────────

def phone_share_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Telefon raqamimni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


# ─── ADMIN EDIT COMPETITION ───────────────────────────────────────────────────

def admin_edit_kb(comp_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    fields = [
        ("📛 Nomini o'zgartirish", "name"),
        ("🏅 Sport turini o'zgartirish", "sport_type"),
        ("📍 Manzilni o'zgartirish", "location"),
        ("📅 Sanani o'zgartirish", "start_date"),
        ("🕐 Vaqtni o'zgartirish", "start_time"),
        ("🏆 Sovrinni o'zgartirish", "prize_info"),
        ("📋 Talablarni o'zgartirish", "requirements"),
        ("⏰ Muddatni o'zgartirish", "registration_deadline"),
        ("🔄 Holatni o'zgartirish", "status"),
        ("📝 Ta'rifni o'zgartirish", "description"),
    ]
    for label, field in fields:
        builder.button(text=label, callback_data=f"edit_field:{comp_id}:{field}")
    builder.adjust(2)
    return builder.as_markup()


# ─── MATCH RESULT ─────────────────────────────────────────────────────────────

def match_winner_kb(match_id: int, p1_id: int, p1_name: str,
                    p2_id: int, p2_name: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text=f"🏆 {p1_name}",
        callback_data=f"match_win:{match_id}:{p1_id}"
    )
    builder.button(
        text=f"🏆 {p2_name}",
        callback_data=f"match_win:{match_id}:{p2_id}"
    )
    builder.adjust(1)
    return builder.as_markup()


# ─── NOTIFICATION TOGGLE ─────────────────────────────────────────────────────

def notification_toggle_kb(enabled: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if enabled:
        builder.button(text="🔕 Eslatmalarni o'chirish", callback_data="notif:off")
    else:
        builder.button(text="🔔 Eslatmalarni yoqish", callback_data="notif:on")
    return builder.as_markup()
