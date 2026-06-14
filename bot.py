"""
Telegram Bot — Умный помощник
Факты, рецепты, шутки + калькулятор, игра, FSM
"""

import logging
import random
import re
import asyncio

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

from config import BOT_TOKEN
from logger import log_action

# ──────────────────────────────────────────────
# Инициализация
# ──────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ──────────────────────────────────────────────
# FSM состояния
# ──────────────────────────────────────────────
class UserStates(StatesGroup):
    waiting_for_number = State()
    waiting_for_calc   = State()
    guessing_number    = State()


# ──────────────────────────────────────────────
# Память пользователя
# ──────────────────────────────────────────────
user_memory: dict[int, dict] = {}

def get_user(uid: int) -> dict:
    if uid not in user_memory:
        user_memory[uid] = {"name": None}
    return user_memory[uid]


# ──────────────────────────────────────────────
# Клавиатура
# ──────────────────────────────────────────────
def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💡 Факт"),    KeyboardButton(text="🍽 Рецепт")],
            [KeyboardButton(text="😂 Шутка"),   KeyboardButton(text="🎲 Случайное число")],
            [KeyboardButton(text="🔢 Калькулятор"), KeyboardButton(text="🎮 Угадай число")],
        ],
        resize_keyboard=True
    )

def inline_about() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Помощь", callback_data="show_help")],
    ])


# ──────────────────────────────────────────────
# ДАННЫЕ — факты, рецепты, шутки
# ──────────────────────────────────────────────
FACTS = [
    "🐙 У осьминога три сердца и синяя кровь.",
    "🍯 Мёд не портится — в египетских пирамидах нашли мёд возрастом 3000 лет.",
    "⚡ Молния бьёт в Землю около 100 раз каждую секунду.",
    "🐘 Слоны — единственные животные, которые не умеют прыгать.",
    "🌊 Более 80% мирового океана до сих пор не исследовано.",
    "🦋 Бабочки ощущают вкус ногами.",
    "🧠 Мозг человека потребляет около 20% всей энергии тела.",
    "🌍 Земля вращается со скоростью ~1670 км/ч на экваторе.",
    "🐬 Дельфины спят с одним открытым глазом.",
    "🍫 Шоколад был валютой у ацтеков.",
    "🦈 У акулы нет костей — только хрящи.",
    "🐌 Улитка может спать до 3 лет подряд.",
    "🌙 На Луне нет ветра, поэтому следы астронавтов 1969 года до сих пор там.",
    "🐧 Пингвины моногамны — они выбирают пару на всю жизнь.",
    "🍌 Бананы радиоактивны — содержат калий-40, но в безопасном количестве.",
    "🕷 Пауки не могут летать, но их паутина поднимает их в воздух током.",
    "🐊 Крокодилы не могут высунуть язык.",
    "🌵 Кактус может хранить до 3000 литров воды.",
    "🦜 Попугаи могут жить дольше 80 лет.",
    "❄️ Снежинки имеют 6 сторон, но две одинаковых не существует.",
]

