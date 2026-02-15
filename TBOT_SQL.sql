-- создаём БД

createdb -U postgres telebot

--проверяем подключение:
psql -U postgres -d telebot

--создаём таблицы

CREATE TABLE IF NOT EXISTS users (
	number SERIAL PRIMARY KEY NOT NULL,
	id_user VARCHAR(15) unique NOT null,
	user_name VARCHAR(30) NOT NULL
);


CREATE TABLE IF NOT EXISTS words (
	word_id SERIAL PRIMARY KEY NOT NULL,
	eng_word VARCHAR(20) NOT null,
	rus_word VARCHAR(20) NOT null,
	id_user VARCHAR(15) NOT NULL
);


CREATE TABLE IF NOT EXISTS study (
	study_id SERIAL PRIMARY KEY NOT NULL,
	id_user VARCHAR(15) REFERENCES users(id_user) NOT null,
	id_word INTEGER REFERENCES words(word_id),
	count_true SMALLINT NOT null,
	count_false SMALLINT NOT null,
	del_word BOOLEAN NOT NULL
);


