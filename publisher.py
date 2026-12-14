"""যেকোনো মেসেজ (ছবি, ভিডিও, ফাইল, পোল) চ্যানেলে এখনই বা পরে পোস্ট।"""
import asyncio
import logging
import time
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import config
from db import db
from admin import admin_log

router = Router()
router.message.filter(F.from_user.id == config.admin_id, F.chat.type == "private")


def keyboard(button: str):
    if not button:
        return None
    name, url = button.split(" - ", 1)
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=name.strip(), url=url.strip())]])


@router.message(Command("post"), F.reply_to_message)
async def post(message: Message, command: CommandObject, bot: Bot):
    # /post [YYYY-MM-DD HH:MM [REPEAT_MINUTES]] [| বোতাম - https://link]
    head, _, button = (command.args or "").partition("|")
    button, parts = button.strip(), head.split()
    try:
        if button and not button.partition(" - ")[2].strip().startswith("https://"):
            raise ValueError
        if not config.channel_id or len(parts) not in (0, 2, 3):
            raise ValueError
        when, every = time.time(), 0
        if parts:
            when = datetime.strptime(" ".join(parts[:2]), "%Y-%m-%d %H:%M").replace(
                tzinfo=config.tz).timestamp()
            every = int(parts[2]) if len(parts) == 3 else 0
            if when <= time.time() or every < 0:
                raise ValueError
    except ValueError:
        return await message.answer(
            "ব্যবহার: /post [2026-12-20 18:00 [1440]] [| বোতাম - https://link]\n"
            "CHANNEL_ID সেট থাকতে হবে।")
    source = message.reply_to_message.message_id
    if not parts:
        await bot.copy_message(config.channel_id, message.chat.id, source,
                               reply_markup=keyboard(button))
        return await message.answer("✅ পোস্ট হয়েছে।")
    cur = db.execute("INSERT INTO queue VALUES(NULL,?,?,?,?,?)",
                     (when, every, message.chat.id, source, button))
    await message.answer(f"শিডিউল হয়েছে, আইডি {cur.lastrowid}। মূল মেসেজটি মুছবেন না।")


@router.message(Command("queue"))
async def show_queue(message: Message):
    rows = db.execute("SELECT id,send_at,every_min FROM queue ORDER BY send_at LIMIT 20")
    await message.answer("\n".join(
        f"#{i} {datetime.fromtimestamp(t, config.tz):%m-%d %H:%M} /{e}m" for i, t, e in rows)
        or "খালি।")


@router.message(Command("cancel"))
async def cancel(message: Message, command: CommandObject):
    cur = db.execute("DELETE FROM queue WHERE id=?", (command.args,))
    await message.answer("বাতিল হয়েছে।" if cur.rowcount else "আইডি পাওয়া যায়নি।")


async def background(bot: Bot):
    while True:
        now = time.time()
        rows = db.execute("SELECT * FROM queue WHERE send_at<=?", (now,)).fetchall()
        for pid, send_at, every, chat, msg, button in rows:
            try:
                await bot.copy_message(config.channel_id, chat, msg, reply_markup=keyboard(button))
            except Exception as e:
                logging.exception("পোস্ট ব্যর্থ")
                await admin_log(bot, f"পোস্ট #{pid} ব্যর্থ, বাতিল করা হলো: {e}")
                every = 0
            if every:
                send_at += every * 60 * (int((now - send_at) // (every * 60)) + 1)
                db.execute("UPDATE queue SET send_at=? WHERE id=?", (send_at, pid))
            else:
                db.execute("DELETE FROM queue WHERE id=?", (pid,))
        await asyncio.sleep(20)
