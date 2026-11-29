"""
gloGOLD — Telegram shop bot for Standoff 2 gold.
Python 3.10+
Install: pip install "python-telegram-bot>=21,<23"
Run: set BOT_TOKEN=YOUR_NEW_TOKEN   (Windows PowerShell: $env:BOT_TOKEN="...")
     python gloGOLD.py

Never publish your bot token. The admin contact button opens @glo_gold.
Payments and gold delivery are handled manually by the shop owner.
"""

import os
import logging
from decimal import Decimal, InvalidOperation

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_USERNAME = "glo_gold"
RATE = Decimal("0.55")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)


def money(amount: Decimal) -> str:
    return f"{amount.quantize(Decimal('0.01')):,.2f}".replace(",", " ").replace(".", ",")


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Купить голду", callback_data="buy")],
        [InlineKeyboardButton("🧮 Калькулятор", callback_data="calc")],
        [InlineKeyboardButton("👨‍💻 Связаться с администратором", url=f"https://t.me/{ADMIN_USERNAME}")],
        [InlineKeyboardButton("ℹ️ Как купить?", callback_data="howto")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("awaiting_amount", None)
    await update.message.reply_text(
        "🟡 Добро пожаловать в gloGOLD!\n"
        "Магазин голды для Standoff 2\n\n"
        f"💰 Курс: {money(RATE)} ₽ за 1 голду\n"
        "Оплата и выдача — вручную через администратора.",
        reply_markup=main_keyboard(),
    )


async def buy_menu(query) -> None:
    keyboard = [
        [InlineKeyboardButton("100 GOLD — 55 ₽", callback_data="amount:100"),
         InlineKeyboardButton("500 GOLD — 275 ₽", callback_data="amount:500")],
        [InlineKeyboardButton("1 000 GOLD — 550 ₽", callback_data="amount:1000"),
         InlineKeyboardButton("5 000 GOLD — 2 750 ₽", callback_data="amount:5000")],
        [InlineKeyboardButton("10 000 GOLD — 5 500 ₽", callback_data="amount:10000")],
        [InlineKeyboardButton("✍️ Другое количество", callback_data="custom")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu")],
    ]
    await query.edit_message_text(
        "🛒 Выбери количество голды:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def show_order(query, gold: int) -> None:
    total = Decimal(gold) * RATE
    order_text = (
        f"🧾 Заявка в gloGOLD\n"
        f"🎮 Игра: Standoff 2\n"
        f"🪙 Количество: {gold:,} GOLD\n"
        f"💰 К оплате: {money(total)} ₽\n\n"
        "Напиши администратору, отправив эти данные. "
        "Оплату и выдачу голды согласуете вручную."
    ).replace(",", " ")
    keyboard = [
        [InlineKeyboardButton("👨‍💻 Написать @glo_gold", url=f"https://t.me/{ADMIN_USERNAME}")],
        [InlineKeyboardButton("🛒 Выбрать другое количество", callback_data="buy")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu")],
    ]
    await query.edit_message_text(order_text, reply_markup=InlineKeyboardMarkup(keyboard))


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "menu":
        context.user_data.pop("awaiting_amount", None)
        await query.edit_message_text(
            "🟡 gloGOLD — магазин голды Standoff 2\n"
            f"Курс: {money(RATE)} ₽ за 1 GOLD",
            reply_markup=main_keyboard(),
        )
    elif data == "buy":
        context.user_data.pop("awaiting_amount", None)
        await buy_menu(query)
    elif data == "calc":
        context.user_data["awaiting_amount"] = True
        await query.edit_message_text(
            "🧮 Отправь количество голды числом, например 2500.\n"
            "Курс — 0,55 ₽ за 1 GOLD.\n\n"
            "Для возврата в меню отправь /start."
        )
    elif data == "custom":
        context.user_data["awaiting_amount"] = True
        await query.edit_message_text(
            "✍️ Напиши нужное количество голды числом.\n"
            "Например: 2500\n\nДля отмены отправь /start."
        )
    elif data == "howto":
        await query.edit_message_text(
            "ℹ️ Как купить голду:\n\n"
            "1. Выбери количество.\n"
            "2. Посмотри итоговую сумму.\n"
            "3. Нажми «Написать @glo_gold».\n"
            "4. Согласуй оплату с администратором.\n"
            "5. После подтверждения оплаты администратор вручную выдаст голду.\n\n"
            "⚠️ Не отправляй пароли от игрового аккаунта.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🛒 Купить голду", callback_data="buy")],
                [InlineKeyboardButton("⬅️ В меню", callback_data="menu")],
            ]),
        )
    elif data.startswith("amount:"):
        try:
            gold = int(data.split(":", 1)[1])
            await show_order(query, gold)
        except (ValueError, InvalidOperation):
            await query.edit_message_text("Не удалось обработать количество. Попробуй ещё раз: /start")


async def amount_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.user_data.get("awaiting_amount"):
        return
    raw = (update.message.text or "").replace(" ", "").replace(",", "")
    try:
        gold = int(raw)
        if gold < 1 or gold > 10_000_000:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Введи целое число от 1 до 10 000 000. Например: 2500")
        return

    context.user_data["awaiting_amount"] = False
    total = Decimal(gold) * RATE
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("👨‍💻 Написать @glo_gold", url=f"https://t.me/{ADMIN_USERNAME}")],
        [InlineKeyboardButton("🛒 Выбрать другое количество", callback_data="buy")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="menu")],
    ])
    await update.message.reply_text(
        "🧾 Расчёт gloGOLD\n"
        f"🪙 Количество: {gold:,} GOLD\n"
        f"💰 К оплате: {money(total)} ₽\n\n"
        "Чтобы оформить заказ, напиши администратору и согласуй оплату. "
        "Выдача голды выполняется вручную.".replace(",", " "),
        reply_markup=keyboard,
    )


def main() -> None:
    if not TOKEN:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Укажи новый токен через переменную окружения BOT_TOKEN."
        )
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("buy", start))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, amount_message))
    log.info("gloGOLD bot is starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
