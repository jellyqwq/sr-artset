"""Telegram Bot - 接收命令返回图表"""

import os

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

from src.analyst import get_artset


async def artset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_photo(get_artset())


def main() -> None:
    load_dotenv()  # 加载 .env 文件
    token = os.environ.get("SR_BOT_TOKEN")
    if not token:
        raise RuntimeError("SR_BOT_TOKEN environment variable not set")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("artset", artset_cmd))
    app.run_polling()


if __name__ == "__main__":
    main()