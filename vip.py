"""VIP প্রাইভেট চ্যানেল: শুধু প্রিমিয়াম সদস্য ঢুকবে, মেয়াদ শেষে বের হবে।"""
import asyncio
import logging
import time
from datetime import timedelta

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.types import ChatJoinRequest, Message

from config import config
from db import db
from premium import expiry, is_premium

router = Router()


@router.message(Command("joinvip"), F.chat.type == "private")
async def join_vip(message: Message, bot: Bot):
    if not config.vip_id or not is_premium(message):
        return await message.answer("VIP চ্যানেল শুধু প্রিমিয়াম সদস্যদের জন্য। /buy")
    link = await bot.create_chat_invite_link(
        config.vip_id, creates_join_request=True, expire_date=timedelta(minutes=10))
    await message.answer(f"১০ মিনিটের মধ্যে যোগ দিন: {link.invite_link}")


@router.chat_join_request()
async def request(event: ChatJoinRequest):
    if event.chat.id == config.vip_id:
        if not is_premium(event):
            return await event.decline()
        db.execute("INSERT OR IGNORE INTO vip VALUES(?)", (event.from_user.id,))
        await event.approve()
    elif config.auto_approve and event.chat.id == config.channel_id:
        await event.approve()


async def background(bot: Bot):
    while True:
        for (uid,) in db.execute("SELECT user_id FROM vip").fetchall():
            if not config.vip_id or uid == config.admin_id or expiry(uid) > time.time():
                continue
            try:
                await bot.ban_chat_member(config.vip_id, uid)
                await bot.unban_chat_member(config.vip_id, uid)
                db.execute("DELETE FROM vip WHERE user_id=?", (uid,))
            except TelegramAPIError as e:
                logging.warning("VIP রিমুভ ব্যর্থ: %s", e)
        await asyncio.sleep(300)
