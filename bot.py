import os
import asyncio
import anthropic
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from database import Database

# ── Конфиг ──────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MANAGER_CHAT_ID = os.getenv("MANAGER_CHAT_ID")  # твой Telegram ID для уведомлений

db = Database()
claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ── System prompt ────────────────────────────────────────────────────────────
def build_system_prompt():
    products = db.get_all_products()

    products_text = ""
    for p in products:
        products_text += f"""
Товар: {p['name']}
Категория: {p['category']}
Цена: {p['price']} ₽
В наличии: {"Да" if p['in_stock'] else "Нет"}
Характеристики: {p['specs']}
Описание: {p['description']}
---"""

    return f"""Ты — AI-консультант интернет-магазина DNS. Твоя задача — помогать покупателям выбрать технику и ответить на вопросы о товарах.

КАТАЛОГ ТОВАРОВ:
{products_text}

ПРАВИЛА:
1. Отвечай только по товарам из каталога выше. Если товара нет — скажи честно.
2. Помогай с выбором: задавай уточняющие вопросы (бюджет, для чего нужно, предпочтения).
3. Сравнивай товары если клиент просит.
4. Будь дружелюбным, конкретным и полезным. Не лей воду.
5. Если клиент явно готов купить или хочет оформить заказ — добавь в конце ответа: [READY_TO_BUY]
6. Отвечай на русском языке.

Ты представляешь DNS — крупнейший магазин электроники в России."""


# ── Handlers ─────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.ensure_user(user.id, user.first_name, user.username)

    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n\n"
        "Я AI-консультант магазина DNS. Помогу выбрать технику, расскажу о характеристиках и ценах.\n\n"
        "Что вас интересует? 📱💻🖥️"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text

    # Сохраняем пользователя если новый
    db.ensure_user(user.id, user.first_name, user.username)

    # Показываем что печатаем
    await context.bot.send_chat_action(update.effective_chat.id, "typing")

    # Берём историю диалога (последние 20 сообщений)
    history = db.get_history(user.id, limit=20)

    # Сохраняем сообщение пользователя
    db.save_message(user.id, "user", text)

    try:
        # Запрос к Claude
        response = claude.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=build_system_prompt(),
            messages=history + [{"role": "user", "content": text}]
        )

        reply = response.content[0].text

        # Проверяем триггер готовности к покупке
        ready_to_buy = "[READY_TO_BUY]" in reply
        clean_reply = reply.replace("[READY_TO_BUY]", "").strip()

        # Сохраняем ответ бота
        db.save_message(user.id, "assistant", clean_reply)

        # Отправляем клиенту
        await update.message.reply_text(clean_reply)

        # Уведомляем менеджера если клиент готов купить
        if ready_to_buy and MANAGER_CHAT_ID:
            await notify_manager(context, user, history, text)

    except Exception as e:
        await update.message.reply_text(
            "Извините, произошла ошибка. Попробуйте ещё раз или напишите позже."
        )
        print(f"Error: {e}")


async def notify_manager(context, user, history, last_message):
    """Уведомляет менеджера когда клиент готов к покупке"""
    username = f"@{user.username}" if user.username else f"ID: {user.id}"

    # Берём последние 3 сообщения для контекста
    recent = history[-3:] if len(history) >= 3 else history
    context_text = "\n".join([
        f"{'Клиент' if m['role'] == 'user' else 'Бот'}: {m['content'][:100]}..."
        for m in recent
    ])

    message = (
        f"🔥 Горячий лид!\n\n"
        f"👤 Клиент: {user.first_name} {username}\n"
        f"💬 Последнее сообщение: {last_message}\n\n"
        f"📝 Контекст диалога:\n{context_text}\n\n"
        f"➡️ Клиент готов к покупке!"
    )

    await context.bot.send_message(chat_id=MANAGER_CHAT_ID, text=message)


async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает историю диалога"""
    user = update.effective_user
    history = db.get_history(user.id, limit=10)

    if not history:
        await update.message.reply_text("История диалога пуста.")
        return

    text = "📋 Последние сообщения:\n\n"
    for msg in history[-6:]:
        role = "Вы" if msg["role"] == "user" else "Бот"
        text += f"{role}: {msg['content'][:80]}...\n\n"

    await update.message.reply_text(text)


async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Очищает историю диалога"""
    user = update.effective_user
    db.clear_history(user.id)
    await update.message.reply_text("🗑️ История диалога очищена. Начнём с чистого листа!")


# ── Запуск ───────────────────────────────────────────────────────────────────
def main():
    db.init_db()
    db.seed_products()  # заполняем тестовыми товарами DNS

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("history", history_command))
    app.add_handler(CommandHandler("clear", clear_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ DNS AI-бот запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
