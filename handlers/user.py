import os
import logging
from copy import deepcopy
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from filters.filters import IsDelBookmarkCallbackData, IsDigitCallbackData
from keyboards.bookmarks_kb import create_bookmarks_keyboard, create_edit_keyboard, create_language_keyboard, create_start_read_book_keyboard
from keyboards.pagination_kb import create_pagination_keyboard
from lexicon.lexicon import LEXICON, LEXICON_START, LANGUAGES
from aiogram import Bot
from services.prepare_book import prepare_book


logger = logging.getLogger(__name__)

user_router = Router()


# Этот хэндлер будет срабатывать на команду "/start" -
# добавлять пользователя в базу данных, если его там еще не было
# и отправлять ему приветственное сообщение
@user_router.message(CommandStart())
async def process_start_command(message: Message, db: dict):
    await message.answer(LEXICON_START[message.text],
                         reply_markup = create_language_keyboard())
    if message.from_user.id not in db["users"]:
        db["users"][message.from_user.id] = deepcopy(db.get("user_template"))

@user_router.callback_query(F.data.in_({"ru", "ua", "en", "ro"}))
async def process_ru_callback(callback: CallbackQuery):
    language = callback.data
    logger.info(f'Выбран язык {language}')

    LEXICON.update(LANGUAGES[language])
    text =LEXICON["greetings"]
    logger.info("Лексикон загружен")
    await callback.message.edit_text(
        text=text)



# Этот хэндлер будет срабатывать на команду "/help"
# и отправлять пользователю сообщение со списком доступных команд в боте
@user_router.message(Command(commands="help"))
async def process_help_command(message: Message):
    try:
        await message.answer(LEXICON[message.text])
        logger.info('')
    except KeyError:
        logger.error('Ключ не найден')
        await message.answer('Упс! Ошибочка вышла!')



# Этот хэндлер будет срабатывать на загрузку документа
@user_router.message(F.document)
async def download_book(message: Message, bot: Bot, db: dict):

    document = message.document
    file_name = document.file_name

    file_info = await bot.get_file(document.file_id)
    file_path = f"books/{file_name}"
    logger.info(f'{file_path}')
    await bot.download_file(
        file_info.file_path,
         destination=f"books/{file_name}"
        )

    book = prepare_book(file_path)
    logger.info(f'Пользователь: {message.from_user.id}')
    logger.info(f'Пользователи в БД: {db["users"].keys()}')
    db["users"][message.from_user.id]["book"] = book
    book = db["users"][message.from_user.id]["book"]
    db["users"][message.from_user.id]["page"] = 1
    db["users"][message.from_user.id]["bookmarks"] = set()

    os.remove(file_path)
    logger.info("The book is uploaded. Total pages: %d", len(book))
    await message.answer(text=LEXICON["start_read"], reply_markup=create_start_read_book_keyboard())




@user_router.callback_query(F.data == "start_read_button")
async def process_start_read_book_command(callback: CallbackQuery, db: dict):
    db["users"][callback.from_user.id]["page"] = 1
    book = db["users"][callback.from_user.id]["book"]
    text = book[1]
    await callback.message.edit_text(
        text=text,
        reply_markup=create_pagination_keyboard(
            "backward",
            f"1/{len(book)}",
            "forward",
        ),
    )


# Этот хэндлер будет срабатывать на команду "/beginning"
# и отправлять пользователю первую страницу книги с кнопками пагинации
@user_router.message(Command(commands="beginning"))
async def process_beginning_command(message: Message, db: dict):
    if "book" not in db["users"][message.from_user.id]:
        await message.answer(text=LEXICON["no_book"])
    else:
        db["users"][message.from_user.id]["page"] = 1
        book = db["users"][message.from_user.id]["book"]
        text = book[1]
        await message.answer(
            text=text,
            reply_markup=create_pagination_keyboard(
                "backward",
                f"1/{len(book)}",
                "forward",
            ),
     )


# Этот хэндлер будет срабатывать на команду "/continue"
# и отправлять пользователю страницу книги, на которой пользователь
# остановился в процессе взаимодействия с ботом
@user_router.message(Command(commands="continue"))
async def process_continue_command(message: Message, db: dict):
    if "book" not in db["users"][message.from_user.id]:
        await message.answer(text=LEXICON["no_book"])
    else:
        book = db["users"][message.from_user.id]["book"]
        text = book[db["users"][message.from_user.id]["page"]]
        await message.answer(
            text=text,
            reply_markup=create_pagination_keyboard(
                "backward",
                f"{db['users'][message.from_user.id]['page']}/{len(book)}",
                "forward",
         ),
        )


