import os
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ADMIN_IDS
import database as db
from scheduler import setup_scheduler

from handlers import start, competitions, registration, profile, admin

# Log papkasini aniqlash (Railway /data, local data/)
_log_dir = "/data" if os.path.exists("/data") else "data"
os.makedirs(_log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"{_log_dir}/bot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot):
    await db.init_db()
    logger.info("Database initialized.")
    setup_scheduler(bot)
    logger.info("Scheduler started.")

    # Notify admins
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text="✅ <b>Competition Pro Bot ishga tushdi!</b>\n\n"
                     "Barcha tizimlar tayyor. 🚀",
            )
        except Exception:
            pass


async def on_shutdown(bot: Bot):
    from scheduler import scheduler
    if scheduler.running:
        scheduler.shutdown()
    logger.info("Bot shutdown.")


async def main():
    if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
        logger.error("BOT_TOKEN topilmadi! .env faylini tekshiring.")
        sys.exit(1)

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Register startup/shutdown
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Include routers (order matters — admin before general)
    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(competitions.router)
    dp.include_router(registration.router)
    dp.include_router(profile.router)

    logger.info("Bot ishga tushmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
