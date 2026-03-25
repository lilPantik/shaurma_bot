import asyncio
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = "8784677373:AAHo505OjqLnNeK3kEOZJQ0SL6Sblh167-U"
ADMIN_ID = 5656219569

ADDRESS = "ул. Ленина, 15"
WORK_HOURS = "10:00 – 23:00"
PHONE = "+7 (999) 123-45-67"

carts = {}
user_state = {}

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ========== МЕНЮ ==========
MENU = {
    "🥙 Шаурма": {
        "Куриная классическая": 200,
        "Говяжья": 250,
        "С сыром": 280,
        "Острая": 270
    },
    "🍔 Бургеры": {
        "Гамбургер": 150,
        "Чизбургер": 180,
        "Двойной": 250
    },
    "🥤 Напитки": {
        "Кола 0.5": 100,
        "Спрайт 0.5": 100,
        "Морс": 80,
        "Чай": 50
    },
    "🌶 Соусы": {
        "Чесночный": 30,
        "Острый": 30,
        "Сырный": 40,
        "Барбекю": 40
    }
}

# ========== КЛАВИАТУРЫ ==========
def welcome_keyboard():
    """Главная клавиатура с кнопками Меню и Корзина"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🍽 Меню", callback_data="menu"),
            InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")
        ]
    ])

def category_keyboard():
    """Кнопки категорий"""
    buttons = []
    for cat in MENU.keys():
        buttons.append([InlineKeyboardButton(text=cat, callback_data=f"cat_{cat}")])
    buttons.append([InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def items_keyboard(category):
    """Кнопки товаров в категории"""
    buttons = []
    for name, price in MENU[category].items():
        buttons.append([InlineKeyboardButton(text=f"{name} — {price}₽", callback_data=f"add_{category}_{name}")])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_categories")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cart_keyboard():
    """Клавиатура для корзины"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")],
        [
            InlineKeyboardButton(text="🍽 Продолжить заказ", callback_data="menu"),
            InlineKeyboardButton(text="🗑 Очистить корзину", callback_data="clear_cart")
        ]
    ])

# ========== КОМАНДА /start ==========
@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = message.from_user.id
    carts[user_id] = []
    await message.answer(
        f"🌯 *Добро пожаловать в ZKM!*\n\n"
        f"▫️ *Адрес:* {ADDRESS}\n"
        f"▫️ *Режим работы:* {WORK_HOURS}\n"
        f"▫️ *Телефон:* {PHONE}\n\n"
        f"✨ Сделайте заказ — и он будет ждать вас к вашему приходу.\n"
        f"👇 Нажмите «Меню», чтобы выбрать блюда.",
        parse_mode="Markdown",
        reply_markup=welcome_keyboard()
    )

# ========== МЕНЮ ==========
@dp.callback_query(lambda c: c.data == "menu")
async def show_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "🍽 *Наше меню*\n\n"
        "Выберите категорию, чтобы увидеть блюда:",
        parse_mode="Markdown",
        reply_markup=category_keyboard()
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "back_to_categories")
async def back_to_categories(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "🍽 *Наше меню*\n\n"
        "Выберите категорию:",
        parse_mode="Markdown",
        reply_markup=category_keyboard()
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("cat_"))
async def show_items(callback: types.CallbackQuery):
    category = callback.data.split("_", 1)[1]
    await callback.message.edit_text(
        f"📋 *{category}*\n\n"
        f"Выберите блюдо:",
        parse_mode="Markdown",
        reply_markup=items_keyboard(category)
    )
    await callback.answer()

# ========== ДОБАВЛЕНИЕ В КОРЗИНУ ==========
@dp.callback_query(lambda c: c.data.startswith("add_"))
async def add_to_cart(callback: types.CallbackQuery):
    _, category, name = callback.data.split("_", 2)
    price = MENU[category][name]
    user_id = callback.from_user.id
    if user_id not in carts:
        carts[user_id] = []
    carts[user_id].append({"name": name, "price": price, "category": category})
    
    await callback.answer(
        f"✅ {name} добавлена в корзину!\n"
        f"💰 {price}₽",
        show_alert=False
    )

# ========== КОРЗИНА ==========
@dp.callback_query(lambda c: c.data == "cart")
async def show_cart(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    cart = carts.get(user_id, [])
    if not cart:
        await callback.answer("🛒 Ваша корзина пуста. Добавьте блюда через меню.", show_alert=True)
        return
    
    total = sum(item["price"] for item in cart)
    text = "🛒 *Ваш заказ*\n\n"
    for i, item in enumerate(cart, 1):
        text += f"{i}. {item['name']} — {item['price']}₽\n"
    text += f"\n💰 *Итого:* {total}₽\n\n"
    text += "Вы можете продолжить заказ или оформить его."
    
    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=cart_keyboard()
    )
    await callback.answer()

# ========== ОФОРМЛЕНИЕ ==========
@dp.callback_query(lambda c: c.data == "checkout")
async def ask_phone(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    cart = carts.get(user_id, [])
    if not cart:
        await callback.answer("Корзина пуста!", show_alert=True)
        return
    user_state[user_id] = {"step": "await_phone"}
    await callback.message.edit_text(
        "📞 *Для оформления заказа*\n\n"
        "Пожалуйста, укажите номер телефона, чтобы мы могли связаться, если возникнут вопросы:\n\n"
        "Пример: +7 999 123-45-67",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(lambda msg: user_state.get(msg.from_user.id, {}).get("step") == "await_phone")
async def get_phone(message: types.Message):
    user_id = message.from_user.id
    phone = message.text.strip()
    cart = carts.get(user_id, [])
    total = sum(item["price"] for item in cart)
    order_number = datetime.now().strftime("%Y%m%d%H%M%S")
    
    items_text = "\n".join([f"{item['name']} — {item['price']}₽" for item in cart])
    admin_text = (
        f"🆕 *НОВЫЙ ЗАКАЗ #{order_number}*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 {message.from_user.full_name}\n"
        f"🆔 @{message.from_user.username}\n"
        f"📞 {phone}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📋 *Состав:*\n{items_text}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💰 *Итого:* {total}₽\n"
        f"🕒 {datetime.now().strftime('%H:%M %d.%m.%Y')}"
    )
    await bot.send_message(ADMIN_ID, admin_text, parse_mode="Markdown")
    
    await message.answer(
        f"✅ *Заказ #{order_number} принят!*\n\n"
        f"▫️ *Адрес:* {ADDRESS}\n"
        f"▫️ *Режим работы:* {WORK_HOURS}\n"
        f"▫️ *Телефон:* {PHONE}\n\n"
        f"✨ Ваш заказ начнут готовить. Он будет ждать вас к вашему приходу.\n\n"
        f"Спасибо, что выбрали ZKM! 🥙",
        parse_mode="Markdown",
        reply_markup=welcome_keyboard()
    )
    
    carts[user_id] = []
    user_state[user_id] = {}

@dp.callback_query(lambda c: c.data == "clear_cart")
async def clear_cart(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    carts[user_id] = []
    await callback.message.edit_text(
        "🗑 *Корзина очищена*\n\n"
        "Вы можете начать новый заказ в меню.",
        parse_mode="Markdown",
        reply_markup=welcome_keyboard()
    )
    await callback.answer()

# ========== ЗАПУСК ==========
async def main():
    print("🌯 ZKM Bot запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())