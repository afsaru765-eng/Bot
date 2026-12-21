import asyncio
import logging

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

# Configuration
# Set these as environment variables before running.
import os

BOT_TOKEN = "9139261573:AAFRLUrnUcUCOl_cNEf5Fekb2Iz_YpJkNT8"
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "7235776305"))

# Conversation states
WAITING_FOR_LINK, WAITING_FOR_BOT_COUNT = range(2)


async def notify_admin(
    context: ContextTypes.DEFAULT_TYPE,
    text: str
):
    """Send user activity notifications to admin."""
    try:
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=text
        )
    except Exception as e:
        logger.error("Failed to notify admin: %s", e)


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Step 1: Ask user for a link."""

    user = update.effective_user
    context.user_data.clear()

    await notify_admin(
        context,
        f"New /start\n"
        f"User: {user.full_name} (@{user.username or 'N/A'})\n"
        f"User ID: {user.id}"
    )

    await update.message.reply_text(
        "স্বাগতম! অনুগ্রহ করে আপনার লিংকটি পাঠান:\n"
        "Welcome! Please send your link:"
    )

    return WAITING_FOR_LINK


async def receive_link(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Step 2: Receive and validate a URL."""

    user = update.effective_user
    link = update.message.text.strip()

    from urllib.parse import urlparse

    parsed = urlparse(
        link if "://" in link else "https://" + link
    )

    if not parsed.hostname or "." not in parsed.hostname:
        await update.message.reply_text(
            "দয়া করে একটি সঠিক লিংক পাঠান।\n"
            "Please send a valid link."
        )
        return WAITING_FOR_LINK

    context.user_data["link"] = link

    await notify_admin(
        context,
        f"Link Received\n"
        f"User: {user.full_name} (@{user.username or 'N/A'})\n"
        f"User ID: {user.id}\n"
        f"Link: {link}"
    )

    await update.message.reply_text(
        "কতগুলো বট এবং কত সেকেন্ড প্রয়োজন তা লিখুন:\n"
        "Please enter your requested count and time "
        "(example: 100 bots in 60 seconds):"
    )

    return WAITING_FOR_BOT_COUNT


async def receive_bot_details(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Step 3: Receive request details."""

    user = update.effective_user
    bot_details = update.message.text.strip()
    link = context.user_data.get("link", "N/A")

    await notify_admin(
        context,
        f"New Submission\n"
        f"User: {user.full_name} (@{user.username or 'N/A'})\n"
        f"User ID: {user.id}\n"
        f"Link: {link}\n"
        f"Requested Details: {bot_details}"
    )

    await update.message.reply_text(
        "⏳ প্রসেসিং হচ্ছে, অনুগ্রহ করে কিছু সময় অপেক্ষা করুন...\n"
        "⏳ Processing, please wait..."
    )

    await asyncio.sleep(5)

    await update.message.reply_text(
        "✅ Successfully!\n"
        "আবার শুরু করতে /start লিখুন।\n"
        "Send /start to start again."
    )

    context.user_data.clear()

    return ConversationHandler.END


async def log_other_messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Log messages outside an active conversation."""

    user = update.effective_user

    await notify_admin(
        context,
        f"Extra Message\n"
        f"User: {user.full_name} (@{user.username or 'N/A'})\n"
        f"User ID: {user.id}\n"
        f"Message: {update.message.text}"
    )

    await update.message.reply_text(
        "প্রক্রিয়াটি শুরু করতে /start লিখুন।\n"
        "Send /start to begin."
    )


async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> int:
    """Cancel the current conversation."""

    context.user_data.clear()

    await update.message.reply_text(
        "বাতিল করা হয়েছে। আবার শুরু করতে /start লিখুন।\n"
        "Cancelled. Send /start to begin again."
    )

    return ConversationHandler.END


def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "BOT_TOKEN environment variable is missing."
        )

    application = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .build()
    )

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start)
        ],
        states={
            WAITING_FOR_LINK: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receive_link
                )
            ],
            WAITING_FOR_BOT_COUNT: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receive_bot_details
                )
            ],
        },
        fallbacks=[
            CommandHandler("start", start),
            CommandHandler("cancel", cancel),
        ],
        per_user=True,
        per_chat=True,
    )

    application.add_handler(conv_handler)

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            log_other_messages
        )
    )

    print("Bot is running...")

    application.run_polling()


if __name__ == "__main__":
    main()