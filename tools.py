"""সেটআপ সহায়ক ও দৈনিক রিপোর্ট + ব্যাকআপ।"""
import asyncio
import logging
import time
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import FSInputFile, Message

from config import config
from db import DB_PATH, db

router = Router()
router.message.filter(F.from_user.id == config.admin_id)


@router.message(Command("id"))
async def chat_id(message: Message):
    # চ্যানেলের আইডি: চ্যানেলের পোস্ট বটে ফরওয়ার্ড করে তাতে রিপ্লাই দিয়ে /id
    origin = getattr(message.reply_to_message, "forward_origin", None)
    chat = getattr(origin, "chat", None) or message.chat
    await message.answer(f"{chat.title or 'আপনি'}: {chat.id}")


@router.message(Command("check"))
async def check(message: Message, bot: Bot):
    lines = []
    for name, cid in (("চ্যানেল", config.channel_id), ("VIP", config.vip_id),
                      ("লগ", config.log_channel_id)):
        if not cid:
            lines.append(f"➖ {name}: সেট করা নেই")
            continue
        try:
            me = await bot.get_chat_member(cid, bot.id)
            ok = me.status == "administrator"
            lines.append(f"{'✅' if ok else '❌'} {name}: {'অ্যাডমিন' if ok else 'অ্যাডমিন নয়'}")
        except TelegramAPIError as e:
            lines.append(f"❌ {name}: {e}")
    lines.append(f"{'✅' if config.api_key else '➖'} এআই কী")
    await message.answer("\n".join(lines))


async def background(bot: Bot):
    while True:
        now = datetime.now(config.tz)
        key = f"report:{now:%Y-%m-%d}"
        if now.hour >= config.report_hour and not db.execute(
                "SELECT 1 FROM stats WHERE name=?", (key,)).fetchone():
            try:
                active = db.execute("SELECT COUNT(*) FROM subs WHERE expires>?",
                                    (time.time(),)).fetchone()[0]
                text = f"📊 দৈনিক রিপোর্ট\nপ্রিমিয়াম: {active}"
                if config.channel_id:
                    text += f"\nসদস্য: {await bot.get_chat_member_count(config.channel_id)}"
                await bot.send_document(config.admin_id, FSInputFile(DB_PATH), caption=text)
                db.execute("INSERT INTO stats VALUES(?,1)", (key,))
            except TelegramAPIError as e:
                logging.warning("রিপোর্ট ব্যর্থ: %s", e)
        await asyncio.sleep(600)
