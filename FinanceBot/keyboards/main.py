from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="➕ Доход"),
                KeyboardButton(text="➖ Расход"),
            ],
            [
                KeyboardButton(text="📊 Отчёт"),
                KeyboardButton(text="📜 История"),
            ],
        ],
        resize_keyboard=True,
    )