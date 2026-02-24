import random
import psycopg2


from datetime import datetime
from telebot import types, TeleBot, custom_filters
from telebot.storage import StateMemoryStorage
from telebot.handler_backends import State, StatesGroup
from config import token



state_storage = StateMemoryStorage()

bot = TeleBot(token, state_storage=state_storage)

known_users = []  # наличие пользователя в БД
userStep = {}  # номер пользователя в базе при добавлении слов его ID
buttons = []



bot.add_custom_filter(custom_filters.StateFilter(bot))

def connect_db():
    passw = input("Введите пароль пользователя:")
    conn = psycopg2.connect(database="telebot", user="postgres", password=passw, host="localhost", port="5432")
    print('Соединение успешно!')
    return conn


def find_word(uid):
    cur = conn.cursor()
    cur.execute("""
                        SELECT * FROM words WHERE id_user = %s;
                        """, (str(uid),))
    list_rus = []
    list_eng = []
    list_id = []
    id_index = int()
    for znach in cur.fetchall():
        list_id.append(znach[0])
        list_rus.append(znach[2])
        list_eng.append(znach[1])
    now = datetime.now()
    sec = now.second
    for i in range(sec + 1):
        id_index = random.randint(0, len(list_rus) - 1)
    cur.close()
    return [list_eng[id_index], list_rus[id_index], id_index, list_eng, list_id[id_index]]


def first_words(uid): # при первом входе пользователь получает в словар 12 самых простых слов
    cur = conn.cursor()
    list_eng = ['we', 'our', 'my', 'she', 'he', 'they', 'white', 'black', 'red', 'green', 'blue', 'yellow']
    list_rus = ['мы', 'наш', 'мой', 'она', 'он', 'они', 'белый', 'чёрный', 'красный', 'зелёный', 'голубой', 'жёлтый']
    for id in enumerate(list_eng):
        cur.execute("""
                     INSERT INTO words (eng_word, rus_word, id_user)  VALUES (%s, %s, %s);
                    """, (list_eng[id[0]], list_rus[id[0]], str(uid)))
        conn.commit()
    cur.close()


def answer_result(uid, id_word, result):
    cur = conn.cursor()
    if result == 1:
        cur.execute("""
            SELECT * FROM study WHERE id_user = %s and id_word = %s;    
            """, (str(uid), id_word))
        row = cur.fetchone()
        if row == None:
            cur.execute("""
                INSERT INTO study (id_user, id_word, count_true, count_false)  VALUES (%s, %s, %s, %s);
                """, (str(uid), id_word, 1, 0))
            conn.commit()
        elif row != '':
            cur.execute("""
                UPDATE study SET count_true = count_true + 1 WHERE id_user = %s and id_word = %s;
                """, (str(uid), id_word))
            conn.commit()
    else:
        cur.execute("""
                    SELECT * FROM study WHERE id_user = %s and id_word = %s;    
                    """, (str(uid), id_word))
        row = cur.fetchone()
        if row == None:
            cur.execute("""
                        INSERT INTO study (id_user, id_word, count_true, count_false)
                        VALUES (%s, %s, %s, %s);
                        """, (str(uid), id_word, 0, 1))
            conn.commit()
        elif row != '':
            cur.execute("""
                        UPDATE study SET count_false = count_false + 1  WHERE id_user = %s and id_word = %s;
                        """, (str(uid), id_word))
            conn.commit()
    cur.close()

def show_hint(*lines):
    return '\n'.join(lines)


def show_target(data):
    return f"{data['target_word']} -> {data['translate_word']}"


class Command:
    ADD_WORD = 'Добавить слово ➕'
    DELETE_WORD = 'Удалить слово🔙'
    NEXT = 'Дальше ⏭'


class MyStates(StatesGroup):
    target_word = State()
    translate_word = State()
    another_words = State()

class GlobalVar:
    counter = 0
    en_word = str()


