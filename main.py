import sqlite3
import random
import asyncio
from datetime import datetime
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ===== ТОКЕН (ЗАМЕНИ НА СВОЙ) =====
TOKEN = "8625736556:AAGN1gJp8Izwz-rD0CWBSai80PIsVobjnlk"
WEB_APP_URL = "https://balloon-memory--aaova.replit.app/"

# ===== ЦИТАТЫ =====
QUOTES = [
    "Пока мы помним — они рядом. Не в теле, но в каждом тёплом воспоминании.",
    "Любовь не умирает. Она просто меняет форму.",
    "Твой друг теперь в месте, где нет боли. А ты носишь его в сердце.",
    "Горе — это цена, которую мы платим за любовь.",
    "Каждый прожитый вместе день — это подарок, который остаётся с тобой.",
    "Неважно, сколько лет прошло. Важно, как сильно ты любил.",
    "Твоя печаль — это отражение твоей любви. Не стыдись её.",
    "Ты дал ему лучшую жизнь. Этого достаточно."
]

# ===== СООБЩЕНИЯ ПОДДЕРЖКИ =====
SUPPORT_MSGS = {
    1: "Первый день. Можешь ничего не делать. Просто выдохни.",
    7: "Неделя прошла. Вспомни, как пах твой друг.",
    14: "Две недели. Ты справляешься.",
    30: "Месяц без него. Это трудно. Но ты держишься.",
    40: "Сорок дней. Твоя любовь никуда не ушла. Она просто стала другой."
}

# ===== БАЗА ДАННЫХ =====
def init_db():
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS memories
                 (id INTEGER PRIMARY KEY, user_id INTEGER, pet_name TEXT, date TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS support
                 (id INTEGER PRIMARY KEY, user_id INTEGER, pet_name TEXT, start_date TEXT, day INTEGER)''')
    conn.commit()
    conn.close()

def add_memory(user_id, pet_name, date):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("INSERT INTO memories (user_id, pet_name, date) VALUES (?, ?, ?)", (user_id, pet_name, date))
    conn.commit()
    conn.close()

def get_memories(user_id):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT pet_name, date FROM memories WHERE user_id = ?", (user_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def start_support(user_id, pet_name):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")
    c.execute("INSERT INTO support (user_id, pet_name, start_date, day) VALUES (?, ?, ?, 1)", (user_id, pet_name, today))
    conn.commit()
    conn.close()

def get_support_status(user_id):
    conn = sqlite3.connect("bot.db")
    c = conn.cursor()
    c.execute("SELECT pet_name, day FROM support WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row

# ===== ГЛАВНОЕ МЕНЮ =====
def get_main_keyboard():
    keyboard = [
        [KeyboardButton("🎈 Отправить шар", web_app=WebAppInfo(url=WEB_APP_URL))],
        [KeyboardButton("📖 Цитата дня"), KeyboardButton("💫 Поддержка 40 дней")],
        [KeyboardButton("📅 Сохранить дату"), KeyboardButton("📋 Мои даты")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ===== КОМАНДА /start =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я бот памяти.\n\n"
        "🎈 Отправить шар — открыть страницу с шаром\n"
        "📖 Цитата дня — получить утешение\n"
        "💫 Поддержка 40 дней — ежедневные сообщения\n"
        "📅 Сохранить дату — добавить памятную дату\n"
        "📋 Мои даты — посмотреть сохранённые даты",
        reply_markup=get_main_keyboard()
    )

# ===== ОСТАЛЬНЫЕ КОМАНДЫ =====
async def quote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(random.choice(QUOTES))

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    status = get_support_status(user_id)
    if status:
        pet, day = status
        await update.message.reply_text(f"Ты уже получаешь поддержку для {pet}. День {day} из 40.")
        return
    await update.message.reply_text("Напиши имя питомца для поддержки:")
    context.user_data["waiting_support"] = True

async def save_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("waiting_support"):
        pet = update.message.text.strip()
        if pet:
            start_support(update.effective_user.id, pet)
            context.user_data.pop("waiting_support")
            await update.message.reply_text(f"Поддержка для {pet} началась! Завтра пришлю первое сообщение.\n\n{SUPPORT_MSGS[1]}")

async def save_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введи имя питомца и дату через пробел\nПример: Барсик 2024-03-27")
    context.user_data["waiting_date"] = True

async def save_date_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("waiting_date"):
        parts = update.message.text.split()
        if len(parts) >= 2:
            pet, date = parts[0], parts[1]
            try:
                datetime.strptime(date, "%Y-%m-%d")
                add_memory(update.effective_user.id, pet, date)
                context.user_data.pop("waiting_date")
                await update.message.reply_text(f"Дата {date} для {pet} сохранена. Я напомню!")
                return
            except:
                pass
        await update.message.reply_text("Неверный формат. Используй: Имя ГГГГ-ММ-ДД")

async def my_dates(update: Update, context: ContextTypes.DEFAULT_TYPE):
    memories = get_memories(update.effective_user.id)
    if not memories:
        await update.message.reply_text("У тебя нет сохранённых дат.")
        return
    text = "Твои даты:\n\n" + "\n".join([f"• {p} — {d}" for p, d in memories])
    await update.message.reply_text(text)

async def handle_webapp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Шар улетел в небо! Спасибо за воспоминание.", reply_markup=get_main_keyboard())

# ===== ОБРАБОТКА КНОПОК =====
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    
    if text == "🎈 Отправить шар":
        # Кнопка уже открывает WebApp, ничего делать не нужно
        pass
    elif text == "📖 Цитата дня":
        await quote(update, context)
    elif text == "💫 Поддержка 40 дней":
        await support(update, context)
    elif text == "📅 Сохранить дату":
        await save_date(update, context)
    elif text == "📋 Мои даты":
        await my_dates(update, context)
    elif context.user_data.get("waiting_support"):
        await save_support(update, context)
    elif context.user_data.get("waiting_date"):
        await save_date_text(update, context)
    else:
        await update.message.reply_text(
            "Используй кнопки в меню:",
            reply_markup=get_main_keyboard()
        )

# ===== ЗАПУСК =====
def main():
    init_db()
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("quote", quote))
    app.add_handler(CommandHandler("support", support))
    app.add_handler(CommandHandler("memories", my_dates))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, handle_webapp))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("✅ Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
