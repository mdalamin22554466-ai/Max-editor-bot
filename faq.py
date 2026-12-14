import json
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import config
from filters import contains_word

PRIORITY = 90  # সাধারণ টেক্সট ধরে, তাই সবার শেষে
router = Router()
FAQ = json.loads(Path("faq.json").read_text("utf-8"))


def menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=v["title"], callback_data=f"faq:{k}")]
        for k, v in FAQ.items()])


@router.message(CommandStart())
@router.message(Command("faq"))
async def show_menu(message: Message):
    await message.answer("কী জানতে চান?\n/buy · /premium · /vip · /rules · /ask", reply_markup=menu())


@router.callback_query(F.data.startswith("faq:"))
async def answer_button(query: CallbackQuery):
    item = FAQ.get(query.data.split(":", 1)[1])
    await query.answer()
    if item and query.message:
        await query.message.answer(item["answer"])


def match(message: Message):
    """মিল না পেলে False, যাতে মেসেজটি এআই মডিউলে যেতে পারে।"""
    if message.chat.type == "private" and message.chat.id == config.admin_id:
        return False
    for item in FAQ.values():
        if contains_word(message.text, item["keywords"]):
            return {"item": item}
    return False


@router.message(F.text & ~F.text.startswith("/") & ~F.is_automatic_forward, match)
async def keyword(message: Message, item: dict):
    await message.reply(item["answer"])
