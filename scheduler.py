"""
APScheduler - avtomatik eslatmalar va muddat tekshirish.
"""
import asyncio
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

import database as db
from config import TIMEZONE

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone=TIMEZONE)


async def check_and_send_notifications(bot):
    """Vaqti kelgan eslatmalarni yuboradi."""
    pending = await db.get_pending_notifications()

    for notif in pending:
        comp = await db.get_competition(notif["competition_id"])
        if not comp:
            await db.mark_notification_sent(notif["id"])
            continue

        type_messages = {
            "1_day": f"⏰ <b>Eslatma!</b>\n\nErtaga musobaqa bo'lib o'tadi:\n\n🏆 <b>{comp['name']}</b>\n📅 {comp['start_date']} — 🕐 {comp['start_time']}\n📍 {comp['location'] or 'Belgilanmagan'}\n\nTayyorgarlik ko'ring! 💪",
            "1_hour": f"🔔 <b>1 soat qoldi!</b>\n\nMusobaqa boshlanishiga 1 soat qoldi:\n\n🏆 <b>{comp['name']}</b>\n📅 {comp['start_date']} — 🕐 {comp['start_time']}\n📍 {comp['location'] or 'Belgilanmagan'}\n\nO'z vaqtida keling! 🏃",
            "start": f"🚀 <b>Musobaqa boshlandi!</b>\n\n🏆 <b>{comp['name']}</b>\n📍 {comp['location'] or 'Belgilanmagan'}\n\nOmad tilaymiz! 🥇",
        }

        message_text = type_messages.get(notif["notification_type"], "")
        if not message_text:
            await db.mark_notification_sent(notif["id"])
            continue

        # Get participants for this competition
        participants = await db.get_competition_participants(notif["competition_id"])
        sent = 0

        for p in participants:
            try:
                await bot.send_message(
                    chat_id=p["user_id"],
                    text=message_text,
                )
                sent += 1
                await asyncio.sleep(0.05)  # Avoid flood
            except Exception as e:
                logger.warning(f"Notification send failed for {p['user_id']}: {e}")

        await db.mark_notification_sent(notif["id"])
        logger.info(
            f"Notification '{notif['notification_type']}' for comp {notif['competition_id']} "
            f"sent to {sent}/{len(participants)} participants."
        )


async def check_registration_deadlines():
    """Ro'yxatdan o'tish muddati tugagan musobaqalarni yopadi."""
    from datetime import datetime
    competitions = await db.get_active_competitions()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    for comp in competitions:
        if comp["status"] == "registration" and comp["registration_deadline"]:
            if comp["registration_deadline"] <= now:
                await db.update_competition(comp["id"], {"status": "upcoming"})
                logger.info(f"Competition {comp['id']} registration closed (deadline passed)")


def setup_scheduler(bot):
    """Scheduler ni bot bilan bog'lash va ishga tushirish."""
    scheduler.add_job(
        check_and_send_notifications,
        trigger=IntervalTrigger(minutes=1),
        args=[bot],
        id="notifications",
        replace_existing=True,
    )
    scheduler.add_job(
        check_registration_deadlines,
        trigger=IntervalTrigger(minutes=5),
        id="deadlines",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started.")
