import asyncio
import logging.config
from logger.log_config import CONFIG

logging.config.dictConfig(CONFIG)

import logging
logger = logging.getLogger(__name__)

from config.config import Config, load_config
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from handlers.user import user_router
from handlers.other import other_router
from keyboards.set_menu import set_main_menu
from database.database import init_db



# Функция конфигурирования и запуска бота
async def main():
    # ...
    # Загружаем конфиг в переменную config
    config: Config = load_config()

    # Выводим в консоль информацию о начале запуска бота
    logger.info("Starting bot")
    # Инициализируем бот и диспетчер
    bot = Bot(
        token=config.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML
    ))
    dp = Dispatcher()

    # Подготавливаем книгу
    logger.info("Preparing book")



    # Инициализируем "базу данных"
    db: dict = init_db()

    # Сохраняем готовую книгу и "базу данных" в `workflow_data`
    dp.workflow_data.update(db=db)
    # Настраиваем главное меню команд бота
    await set_main_menu(bot)

    # Регистрируем роутеры в диспетчере
    dp.include_router(user_router)
    dp.include_router(other_router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())