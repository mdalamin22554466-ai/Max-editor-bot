import asyncio
import importlib
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, ErrorEvent

from config import config
from admin import admin_log


MODULES = (
    "moderation", "publisher", "autopost", "panel", "payments", "premium", "vip", "welcome", "tools", "faq", "ai",
)


async def start_web_server():
    # Render-এর Web Service একটি খোলা পোর্ট চায়, তাই ছোট একটি সার্ভার
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT") or 10000)).start()
    return runner


async def main():
    logging.basicConfig(level=logging.INFO)
    runner = await start_web_server()
    bot, dp = Bot(config.bot_token), Dispatcher()
    modules = [importlib.import_module(name) for name in MODULES]
    modules.sort(key=lambda m: getattr(m, "PRIORITY", 50))
    tasks = []
    for module in modules:
        dp.include_router(module.router)
        if hasattr(module, "background"):  # ঐচ্ছিক ব্যাকগ্রাউন্ড কাজ
            tasks.append(asyncio.create_task(module.background(bot)))
    @dp.errors()
    async def on_error(event: ErrorEvent):
        logging.error("হ্যান্ডলার ত্রুটি", exc_info=event.exception)
        await admin_log(bot, f"⚠️ ত্রুটি: {type(event.exception).__name__}: {event.exception}")

    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in (
        ("start", "মেনু"), ("buy", "প্রিমিয়াম কিনুন"), ("premium", "স্ট্যাটাস"),
        ("ask", "এআইকে প্রশ্ন"), ("joinvip", "VIP চ্যানেলে যোগ দিন"), ("rules", "নিয়ম"), ("paysupport", "পেমেন্ট সহায়তা"))])
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for task in tasks:
            task.cancel()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