RECIPES = [
    {
        "name": "🥗 Греческий салат",
        "ingredients": "огурцы, помидоры, оливки, сыр фета, красный лук, оливковое масло, орегано",
        "steps": (
            "1. Нарежь огурцы, помидоры и лук крупными кусками.\n"
            "2. Добавь оливки и кубики феты.\n"
            "3. Полей оливковым маслом, посыпь орегано. Готово!"
        ),
        "time": "10 минут"
    },
    {
        "name": "🍳 Яичница с беконом",
        "ingredients": "яйца — 3 шт., бекон — 100 г, соль, перец, зелень",
        "steps": (
            "1. Обжарь бекон на сухой сковороде 3 минуты.\n"
            "2. Вбей яйца рядом с беконом, не перемешивай.\n"
            "3. Посоли, накрой крышкой на 2 минуты. Подавай с зеленью."
        ),
        "time": "10 минут"
    },
    {
        "name": "🍝 Паста с чесноком и маслом",
        "ingredients": "спагетти — 200 г, чеснок — 4 зуб., оливковое масло — 4 ст.л., перец чили, петрушка, пармезан",
        "steps": (
            "1. Отвари спагетти до аль денте (по инструкции на пачке).\n"
            "2. Обжарь нарезанный чеснок и щепотку чили в масле 2 минуты.\n"
            "3. Смешай пасту с маслом, посыпь петрушкой и тёртым пармезаном."
        ),
        "time": "20 минут"
    },
    {
        "name": "🥘 Плов в казане",
        "ingredients": "рис — 300 г, баранина — 500 г, морковь — 2 шт., лук — 2 шт., масло, зира, чеснок — 1 головка",
        "steps": (
            "1. Обжарь мясо в раскалённом масле до корочки.\n"
            "2. Добавь лук и морковь соломкой, жарь 10 минут.\n"
            "3. Засыпь рис, воткни чеснок целиком, добавь зиру.\n"
            "4. Залей водой на 1 см выше риса, туши под крышкой 25 минут."
        ),
        "time": "1 час 20 минут"
    },
    {
        "name": "🍵 Зелёный смузи",
        "ingredients": "шпинат — 2 горсти, банан — 1 шт., яблоко — 1 шт., имбирь — 1 см, молоко или вода — 200 мл",
        "steps": (
            "1. Промой шпинат, очисти банан и яблоко.\n"
            "2. Сложи всё в блендер, добавь жидкость и имбирь.\n"
            "3. Взбей до однородности. Пей сразу — свежий вкуснее!"
        ),
        "time": "5 минут"
    },
    {
        "name": "🫕 Борщ классический",
        "ingredients": "свёкла — 2 шт., капуста — 300 г, картофель — 3 шт., морковь, лук, томатная паста, говядина — 400 г",
        "steps": (
            "1. Свари говяжий бульон (1–1.5 часа).\n"
            "2. Обжарь свёклу, морковь и лук с томатной пастой 10 минут.\n"
            "3. В бульон добавь картофель, через 10 мин — капусту и зажарку.\n"
            "4. Вари ещё 15 минут. Подавай со сметаной."
        ),
        "time": "2 часа"
    },
    {
        "name": "🧆 Фалафель",
        "ingredients": "нут варёный — 400 г, лук — 1 шт., чеснок — 3 зуб., петрушка, зира, кориандр, соль, масло для жарки",
        "steps": (
            "1. Измельчи нут, лук, чеснок и петрушку в блендере до грубой крошки.\n"
            "2. Добавь специи и соль, перемешай.\n"
            "3. Сформируй шарики и обжарь на масле по 3 минуты с каждой стороны."
        ),
        "time": "30 минут"
    },
    {
        "name": "🍲 Тыквенный суп-пюре",
        "ingredients": "тыква — 500 г, картофель — 2 шт., лук — 1 шт., сливки — 100 мл, чеснок, имбирь, соль, масло",
        "steps": (
            "1. Обжарь лук и чеснок на масле 5 минут.\n"
            "2. Добавь нарезанную тыкву, картофель и имбирь. Залей водой.\n"
            "3. Вари 20 минут, затем пробей блендером.\n"
            "4. Влей сливки, посоли и подавай с семечками."
        ),
        "time": "35 минут"
    },
]

JOKES = [
    "— Доктор, у меня проблемы с памятью!\n— И давно?\n— Что давно?",
    "Программист идёт в магазин. Жена просит: «Купи батон хлеба. Если будут яйца — возьми десяток».\nОн вернулся с 10 батонами хлеба. Яйца были.",
    "— Алло, это скорая?\n— Да.\n— Приезжайте быстрее, мой муж проглотил ручку!\n— Едем! Что делаете пока?\n— Пишу карандашом.",
    "Почему учёные не доверяют атомам?\nПотому что они всё время что-то выдумывают.",
    "WiFi дома пропал. Пришлось разговаривать с семьёй. Оказывается, хорошие люди.",
    "— Сколько программистов нужно, чтобы вкрутить лампочку?\n— Ни одного. Это проблема железа.",
    "Кот ночью смотрит на меня и думает:\n«Ещё одна ночь, и я стал бы хозяином».",
    "— Папа, почему солнце встаёт на востоке?\n— Не знаю, сынок.\n— А почему заходит на западе?\n— Не знаю.\n— Ты вообще не знаешь ничего?\n— Но ты же не стесняешься спрашивать!",
    "Купил книгу «Как перестать беспокоиться». Потерял её — теперь беспокоюсь.",
    "— Вы занимаетесь спортом?\n— Да, я хожу в магазин пешком.\n— Это далеко?\n— Метров 200.\n— Каждый день?\n— Нет, только когда есть деньги.",
    "Встретил знакомого. Он говорит: «Я похудел на 10 кг!»\nЯ: «Поздравляю! Как?\n«Развёлся».",
    "— Мама, я влюбился!\n— В кого?\n— В соседку Машу.\n— Но она же старше тебя на 10 лет!\n— Ну и что! Ты же папу на 10 лет старше любишь!",
]


