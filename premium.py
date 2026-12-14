import time
from datetime import datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from config import config
from db import db
from admin import admin_log

router = Router()


def expiry(user_id: int) -> float:
    row = db.execute("SELECT expires FROM subs WHERE user_id=?", (user_id,)).fetchone()
    return row[0] if row else 0


def add_days(user_id: int, days: int):
    until = max(expiry(user_id), time.time()) + days * 86400  # বাকি মেয়াদের সাথে যোগ
    db.execute("INSERT OR REPLACE INTO subs VALUES(?,?)", (user_id, until))


def is_premium(event) -> bool:  # যেকোনো হ্যান্ডলারে ফিল্টার হিসেবে ব্যবহার করুন
    return expiry(event.from_user.id) > time.time()


@router.message(Command("premium"), F.chat.type == "private")
async def status(message: Message):
    uid = message.from_user.id
    until = datetime.fromtimestamp(expiry(uid), config.tz)
    text = (f"✅ প্রিমিয়াম সক্রিয়, মেয়াদ: {until:%Y-%m-%d %H:%M}"
            if is_premium(message) else "❌ প্রিমিয়াম সক্রিয় নেই।")
    await message.answer(f"{text}\nআপনার আইডি: {uid}")


@router.message(Command("grant"), F.from_user.id == config.admin_id)
async def grant(message: Message, command: CommandObject, bot: Bot):
    try:
        uid, days = map(int, (command.args or "").split())
        if not 0 < days <= 3650:
            raise ValueError
    except ValueError:
        return await message.answer("ব্যবহার: /grant USER_ID DAYS")
    add_days(uid, days)
    await message.answer("প্রিমিয়াম চালু হয়েছে।")
    await admin_log(bot, f"⭐ {uid} পেল {days} দিনের প্রিমিয়াম")


@router.message(Command("revoke"), F.from_user.id == config.admin_id)
async def revoke(message: Message, command: CommandObject, bot: Bot):
    if not (command.args or "").isdecimal():
        return await message.answer("ব্যবহার: /revoke USER_ID")
    db.execute("DELETE FROM subs WHERE user_id=?", (int(command.args),))
    await message.answer("প্রিমিয়াম বাতিল হয়েছে।")
    await admin_log(bot, f"প্রিমিয়াম বাতিল: {command.args}")


@router.message(Command("vip"), F.chat.type == "private")
async def vip(message: Message):
    await message.answer("🎁 প্রিমিয়াম কন্টেন্ট" if is_premium(message)
                         else "এটি শুধু প্রিমিয়াম সদস্যদের জন্য।")
