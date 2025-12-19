import telebot
import requests
import random
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

TELEGRAM_TOKEN = "7682739508:AAFdX_Sbdpj2d5c3zDAb01paf5rk36bwurQ"
GIPHY_API_KEY = "app5C1AtQgA7WFmjxcdOJcQMIqw438Hh"

bot = telebot.TeleBot(TELEGRAM_TOKEN)

LEVELS = {
    "easy": ["cat", "dog", "funny", "dance", "meme"],
    "medium": ["football", "bicycle", "piano", "angry", "laughing",
               "superhero", "robot", "cookie", "jump", "happy"],
    "hard": ["motivation", "illusion", "creativity", "philosophy",
             "chaos", "destiny", "future", "mystery", "vibes", "aesthetic",
             "universe", "parallel", "mind", "energy", "freedom",
             "imagination", "abstract", "power", "emotion", "dream"]
}


user_level = {}
user_mode = {}
active_games = set()
hint_attempts = {} 

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        "Добро пожаловать в игры flecseera\n\n"
        "/level — уровень\n"
        "/mode — режим\n"
        "/play — начать\n"
        "/stop — закончить игру"
    )


@bot.message_handler(commands=['stop'])
def stop(message):
    uid = message.from_user.id
    active_games.discard(uid)
    hint_attempts.pop(uid, None)
    bot.send_message(message.chat.id, "Игра остановлена. Если захочешь — /play")


@bot.message_handler(commands=['level'])
def level(message):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Easy", callback_data="lvl:easy"))
    kb.add(InlineKeyboardButton("Medium", callback_data="lvl:medium"))
    kb.add(InlineKeyboardButton("Hard", callback_data="lvl:hard"))
    bot.send_message(message.chat.id, "Выбери уровень:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("lvl"))
def set_level(call):
    user_level[call.from_user.id] = call.data.split(":")[1]
    bot.answer_callback_query(call.id, "Уровень выбран!")


@bot.message_handler(commands=['mode'])
def mode(message):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Обычный", callback_data="mode:Обычный"))
    kb.add(InlineKeyboardButton("Без ошибок", callback_data="mode:Без ошибок"))
    kb.add(InlineKeyboardButton("Подсказки", callback_data="mode:Подсказки"))
    bot.send_message(message.chat.id, "Выбери режим:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data.startswith("mode"))
def set_mode(call):
    user_mode[call.from_user.id] = call.data.split(":")[1]
    bot.answer_callback_query(call.id, "Режим выбран!")


def send_round(chat_id, uid):
    if uid not in active_games:
        return

    lvl = user_level[uid]
    mode = user_mode.get(uid, "Обычный")
    word = random.choice(LEVELS[lvl])
    hint_attempts[uid] = 0  

    url = f"https://api.giphy.com/v1/gifs/search?api_key={GIPHY_API_KEY}&q={word}&limit=10"
    data = requests.get(url).json()["data"]

    if not data:
        bot.send_message(chat_id, "GIF не найден ")
        return

    gif = random.choice(data)["images"]["downsized"]["url"]

    answers = random.sample([w for w in LEVELS[lvl] if w != word], 3) + [word]
    random.shuffle(answers)

    kb = InlineKeyboardMarkup()
    for a in answers:
        kb.add(InlineKeyboardButton(a, callback_data=f"ans:{a}:{word}"))

    bot.send_animation(
        chat_id,
        gif,
        caption=f"{mode.upper()} | {lvl.upper()}\n\nВыбери правильный ответ:",
        reply_markup=kb
    )


@bot.message_handler(commands=['play'])
def play(message):
    uid = message.from_user.id

    if uid not in user_level:
        bot.send_message(message.chat.id, "Сначала выбери уровень (/level)")
        return

    active_games.add(uid)
    send_round(message.chat.id, uid)


@bot.callback_query_handler(func=lambda c: c.data.startswith("ans"))
def answer(call):
    uid = call.from_user.id
    _, chosen, correct = call.data.split(":")
    mode = user_mode.get(uid, "Обычный")

    if uid not in active_games:
        return

   
    if chosen == correct:
        bot.answer_callback_query(call.id, "Верно!")
        send_round(call.message.chat.id, uid)
        return

    
    bot.answer_callback_query(call.id, "Неверно!")


    if mode == "Без ошибок":
        active_games.discard(uid)
        bot.send_message(
            call.message.chat.id,
            f"Проигрыш!\nПравильный ответ: **{correct}**\n/play — новая игра"
        )
        return


    if mode == "Подсказки":
        hint_attempts[uid] += 1
        step = hint_attempts[uid]

        if step == 1:
            bot.send_message(call.message.chat.id, f"Подсказка: первая буква — **{correct[0].upper()}**")
        elif step == 2:
            bot.send_message(call.message.chat.id, f"Подсказка: длина слова — **{len(correct)}** букв")
        else:
            bot.send_message(call.message.chat.id, f"Ответ был: **{correct}**")
            send_round(call.message.chat.id, uid)
        return


    bot.send_message(call.message.chat.id, "Попробуй ещё!")


bot.polling(none_stop=True)