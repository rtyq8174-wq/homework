import telebot
from telebot import types
import json

TOKEN = 'bot token here'
bot = telebot.TeleBot(TOKEN)
DATA_FILE = "game_data.json"

try:
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        users_data = json.load(f)
except FileNotFoundError:
    users_data = {}

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(users_data, f, ensure_ascii=False, indent=2)

SCENES = {
    "start": {
        "title": "У входа на станцию",
        "description": "Вы стоите у входа на заброшенную космическую станцию. Вокруг — тишина и пустота. Главный шлюз приоткрыт.",
        "options": {
            "Зайти внутрь станции": {"next_scene": "corridor", "points": 0, "item": None},
            "Обойти станцию снаружи": {"next_scene": "outside", "points": 1, "item": None}
        }
    },
    "outside": {
        "title": "Снаружи станции",
        "description": "Вы обходите станцию и находите инструмент. Он может пригодиться внутри.",
        "options": {
            "Взять инструмент и вернуться ко входу": {"next_scene": "corridor", "points": 2, "item": "инструмент"},
            "Вернуться ко входу без инструмента": {"next_scene": "corridor", "points": 0, "item": None}
        }
    },
    "corridor": {
        "title": "Главный коридор",
        "description": "Вы проходите внутрь станции. Перед вами коридор с тремя дверями: лаборатория, машинное отделение, командный пост.",
        "options": {
            "Пойти в лабораторию": {"next_scene": "lab", "points": 0, "item": None},
            "Пойти в машинное отделение": {"next_scene": "engine", "points": 0, "item": None},
            "Пойти в командный пост": {"next_scene": "command", "points": 0, "item": None}
        }
    },
    "lab": {
        "title": "Лаборатория",
        "description": "Вы находите документы и ключ-карту. Всё покрыто пылью, но оборудование работает.",
        "options": {
            "Взять ключ-карту": {"next_scene": "command", "points": 3, "item": "ключ-карта"},
            "Осмотреть оборудование": {"next_scene": "command", "points": 1, "item": None}
        }
    },
    "engine": {
        "title": "Машинное отделение",
        "description": "Один из модулей неисправен. Без ремонта вы не доберётесь до ядра станции.",
        "options": {
            "Использовать инструмент для ремонта": {"next_scene": "success", "points": 10, "item": None},
            "Вернуться назад": {"next_scene": "corridor", "points": 0, "item": None}
        }
    },
    "command": {
        "title": "Командный пост",
        "description": "Система требует ключ-карту для доступа к главному терминалу.",
        "options": {
            "Вставить ключ-карту и отправить сигнал": {"next_scene": "success", "points": 5, "item": None},
            "Нажать произвольную кнопку": {"next_scene": "fail", "points": -5, "item": None}
        }
    },
    "success": {
        "title": "Спасение",
        "description": "Поздравляем, {name}! Вы успешно активировали сигнал и спаслись!",
        "options": {}
    },
    "fail": {
        "title": "Неудача",
        "description": "Система вышла из строя. {name}, вы не смогли завершить миссию.",
        "options": {}
    }
}

def send_scene(chat_id):
    user_state = users_data.get(chat_id)
    if not user_state:
        return
    scene = user_state["scene"]
    scene_info = SCENES.get(scene)
    if not scene_info:
        return
    text = scene_info["description"]
    if "{name}" in text:
        text = text.format(name=user_state["name"])
    options = scene_info["options"]
    if options:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        for option_text in options.keys():
            markup.add(types.KeyboardButton(option_text))
        bot.send_message(chat_id, text, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=types.ReplyKeyboardRemove())
        bot.send_message(chat_id, "Игра завершена. Для новой игры отправьте /reset.")

@bot.message_handler(commands=['start'])
def command_start(message):
    chat_id = message.chat.id
    if chat_id in users_data:
        user_state = users_data[chat_id]
        if user_state["scene"].startswith("success") or user_state["scene"].startswith("fail"):
            bot.send_message(chat_id, f"Привет, {user_state['name']}! Вы уже завершили игру. /reset для новой игры.")
        else:
            bot.send_message(chat_id, f"С возвращением, {user_state['name']}! Продолжаем игру.")
            send_scene(chat_id)
    else:
        bot.send_message(chat_id, "Добро пожаловать! Как вас зовут?")
        bot.register_next_step_handler(message, handle_name)

def handle_name(message):
    chat_id = message.chat.id
    name = message.text.strip()
    if not name:
        bot.send_message(chat_id, "Имя не может быть пустым. Введите снова:")
        bot.register_next_step_handler(message, handle_name)
        return
    users_data[chat_id] = {"name": name, "scene": "start", "points": 0, "inventory": []}
    save_data()
    bot.send_message(chat_id, f"Приятно познакомиться, {name}!")
    send_scene(chat_id)

@bot.message_handler(commands=['help'])
def command_help(message):
    chat_id = message.chat.id
    help_text = (
        "/start - Начать или продолжить игру\n"
        "/help - Показать помощь\n"
        "/status - Текущий прогресс\n"
        "/reset - Сбросить прогресс"
    )
    bot.send_message(chat_id, help_text)

@bot.message_handler(commands=['status', 'stats'])
def command_status(message):
    chat_id = message.chat.id
    if chat_id not in users_data:
        bot.send_message(chat_id, "Вы не начали игру. Отправьте /start.")
        return
    user = users_data[chat_id]
    scene = user["scene"]
    title = SCENES.get(scene, {}).get("title", scene)
    inventory = ", ".join(user["inventory"]) if user["inventory"] else "пусто"
    text = f"Имя: {user['name']}\nСцена: {title}\nОчки: {user['points']}\nИнвентарь: {inventory}"
    bot.send_message(chat_id, text)

@bot.message_handler(commands=['reset'])
def command_reset(message):
    chat_id = message.chat.id
    if chat_id in users_data:
        user_name = users_data[chat_id]["name"]
        users_data.pop(chat_id, None)
        save_data()
        bot.send_message(chat_id, f"Прогресс удалён, {user_name}. Отправьте /start для новой игры.")
    else:
        bot.send_message(chat_id, "Нет сохранений. Отправьте /start.")

@bot.message_handler(func=lambda message: message.text and not message.text.startswith('/'))
def handle_game_message(message):
    chat_id = message.chat.id
    text = message.text.strip()
    if chat_id not in users_data:
        bot.send_message(chat_id, "Вы не зарегистрированы. Отправьте /start.")
        return
    user = users_data[chat_id]
    current_scene = user["scene"]
    if current_scene.startswith("success") or current_scene.startswith("fail"):
        bot.send_message(chat_id, "Игра окончена. Отправьте /reset для новой игры.")
        return
    options = SCENES.get(current_scene, {}).get("options", {})
    if not options:
        bot.send_message(chat_id, "Нет доступных действий. /reset для новой игры.")
        return
    if text not in options:
        bot.send_message(chat_id, "Пожалуйста, выберите один из вариантов на клавиатуре.")
        return
    action = options[text]
    next_scene = action["next_scene"]
    user["points"] += action.get("points", 0)
    item = action.get("item")
    if item and item not in user["inventory"]:
        user["inventory"].append(item)
    user["scene"] = next_scene
    save_data()
    send_scene(chat_id)

if __name__ == "__main__":
    bot.infinity_polling()