# ──────────────────────────────────────────────
# ЧАСТЬ 1 — базовые команды
# ──────────────────────────────────────────────
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user = get_user(message.from_user.id)
    user["name"] = message.from_user.first_name
    log_action(message.from_user.id, "/start")
    await message.answer(
        f"👋 Привет, <b>{user['name']}</b>!\n\n"
        "Я умею:\n"
        "💡 Рассказывать интересные факты\n"
        "🍽 Давать рецепты блюд\n"
        "😂 Рассказывать шутки\n"
        "🔢 Считать примеры\n"
        "🎮 Играть в «Угадай число»\n\n"
        "Нажми кнопку ниже или напиши /help",
        parse_mode="HTML",
        reply_markup=main_keyboard()
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    log_action(message.from_user.id, "/help")
    await message.answer(
        "📖 <b>Команды бота:</b>\n\n"
        "/start — приветствие\n"
        "/help — эта справка\n"
        "/about — о боте\n"
        "/fact — интересный факт\n"
        "/recipe — случайный рецепт\n"
        "/joke — шутка\n"
        "/number — анализ числа\n"
        "/calc — калькулятор\n"
        "/random — случайное число\n"
        "/game — игра «Угадай число»\n\n"
        "Или просто нажми кнопку! 👇",
        parse_mode="HTML"
    )

@dp.message(Command("about"))
async def cmd_about(message: types.Message):
    log_action(message.from_user.id, "/about")
    await message.answer(
        "🤖 <b>О боте</b>\n\n"
        "Версия: 1.0\n"
        "Язык: Python + aiogram 3\n"
        "Функции: факты, рецепты, шутки, калькулятор, игра\n\n"
        "Создан как учебный проект 🎓",
        parse_mode="HTML",
        reply_markup=inline_about()
    )

@dp.callback_query(F.data == "show_help")
async def cb_help(callback: types.CallbackQuery):
    await callback.answer()
    await cmd_help(callback.message)


# ──────────────────────────────────────────────
# ЧАСТЬ 3 — факт, рецепт, шутка
# ──────────────────────────────────────────────
@dp.message(Command("fact"))
@dp.message(F.text == "💡 Факт")
async def cmd_fact(message: types.Message):
    log_action(message.from_user.id, "/fact")
    await message.answer(random.choice(FACTS))

@dp.message(Command("recipe"))
@dp.message(F.text == "🍽 Рецепт")
async def cmd_recipe(message: types.Message):
    log_action(message.from_user.id, "/recipe")
    r = random.choice(RECIPES)
    await message.answer(
        f"<b>{r['name']}</b>  ⏱ {r['time']}\n\n"
        f"🛒 <b>Ингредиенты:</b>\n{r['ingredients']}\n\n"
        f"📝 <b>Приготовление:</b>\n{r['steps']}",
        parse_mode="HTML"
    )

@dp.message(Command("joke"))
@dp.message(F.text == "😂 Шутка")
async def cmd_joke(message: types.Message):
    log_action(message.from_user.id, "/joke")
    await message.answer("😂 " + random.choice(JOKES))


# ──────────────────────────────────────────────
# ЧАСТЬ 2 — числа, калькулятор, игра
# ──────────────────────────────────────────────
@dp.message(Command("number"))
async def cmd_number(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.waiting_for_number)
    await message.answer("🔢 Введите целое число:")

@dp.message(UserStates.waiting_for_number)
async def process_number(message: types.Message, state: FSMContext):
    await state.clear()
    try:
        n = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Это не число. Попробуй ещё раз: /number")
        return
    parity = "чётное" if n % 2 == 0 else "нечётное"
    sign   = "положительное" if n > 0 else ("отрицательное" if n < 0 else "ноль")
    log_action(message.from_user.id, f"number:{n}")
    await message.answer(
        f"Число <b>{n}</b>:\n• {parity}\n• {sign}",
        parse_mode="HTML"
    )

@dp.message(Command("calc"))
@dp.message(F.text == "🔢 Калькулятор")
async def cmd_calc(message: types.Message, state: FSMContext):
    await state.set_state(UserStates.waiting_for_calc)
    await message.answer("🧮 Введите пример:\n<code>2 + 3 * 4</code>  или  <code>100 / 5 - 8</code>", parse_mode="HTML")

@dp.message(UserStates.waiting_for_calc)
async def process_calc(message: types.Message, state: FSMContext):
    await state.clear()
    expr = message.text.strip()
    if not re.fullmatch(r"[\d\s\+\-\*\/\.\(\)]+", expr):
        await message.answer("❌ Используй только цифры и знаки + - * / ( )")
        return
    try:
        result = eval(expr)
        log_action(message.from_user.id, f"calc:{expr}={result}")
        await message.answer(f"✅ <code>{expr} = {result}</code>", parse_mode="HTML")
    except ZeroDivisionError:
        await message.answer("❌ Деление на ноль!")
    except Exception:
        await message.answer("❌ Не удалось вычислить.")

@dp.message(Command("random"))
@dp.message(F.text == "🎲 Случайное число")
async def cmd_random(message: types.Message):
    n = random.randint(1, 100)
    log_action(message.from_user.id, f"random={n}")
    await message.answer(f"🎲 Случайное число: <b>{n}</b>", parse_mode="HTML")

@dp.message(Command("game"))
@dp.message(F.text == "🎮 Угадай число")
async def cmd_game(message: types.Message, state: FSMContext):
    secret = random.randint(1, 50)
    await state.set_state(UserStates.guessing_number)
    await state.update_data(secret=secret, attempts=0)
    log_action(message.from_user.id, "game:start")
    await message.answer(
        "🎮 <b>Угадай число от 1 до 50!</b>\n"
        "У тебя 7 попыток. Начинай!",
        parse_mode="HTML"
    )

@dp.message(UserStates.guessing_number)
async def process_guess(message: types.Message, state: FSMContext):
    data = await state.get_data()
    secret   = data["secret"]
    attempts = data["attempts"] + 1
    try:
        guess = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введи целое число!")
        return
    if guess == secret:
        await state.clear()
        log_action(message.from_user.id, f"game:win:{attempts}")
        await message.answer(f"🎉 Правильно! Число было <b>{secret}</b>. Угадал за {attempts} попыток!", parse_mode="HTML")
    elif attempts >= 7:
        await state.clear()
        log_action(message.from_user.id, f"game:lose:{secret}")
        await message.answer(f"😢 Попытки закончились. Было число <b>{secret}</b>.", parse_mode="HTML")
    else:
        hint = "📈 Больше!" if guess < secret else "📉 Меньше!"
        await state.update_data(attempts=attempts)
        await message.answer(f"{hint} Осталось попыток: {7 - attempts}")


# ──────────────────────────────────────────────
# Умный помощник — распознавание намерений
# ──────────────────────────────────────────────
INTENTS = [
    (r"факт|интересн|удивит",            "fact"),
    (r"рецепт|приготов|еда|блюд|готов",  "recipe"),
    (r"шутк|анекдот|смешн|посмеяться",   "joke"),
    (r"привет|здравствуй|хай|салам",     "greet"),
    (r"пока|до свидания|чао",            "bye"),
]

@dp.message(F.text)
async def handle_text(message: types.Message, state: FSMContext):
    if await state.get_state():
        return
    text = message.text

    for pattern, intent in INTENTS:
        if re.search(pattern, text, re.IGNORECASE):
            if intent == "fact":
                await cmd_fact(message)
            elif intent == "recipe":
                await cmd_recipe(message)
            elif intent == "joke":
                await cmd_joke(message)
            elif intent == "greet":
                name = get_user(message.from_user.id).get("name") or message.from_user.first_name
                await message.answer(f"👋 Привет, {name}! Чем могу помочь?")
            elif intent == "bye":
                await message.answer("👋 До встречи!")
            return

    log_action(message.from_user.id, f"unknown:{text[:30]}")
    await message.answer(
        "🤔 Не понял. Попробуй написать:\n"
        "• «расскажи факт»\n"
        "• «дай рецепт»\n"
        "• «расскажи шутку»\n"
        "Или нажми кнопку на клавиатуре 👇"
    )


# ──────────────────────────────────────────────
# Запуск
# ──────────────────────────────────────────────
async def main():
    logging.info("Бот запускается...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
