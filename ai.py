"""এআই উত্তর (Claude API)। গ্রুপে /ask, প্রাইভেটে সরাসরি প্রশ্ন।"""
import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from anthropic import AnthropicError, AsyncAnthropic

from config import config
from db import db
from premium import is_premium

PRIORITY = 95  # FAQ-তে মিল না পেলে
router = Router()
client = AsyncAnthropic(api_key=config.api_key) if config.api_key else None
SYSTEM = ("তুমি একটি টেলিগ্রাম কমিউনিটির সহকারী। ব্যবহারকারীর ভাষায় সংক্ষেপে উত্তর দাও। "
          "দাম বা গ্রুপের নীতি না জানলে অনুমান না করে অ্যাডমিনকে জিজ্ঞেস করতে বলো।")


def use_quota(message: Message) -> bool:
    uid, day = message.from_user.id, f"{datetime.now(config.tz):%Y-%m-%d}"
    limit = config.ai_limit * (5 if is_premium(message) else 1)
    row = db.execute("SELECT n FROM ai_usage WHERE user_id=? AND day=?", (uid, day)).fetchone()
    if row and row[0] >= limit:
        return False
    db.execute("INSERT INTO ai_usage VALUES(?,?,1) ON CONFLICT(user_id,day) DO UPDATE SET n=n+1",
               (uid, day))
    return True


async def reply_ai(message: Message, question: str):
    if not client:
        return await message.reply("এআই এখনো চালু করা হয়নি।")
    if not use_quota(message):
        return await message.reply("আজকের প্রশ্নের সীমা শেষ।")
    try:
        res = await client.messages.create(
            model=config.ai_model, max_tokens=1000, system=SYSTEM,
            messages=[{"role": "user", "content": question[:2000]}])
        answer = "".join(b.text for b in res.content if b.type == "text")
    except AnthropicError:
        logging.exception("এআই ত্রুটি")
        answer = ""
    await message.reply(answer[:4000] or "এখন উত্তর দেওয়া যাচ্ছে না।")


@router.message(Command("ask"))
async def ask(message: Message, command: CommandObject):
    if not command.args:
        return await message.reply("ব্যবহার: /ask আপনার প্রশ্ন")
    await reply_ai(message, command.args)


@router.message(F.chat.type == "private", F.from_user.id != config.admin_id, F.text, ~F.text.startswith("/"))
async def chat(message: Message):
    await reply_ai(message, message.text)
