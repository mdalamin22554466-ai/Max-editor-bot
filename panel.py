"""অ্যাডমিন প্যানেল, পরিসংখ্যান ও বাড়তি টুল (শুধু অ্যাডমিন)।"""
import asyncio
import json
import time
from datetime import timedelta
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import (CallbackQuery, ChatPermissions, FSInputFile,
                           InlineKeyboardButton, InlineKeyboardMarkup, Message)

from config import config
from db import DB_PATH, db
from faq import FAQ
from moderation import WORDS

router = Router()
router.message.filter(F.from_user.id == config.admin_id)
router.callback_query.filter(F.from_user.id == config.admin_id)
private = F.chat.type == "private"
HELP = ("/addword শব্দ · /delword শব্দ\n/addfaq শিরোনাম | কিওয়ার্ড,কিওয়ার্ড | উত্তর\n"
        "/delfaq ID\n/schedule · /posts · /unschedule\n/grant · /revoke · /refund\n"
        "রিপ্লাই দিয়ে /post · /queue · /cancel · /id · /check\n"
        "/broadcast লেখা · /backup\nগ্রুপে রিপ্লাই দিয়ে: /ban · /mute · /resetwarn")


@router.message(Command("panel"), private)
async def panel(message: Message):
    buttons = [[InlineKeyboardButton(text=t, callback_data=f"panel:{k}")] for k, t in
               (("stats", "📊 পরিসংখ্যান"), ("words", "🚫 নিষিদ্ধ শব্দ"), ("faq", "❓ FAQ"))]
    await message.answer(HELP, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.callback_query(F.data.startswith("panel:"))
async def show(query: CallbackQuery, bot: Bot):
    key = query.data.split(":")[1]
    if key == "words":
        text = ", ".join(WORDS) or "খালি"
    elif key == "faq":
        text = "\n".join(f"{k}: {v['title']}" for k, v in FAQ.items()) or "খালি"
    else:
        row = db.execute("SELECT n FROM stats WHERE name='deleted'").fetchone()
        active = db.execute("SELECT COUNT(*) FROM subs WHERE expires>?", (time.time(),)).fetchone()[0]
        text = f"ডিলিট: {row[0] if row else 0}\nপ্রিমিয়াম: {active}"
        if config.channel_id:
            text += f"\nচ্যানেল সদস্য: {await bot.get_chat_member_count(config.channel_id)}"
    await query.answer()
    await query.message.answer(text[:4000])


def save_words():
    Path("banned_words.txt").write_text("\n".join(WORDS) + "\n", "utf-8")


def save_faq():
    Path("faq.json").write_text(json.dumps(FAQ, ensure_ascii=False, indent=1), "utf-8")


@router.message(Command("addword", "delword"), private)
async def words(message: Message, command: CommandObject):
    word = (command.args or "").strip()
    if not word:
        return await message.answer("শব্দটি লিখুন।")
    if command.command == "addword" and word not in WORDS:
        WORDS.append(word)
    elif command.command == "delword" and word in WORDS:
        WORDS.remove(word)
    save_words()
    await message.answer("আপডেট হয়েছে।")


@router.message(Command("addfaq"), private)
async def add_faq(message: Message, command: CommandObject):
    parts = [p.strip() for p in (command.args or "").split("|", 2)]
    keywords = [k.strip() for k in parts[1].split(",") if k.strip()] if len(parts) == 3 else []
    if not (keywords and parts[0] and parts[2]):
        return await message.answer("ব্যবহার: /addfaq শিরোনাম | কিওয়ার্ড | উত্তর")
    FAQ[f"q{int(time.time())}"] = {"title": parts[0], "keywords": keywords, "answer": parts[2]}
    save_faq()
    await message.answer("যোগ হয়েছে।")


@router.message(Command("delfaq"), private)
async def del_faq(message: Message, command: CommandObject):
    found = FAQ.pop(command.args or "", None)
    save_faq()
    await message.answer("মুছে ফেলা হয়েছে।" if found else "আইডি পাওয়া যায়নি।")


@router.message(Command("broadcast"), private)
async def broadcast(message: Message, command: CommandObject, bot: Bot):
    if not command.args:
        return await message.answer("ব্যবহার: /broadcast লেখা")
    sent = 0  # শুধু সক্রিয় প্রিমিয়াম ইউজার
    for (uid,) in db.execute("SELECT user_id FROM subs WHERE expires>?", (time.time(),)).fetchall():
        try:
            await bot.send_message(uid, command.args)
            sent += 1
        except TelegramAPIError:
            pass
        await asyncio.sleep(0.1)  # রেট লিমিট
    await message.answer(f"{sent} জনকে পাঠানো হয়েছে।")


@router.message(Command("backup"), private)
async def backup(message: Message):
    await message.answer_document(FSInputFile(DB_PATH))


@router.message(Command("ban", "mute"), F.reply_to_message.from_user)
async def punish(message: Message, command: CommandObject, bot: Bot):
    chat, uid = message.chat.id, message.reply_to_message.from_user.id
    if command.command == "ban":
        await bot.ban_chat_member(chat, uid)
    else:
        await bot.restrict_chat_member(chat, uid, ChatPermissions(can_send_messages=False),
                                       until_date=timedelta(hours=1))
    await message.reply("সম্পন্ন।")
