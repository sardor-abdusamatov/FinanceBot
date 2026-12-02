import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from database.db import Database
from handlers import finance


async def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO)

    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не задан BOT_TOKEN в файле .env")

    db_path = os.getenv("DB_PATH", "spendify.db")
    db = Database(db_path=db_path)

    bot = Bot(token=token)
    dp = Dispatcher()
    dp["db"] = db
    dp.include_router(finance.router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())