# Этот хэндлер будет срабатывать на команду "/bookmarks"
# и отправлять пользователю список сохраненных закладок,
# если они есть или сообщение о том, что закладок нет
@user_router.message(Command(commands="bookmarks"))
async def process_bookmarks_command(message: Message, db: dict):
    if "book" not in db["users"][message.from_user.id]:
        await message.answer(text=LEXICON["no_book"])

    elif db["users"][message.from_user.id]["bookmarks"]:
        book = db["users"][message.from_user.id]["book"]
        await message.answer(
            text=LEXICON[message.text],
            reply_markup=create_bookmarks_keyboard(
                *db["users"][message.from_user.id]["bookmarks"], book=book
            ),
        )
    else:
        await message.answer(text=LEXICON["no_bookmarks"])


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки "вперёд"
# во время взаимодействия пользователя с сообщением-книгой
@user_router.callback_query(F.data == "forward")
async def process_forward_press(callback: CallbackQuery, db: dict):
    book = db["users"][callback.from_user.id]["book"]
    current_page = db["users"][callback.from_user.id]["page"]
    if current_page < len(book):
        db["users"][callback.from_user.id]["page"] += 1
        text = book[current_page + 1]
        await callback.message.edit_text(
            text=text,
            reply_markup=create_pagination_keyboard(
                "backward",
                f"{current_page + 1}/{len(book)}",
                "forward",
            ),
        )
    await callback.answer()


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки "назад"
# во время взаимодействия пользователя с сообщением-книгой
@user_router.callback_query(F.data == "backward")
async def process_backward_press(callback: CallbackQuery, db: dict):
    current_page = db["users"][callback.from_user.id]["page"]
    book = db["users"][callback.from_user.id]["book"]
    if current_page > 1:
        db["users"][callback.from_user.id]["page"] -= 1
        text = book[current_page - 1]
        await callback.message.edit_text(
            text=text,
            reply_markup=create_pagination_keyboard(
                "backward",
                f"{current_page - 1}/{len(book)}",
                "forward",
            ),
        )
    await callback.answer()


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки
# с номером текущей страницы и добавлять текущую страницу в закладки
@user_router.callback_query(
    lambda x: "/" in x.data and x.data.replace("/", "").isdigit()
)
async def process_page_press(callback: CallbackQuery, db: dict):
    db["users"][callback.from_user.id]["bookmarks"].add(
        db["users"][callback.from_user.id]["page"]
    )
    await callback.answer(LEXICON["add_bookmark"])


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки
# с закладкой из списка закладок
@user_router.callback_query(IsDigitCallbackData())
async def process_bookmark_press(callback: CallbackQuery, db: dict):
    book = db["users"][callback.from_user.id]["book"]
    text = book[int(callback.data)]
    db["users"][callback.from_user.id]["page"] = int(callback.data)
    await callback.message.edit_text(
        text=text,
        reply_markup=create_pagination_keyboard(
            "backward",
            f"{db['users'][callback.from_user.id]['page']}/{len(book)}",
            "forward",
        ),
    )


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки
# "редактировать" под списком закладок
@user_router.callback_query(F.data == "edit_bookmarks")
async def process_edit_press(callback: CallbackQuery, db: dict):
    book = db["users"][callback.from_user.id]["book"]
    await callback.message.edit_text(
        text=LEXICON[callback.data],
        reply_markup=create_edit_keyboard(
            *db["users"][callback.from_user.id]["bookmarks"], book=book
        ),
    )


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки
# "отменить" во время работы со списком закладок (просмотр и редактирование)
@user_router.callback_query(F.data == "cancel")
async def process_cancel_press(callback: CallbackQuery):
    await callback.message.edit_text(text=LEXICON["cancel_text"])


# Этот хэндлер будет срабатывать на нажатие инлайн-кнопки
# с закладкой из списка закладок к удалению
@user_router.callback_query(IsDelBookmarkCallbackData())
async def process_del_bookmark_press(callback: CallbackQuery, db: dict):
    book = db["users"][callback.from_user.id]["book"]
    db["users"][callback.from_user.id]["bookmarks"].remove(int(callback.data[:-3]))
    if db["users"][callback.from_user.id]["bookmarks"]:
        await callback.message.edit_text(
            text=LEXICON["/bookmarks"],
            reply_markup=create_edit_keyboard(
                *db["users"][callback.from_user.id]["bookmarks"], book=book
            ),
        )
    else:
        await callback.message.edit_text(text=LEXICON["no_bookmarks"])



