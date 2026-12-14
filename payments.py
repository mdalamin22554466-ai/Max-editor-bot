"""Telegram Stars পেমেন্ট ও মেয়াদের রিমাইন্ডার।"""
import asyncio
import time

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery

from config import config
from db import db
from premium import add_days
from admin import admin_log

router = Router()
PAYLOAD = "premium"


@router.message(Command("buy"), F.chat.type == "private")
async def buy(message: Message):
    await message.answer_invoice(
        title="প্রিমিয়াম", description=f"{config.days} দিনের প্রিমিয়াম অ্যাক্সেস",
        payload=PAYLOAD, currency="XTR", provider_token="",
        prices=[LabeledPrice(label="প্রিমিয়াম", amount=config.stars)])


@router.pre_checkout_query()
async def checkout(query: PreCheckoutQuery):
    ok = (query.invoice_payload == PAYLOAD and query.currency == "XTR"
          and query.total_amount == config.stars)
    await query.answer(ok=ok, error_message=None if ok else "দাম বদলেছে, আবার /buy দিন।")


@router.message(F.successful_payment)
async def paid(message: Message, bot: Bot):
    pay, uid = message.successful_payment, message.from_user.id
    cur = db.execute("INSERT OR IGNORE INTO payments VALUES(?,?,?)",
                     (pay.telegram_payment_charge_id, uid, pay.total_amount))
    if not cur.rowcount:  # একই পেমেন্ট দুবার গণনা নয়
        return
    add_days(uid, config.days)
    await message.answer("✅ পেমেন্ট সফল, প্রিমিয়াম চালু হয়েছে।")
    await admin_log(bot, f"💰 {uid}: {pay.total_amount} Stars\n{pay.telegram_payment_charge_id}")


@router.message(Command("paysupport"))
async def support(message: Message):
    await message.answer(f"পেমেন্ট সমস্যায় অ্যাডমিনকে আপনার আইডি জানান: {message.from_user.id}")


@router.message(Command("refund"), F.from_user.id == config.admin_id)
async def refund(message: Message, command: CommandObject, bot: Bot):
    row = db.execute("SELECT user_id FROM payments WHERE charge_id=?", (command.args,)).fetchone()
    if not row:
        return await message.answer("ব্যবহার: /refund CHARGE_ID")
    await bot.refund_star_payment(row[0], command.args)
    db.execute("UPDATE subs SET expires=expires-? WHERE user_id=?", (config.days * 86400, row[0]))
    await message.answer("রিফান্ড হয়েছে।")


async def background(bot: Bot):
    while True:  # শেষ হওয়ার ৩ দিন আগে একবার মনে করিয়ে দেয়
        now = time.time()
        rows = db.execute("SELECT user_id,expires FROM subs WHERE expires BETWEEN ? AND ?",
                          (now, now + 3 * 86400)).fetchall()
        for uid, exp in rows:
            if db.execute("INSERT OR IGNORE INTO reminded VALUES(?,?)", (uid, exp)).rowcount:
                try:
                    await bot.send_message(uid, "⏰ প্রিমিয়াম ৩ দিনের মধ্যে শেষ হবে। নবায়নে /buy")
                except TelegramAPIError:
                    pass
        await asyncio.sleep(3600)
