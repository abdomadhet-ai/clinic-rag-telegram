"""Telegram bot (long polling) that answers customer questions with the RAG agent."""

import asyncio
import logging
import traceback

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

import config
from answer import answer
from ingest import run_ingest

logging.basicConfig(level=logging.WARNING)

# In-memory chat history per chat_id (cleared on restart)
histories: dict[int, list[dict]] = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "أهلًا بيك في العيادة 👋\n"
        "اسألني عن المواعيد، الأسعار، الحجز، طرق الدفع أو العنوان.\n"
        "ولو عايز تبدأ محادثة جديدة ابعت /reset"
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    histories.pop(update.effective_chat.id, None)
    await update.message.reply_text("تمام، بدأنا من الأول ✨")


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show the sender's Telegram ID (used for ADMIN_TELEGRAM_ID)."""
    await update.message.reply_text(f"رقمك على تليجرام: {update.effective_user.id}")


async def reload(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Re-ingest the policies file. Admin only."""
    if str(update.effective_user.id) != config.ADMIN_TELEGRAM_ID:
        await update.message.reply_text("مش مسموح")
        return

    await update.message.reply_text("بحدّث السياسات... ⏳")
    try:
        count = await asyncio.to_thread(run_ingest)
        await update.message.reply_text(f"✅ تم تحديث السياسات: {count} حتة")
    except Exception:
        print("Error in /reload:")
        traceback.print_exc()
        await update.message.reply_text(config.ERROR_REPLY)


def log_turn(chat_id: int, question: str, searches: list[dict], reply: str) -> None:
    """Print the agent's decisions so thresholds can be tuned."""
    print("\n" + "=" * 50)
    print(f"Q ({chat_id}): {question}")
    if not searches:
        print("   agent answered without searching")
    for s in searches:
        print(f"   search: {s['query']}")
        for c in s["chunks"]:
            mark = "+" if c["similarity"] >= config.MIN_SIMILARITY else "-"
            preview = c["content"][:70].replace("\n", " ")
            print(f"      {mark} [{c['similarity']:.3f}] {preview}...")
    print(f"A: {reply}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    question = update.message.text

    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    history = histories.get(chat_id, [])

    try:
        # answer() is blocking, so run it in a thread to keep the bot responsive
        reply, searches = await asyncio.to_thread(answer, question, history)
    except Exception:
        print("Error while answering:")
        traceback.print_exc()
        await update.message.reply_text(config.ERROR_REPLY)
        return

    log_turn(chat_id, question, searches, reply)

    history = history + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": reply},
    ]
    histories[chat_id] = history[-config.MAX_HISTORY:]

    await update.message.reply_text(reply)


def main() -> None:
    if not config.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN is missing from .env")
        return

    # Longer timeouts so a slow connection doesn't crash the bot
    app = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .get_updates_connect_timeout(30)
        .get_updates_read_timeout(30)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("reload", reload))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot is running... (Ctrl+C to stop)")
    # Retry startup a few times if Telegram can't be reached
    app.run_polling(bootstrap_retries=5)


if __name__ == "__main__":
    main()
