import os
import json
import asyncio
import logging
from flask import Flask, request, jsonify
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram import F
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# ========== НАСТРОЙКИ ==========
# Токен берем из переменных окружения Render (так безопаснее!)
API_TOKEN = os.environ.get("TELEGRAM_TOKEN")
if not API_TOKEN:
    raise ValueError("TELEGRAM_TOKEN не задан! Добавь переменную окружения в Render.")

FILE_NAME = 'tasks.json'
USERS_FILE = 'users_started.json'

# Создаем Flask приложение (веб-сервер)
app = Flask(__name__)

# Создаем бота и диспетчера
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# ========== ФУНКЦИИ ДЛЯ РАБОТЫ С ФАЙЛАМИ ==========
def load_tasks():
    if os.path.exists(FILE_NAME):
        with open(FILE_NAME, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_tasks(tasks):
    with open(FILE_NAME, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_users(users):
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

# ========== КНОПКИ ==========
def get_start_keyboard():
    buttons = [[KeyboardButton(text="🚀 Старт")]]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def get_main_keyboard():
    buttons = [
        [KeyboardButton(text="📋 Список задач")],
        [KeyboardButton(text="🗑️ Удалить всё")],
        [KeyboardButton(text="📖 Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# ========== КОМАНДЫ БОТА ==========
@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = str(message.from_user.id)
    users_started = load_users()
    
    if user_id in users_started:
        await message.answer(
            "📝 С возвращением! Вот твои кнопки:",
            reply_markup=get_main_keyboard()
        )
    else:
        await message.answer(
            "👋 *Добро пожаловать в бот-планировщик!*\n\n"
            "📌 *Нажми на кнопку **Старт**, чтобы начать работу*",
            parse_mode="Markdown",
            reply_markup=get_start_keyboard()
        )

@dp.message(F.text == "🚀 Старт")
async def start_button(message: types.Message):
    user_id = str(message.from_user.id)
    users_started = load_users()
    if user_id not in users_started:
        users_started.append(user_id)
        save_users(users_started)
    
    await message.answer(
        "🎉 *Отлично! Теперь бот готов к работе!*\n\n"
        "📝 *Что ты можешь делать:*\n"
        "• Просто напиши текст - я сохраню задачу\n"
        "• Нажми 📋 Список задач - покажу все задачи\n"
        "• Нажми 🗑️ Удалить всё - очищу список\n\n"
        "✨ *Попробуй прямо сейчас:*\n"
        "Напиши: Купить молоко",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

@dp.message(Command("list"))
async def show_list(message: types.Message):
    tasks = load_tasks()
    user_id = str(message.from_user.id)
    
    if user_id not in tasks or not tasks[user_id]:
        await message.answer("📭 У вас нет задач. Добавьте первую!")
        return
    
    text = "📋 *Ваши задачи:*\n\n"
    for i, task in enumerate(tasks[user_id], 1):
        text += f"{i}. {task}\n"
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("done"))
async def clear_all(message: types.Message):
    tasks = load_tasks()
    user_id = str(message.from_user.id)
    
    if user_id in tasks and tasks[user_id]:
        tasks[user_id] = []
        save_tasks(tasks)
        await message.answer("🗑️ Все задачи удалены!")
    else:
        await message.answer("📭 У вас нет задач для удаления")

@dp.message(Command("help"))
async def help_command(message: types.Message):
    await message.answer(
        "📖 *Как пользоваться ботом:*\n\n"
        "✅ *Добавить задачу* — просто напишите текст\n"
        "✅ *Список задач* — нажмите кнопку или напишите /list\n"
        "✅ *Удалить всё* — нажмите кнопку или напишите /done",
        parse_mode="Markdown"
    )

@dp.message(F.text == "📋 Список задач")
async def button_list(message: types.Message):
    await show_list(message)

@dp.message(F.text == "🗑️ Удалить всё")
async def button_done(message: types.Message):
    await clear_all(message)

@dp.message(F.text == "📖 Помощь")
async def button_help(message: types.Message):
    await help_command(message)

@dp.message(F.text)
async def add_task(message: types.Message):
    if message.text.startswith('/'):
        return
    if message.text in ["🚀 Старт", "📋 Список задач", "🗑️ Удалить всё", "📖 Помощь"]:
        return
    
    tasks = load_tasks()
    user_id = str(message.from_user.id)
    
    if user_id not in tasks:
        tasks[user_id] = []
    
    tasks[user_id].append(message.text)
    save_tasks(tasks)
    
    await message.answer(f"✅ Добавлено: {message.text}\n\nНажми 📋 Список задач, чтобы посмотреть")

# ========== ВЕБ-СЕРВЕР ДЛЯ RENDER (WEBHOOK) ==========
WEBHOOK_PATH = f"/webhook/{API_TOKEN}"

@app.route(WEBHOOK_PATH, methods=["POST"])
async def webhook():
    """Telegram будет присылать сюда обновления"""
    update_data = request.get_json()
    update = types.Update(**update_data)
    await dp.feed_update(bot, update)
    return "OK", 200

@app.route("/", methods=["GET"])
def health():
    """Проверка, что бот жив"""
    return "Bot is running", 200

# ========== ЗАПУСК ==========
if __name__ == "__main__":
    # Получаем порт от Render (или 10000 по умолчанию)
    port = int(os.environ.get("PORT", 10000))
    # Запускаем Flask сервер
    app.run(host="0.0.0.0", port=port)