@bot.message_handler(commands=['cards', 'start'])
def create_cards(message):
    uid = message.from_user.id
    if GlobalVar.counter == 0:
        get_user_step(message, uid)

    markup = types.ReplyKeyboardMarkup(row_width=2)
    global buttons
    buttons = []
    sel = []
    id_word = int()
    # others =[]
    sel = find_word(uid)

    target_word = sel[0]  # брать из БД
    translate = sel[1]  # брать из БД
    id_word = sel[4]
    target_word_btn = types.KeyboardButton(target_word)
    buttons.append(target_word_btn)
    others = sel[3]
    del others[sel[2]]
    while len(others) > 3:
        id_index = random.randint(0, len(others) - 1)
        del others[id_index]


    other_words_btns = [types.KeyboardButton(word) for word in others]
    buttons.extend(other_words_btns)
    random.shuffle(buttons)
    next_btn = types.KeyboardButton(Command.NEXT)
    add_word_btn = types.KeyboardButton(Command.ADD_WORD)
    delete_word_btn = types.KeyboardButton(Command.DELETE_WORD)
    buttons.extend([next_btn, add_word_btn, delete_word_btn])

    markup.add(*buttons)

    greeting = f"Выбери перевод слова:\n🇷🇺 {translate}"
    bot.send_message(message.chat.id, greeting, reply_markup=markup)
    bot.set_state(message.from_user.id, MyStates.target_word, message.chat.id)
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        data['target_word'] = target_word
        data['translate_word'] = translate
        data['other_words'] = others
        data['id_word'] = id_word


@bot.message_handler(commands=['add'])
def send_welcome(message: types.Message):
    bot.send_message(chat_id=message.chat.id, text='Введите слово на Английском:')
    bot.register_next_step_handler(message, get_rus_word)


def get_rus_word(message: types.Message):
    GlobalVar.en_word = message.text.lower()
    if message.text == '':
        bot.register_next_step_handler(message, send_welcome)
    bot.send_message(chat_id=message.chat.id, text=f'Введите перевод слова: {message.text}\n'
                                                   f' на русском:')
    bot.register_next_step_handler(message, add_word_bd)


def add_word_bd(message: types.Message):
    if message.text != '':

        uid = message.from_user.id
        cur = conn.cursor()
        cur.execute("""
                            SELECT * FROM words WHERE id_user = %s and eng_word = %s and rus_word = %s;
                            """, (str(uid), GlobalVar.en_word, message.text.lower()))
        if cur.fetchone() == None:
            cur.execute("""
                                INSERT INTO words (eng_word, rus_word, id_user)  VALUES (%s, %s, %s);
                                """, (GlobalVar.en_word, message.text.lower(), str(uid)))
            conn.commit()
            cur.execute("""
                                        SELECT  COUNT(*) FROM words WHERE id_user = %s;
                                        """, (str(uid),))
            count = cur.fetchone()[0]
            bot.send_message(chat_id=message.chat.id, text=f"Слово добавлено в словарь: {GlobalVar.en_word} :"
                                                           f" {message.text.lower()} : слов в базе {count}")
            create_cards(message)
        else:
            bot.send_message(chat_id=message.chat.id, text='''
            У Вас уже есть данное слово в словаре,
            попробуйте добавить другое слово.
            Введите команду: /add)''')
        cur.close()
    else:
        bot.send_message(chat_id=message.chat.id, text='Одно из значений пустое, поробуйте снова')
        bot.register_next_step_handler(message, send_welcome)




@bot.message_handler(func=lambda message: message.text == Command.NEXT)
def next_cards(message):
    create_cards(message)


@bot.message_handler(func=lambda message: message.text == Command.ADD_WORD)
def add_word(message):
    bot.send_message(chat_id=message.chat.id, text='Введите команду: /add')


