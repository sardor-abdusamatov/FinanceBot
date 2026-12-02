from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from database.db import Database
from keyboards.main import get_main_menu_keyboard

router = Router()
pending_action: dict[int, str] = {}


def _format_sum(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


def _parse_amount(text: str | None) -> int | None:
    if not text:
        return None
    cleaned = text.strip().replace(" ", "").replace(",", ".")
    try:
        value = float(cleaned)
    except ValueError:
        return None
    if value <= 0 or not value.is_integer():
        return None
    return int(value)


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    if message.from_user:
        pending_action.pop(message.from_user.id, None)
        db.ensure_user(message.from_user.id, message.from_user.username)
    await message.answer(
        "Добро пожаловать в <b>Spendify</b>! Выберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "➕ Доход")
async def on_add_income(message: Message) -> None:
    if message.from_user:
        pending_action[message.from_user.id] = "income"
    await message.answer(
        "Введите сумму дохода (например, <code>500000</code>):",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "➖ Расход")
async def on_add_expense(message: Message) -> None:
    if message.from_user:
        pending_action[message.from_user.id] = "expense"
    await message.answer(
        "Введите сумму расхода (например, <code>100000</code>):",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "📊 Отчёт")
async def on_report(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    pending_action.pop(message.from_user.id, None)
    summary = db.get_summary(message.from_user.id, message.from_user.username)
    text = (
        "<b>Финансовый отчёт</b>\n\n"
        f"Доходы: <b>{_format_sum(summary['income'])}</b> сум\n"
        f"Расходы: <b>{_format_sum(summary['expense'])}</b> сум\n"
        f"Баланс: <b>{_format_sum(summary['balance'])}</b> сум"
    )
    await message.answer(
        text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "📜 История")
async def on_history(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    pending_action.pop(message.from_user.id, None)
    items = db.get_history(
        message.from_user.id, message.from_user.username, limit=10
    )
    if not items:
        text = "История операций пока пуста."
    else:
        lines = ["<b>Последние операции</b>\n"]
        for item in items:
            sign = "+" if item["type"] == "income" else "-"
            label = "Доход" if item["type"] == "income" else "Расход"
            lines.append(
                f"{sign}{_format_sum(item['amount'])} сум — {label} <i>({item['created_at']})</i>"
            )
        text = "\n".join(lines)
    await message.answer(
        text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message()
async def handle_text_input(message: Message, db: Database) -> None:
    user_id = message.from_user.id if message.from_user else None
    username = message.from_user.username if message.from_user else None
    action = pending_action.get(user_id) if user_id is not None else None

    if action not in {"income", "expense"}:
        await message.answer(
            "Используй кнопки меню.",
            reply_markup=get_main_menu_keyboard(),
        )
        return

    amount = _parse_amount(message.text)
    if amount is None:
        await message.answer(
            "Введите корректное положительное число, например: <code>500000</code>",
            parse_mode="HTML",
        )
        return

    assert user_id is not None
    db.add_transaction(user_id, username, amount, action)
    pending_action.pop(user_id, None)

    if action == "income":
        reply_text = f"Доход <b>+{_format_sum(amount)}</b> сум добавлен."
    else:
        reply_text = f"Расход <b>-{_format_sum(amount)}</b> сум добавлен."

    await message.answer(
        reply_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )