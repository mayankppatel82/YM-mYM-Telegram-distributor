import logging
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("ym-distributor")


def env_int(name: str, default: int = 0) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer Telegram ID") from exc


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
SOURCE_CHAT_ID = env_int("SOURCE_CHAT_ID")
DESTINATION_CHAT_ID = env_int("DESTINATION_CHAT_ID")
SWAMI_USER_ID = env_int("SWAMI_USER_ID")


async def identify(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log IDs for setup. Run /identify in each group and as Swami if needed."""
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat:
        return

    logger.info(
        "IDENTIFY chat_id=%s chat_title=%r chat_type=%s user_id=%s username=%r",
        chat.id,
        chat.title,
        chat.type,
        user.id if user else None,
        user.username if user else None,
    )
    await message.reply_text(
        "Identification recorded in the bot's hosting logs. "
        "A bot administrator can use those logs to configure the IDs."
    )


def is_audio_document(message) -> bool:
    document = message.document
    return bool(
        document
        and document.mime_type
        and document.mime_type.lower().startswith("audio/")
    )


def is_relevant_message(message) -> bool:
    """Allow standalone text, audio, voice notes and audio files sent as documents."""
    return bool(
        message.text is not None
        or message.audio
        or message.voice
        or is_audio_document(message)
    )


async def copy_swami_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat or not user:
        return

    # During initial setup, leave SWAMI_USER_ID=0. The bot will log sender IDs
    # for source-group messages so the technical owner can identify Swami without
    # asking Swami to run a special command.
    if SOURCE_CHAT_ID != 0 and chat.id == SOURCE_CHAT_ID and SWAMI_USER_ID == 0:
        logger.info(
            "SOURCE SENDER DISCOVERY chat_id=%s user_id=%s username=%r",
            chat.id, user.id, user.username,
        )
        return

    # Ignore everything except the configured source group and Swami's account.
    if SOURCE_CHAT_ID == 0 or DESTINATION_CHAT_ID == 0 or SWAMI_USER_ID == 0:
        return
    if chat.id != SOURCE_CHAT_ID or user.id != SWAMI_USER_ID:
        return
    if not is_relevant_message(message):
        return

    try:
        # copy_message preserves the original content/caption without a
        # "Forwarded from" header. Updates are processed sequentially by default.
        await context.bot.copy_message(
            chat_id=DESTINATION_CHAT_ID,
            from_chat_id=SOURCE_CHAT_ID,
            message_id=message.message_id,
        )
        logger.info(
            "Copied source_message_id=%s type=%s",
            message.message_id,
            "text" if message.text is not None else "audio",
        )
    except Exception:
        logger.exception(
            "Could not copy source message_id=%s",
            message.message_id,
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled bot error while processing update: %s", update)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Set BOT_TOKEN in the hosting service environment variables.")

    app = Application.builder().token(BOT_TOKEN).build()

    # Setup helper: run /identify in the source and destination groups.
    app.add_handler(CommandHandler("identify", identify))

    # Do not enable concurrent_updates: sequential handling helps preserve order.
    app.add_handler(MessageHandler(filters.ALL, copy_swami_message))
    app.add_error_handler(error_handler)

    logger.info("Starting YM audio dissemination bot.")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=False,
    )


if __name__ == "__main__":
    main()