@bot.message_handler(func=lambda message: message.text == Command.DELETE_WORD)
def delete_word(message):
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        bot.send_message(chat_id=message.chat.id, text=f"Нажмите : /delete для удаления {data['target_word']}"
                                                       f" или : /cancel для отмены")


@bot.message_handler(commands=['next'])
def next_word(message: types.Message):
    create_cards(message)

@bot.message_handler(commands=['cancel'])
def cancel_delete(message: types.Message):
    create_cards(message)


@bot.message_handler(commands=['delete'])
def delete_now(message: types.Message):
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        uid = message.from_user.id
    cur = conn.cursor()
    cur.execute("""
                            SELECT  COUNT(*) FROM words WHERE id_user = %s;
                            """, (str(uid),))
    count = cur.fetchone()[0]
    if count > 10:
        cur.execute("""
                                 DELETE FROM study WHERE id_user = %s and id_word = %s;
                                     """, (str(uid), data['id_word']))
        conn.commit()
        cur.execute("""
                            DELETE FROM words WHERE id_user = %s AND eng_word = %s;
                        """, (str(uid), data['target_word']))
        conn.commit()

        bot.send_message(chat_id=message.chat.id, text=f'Слово {data['target_word']}  удалено. '
                                                       f'Осталось {count -1} слов')
    else:
        bot.send_message(chat_id=message.chat.id, text=f"Ошибка!? Количество слов 10 или меньше"
                                                       f" Добавьте сначала новые слова")
    cur.close()
    create_cards(message)

@bot.message_handler(commands=['help'])
def send_welcome(message):
    bot.send_message(message.chat.id, ''''
    В этом чате мы будем изучать английские слова.
    Тебе необходимо выбирать правильный вариант ответа
    на английском языке из 4 вариантов ответа.
    Меню команд:
    /start или /cards : приступить к изучению;
    /next или кнопка Дальше ⏭ : следующее слово
    /add или кнопка Добавить слово ➕ : добавить слово в словарь
    /delete или кнопка Удалить слово🔙 : удалить слово из словаря
    /cancel отмена последнего действия, если вы ещё не добавили или удалили слово
    /help : вывод справки
    Удачи!!!

    ''')


@bot.message_handler(func=lambda message: True, content_types=['text'])
def message_reply(message):
    text = message.text
    markup = types.ReplyKeyboardMarkup(row_width=2)
    if GlobalVar.counter == 1:
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            target_word = data['target_word']
            id_word = data['id_word']
            uid = message.from_user.id
            if text == target_word:
                hint = show_target(data)
                hint_text = ["Отлично!❤", hint]
                hint = show_hint(*hint_text)
                answer_result(uid, id_word, 1)
            else:
                for btn in buttons:
                    if btn.text == text:
                        btn.text = text + '❌'
                        answer_result(uid, id_word, 0)
                        break
                hint = show_hint("Допущена ошибка!",
                                 f"Попробуй ещё раз вспомнить слово 🇷🇺{data['translate_word']}")
        markup.add(*buttons)
        bot.send_message(message.chat.id, hint, reply_markup=markup)


def get_user_step(message, uid):
    name = message.from_user.first_name

    if name == None:
        name = 'user' + str(uid)
    cur = conn.cursor()
    cur.execute("""
                        SELECT * FROM users WHERE id_user = %s;
                        """, (str(uid),))
    if cur.fetchone() == None:
        cur.execute("""
                            INSERT INTO users (id_user, user_name)  VALUES (%s, %s);
                            """, (uid, name))
        conn.commit()
        first_words(uid)
        GlobalVar.counter = 1
        bot.reply_to(message, "Привет! Давай учить английский :)")
    else:
        if GlobalVar.counter == 0:
            bot.send_message(message.chat.id, 'С возвращением!')
            GlobalVar.counter = 1
    cur.close()


if __name__ == '__main__':
    GlobalVar.counter = 0
    conn = connect_db()
    print('Start telegram bot...')
    bot.polling()