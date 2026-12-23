import os
импорт запросов
импорт потоков
import concurrent.futures
import asyncio
импорт случайного числа
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
import magic_hour
из программы проверки орфографии импортировать SpellChecker

# --- Ключи ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
MAGIC_HOUR_KEY = os.getenv("MAGIC_HOUR_KEY")
KINOPOISK_KEY = os.getenv("KINOPOISK_KEY")
MAGIC_HOUR_URL = "https://api.magichour.ai/v1"
mh_client = magic_hour.Client(token=MAGIC_HOUR_KEY)

# Инициализируемый корректор опечаток
spell = SpellChecker(language='en')

# --- Настройки IPTV ---
IPTV_URLS = [
    "https://iptv-org.github.io/iptv/countries/by.m3u",
    "https://iptv-org.github.io/iptv/countries/ru.m3u",
    "https://iptv-org.github.io/iptv/categories/movies.m3u",
    "https://iptv-org.github.io/iptv/categories/sports.m3u"
]

PRIORITY_CHANNELS = [
    «Беларусь 1», «Беларусь 2», «Беларусь 3», «Беларусь 4», «Беларусь 5»,
    «ОНТ», «НТВ», «Мир», «СТВ», «РТР-Беларусь», «Первый канал», «Россия 1», «Матч ТВ»
]

def check_channel(url):
    попробуйте:
        response = requests.get(url, stream=True, timeout=3)
        return response.status_code == 200
    кроме:
        return False

def update_playlist():
    print("Начинаю умную сборку плейлиста IPTV...")
    channels = []
    для url в IPTV_URLS:
        попробуйте:
            res = requests.get(url, timeout=20)
            если res.status_code == 200:
                lines = res.text.split('\n')
                current_name = ""
                для строк в строках:
                    Если line.startswith('#EXTINF'):
                        current_name = line
                    elif line.startswith('http'):
                        если в URL-адресе присутствует 'categories':
                            если есть(c в текущем_имя для c в "абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"):
                                channels.append((current_name, line.strip()))
                        иначе:
                            channels.append((current_name, line.strip()))
        кроме исключения:
            пароль

    channels = list(dict.fromkeys(channels))
    print(f"Всего каналов: {len(channels)}. Проверяю...")

    working_channels = []
    с использованием concurrent.futures.ThreadPoolExecutor(max_workers=20 в качестве исполнителя:
        future_to_channel = {executor.submit(check_channel, ch[1]): ch for ch in channels}
        for future in concurrent.futures.as_completed(future_to_channel):
            ch = future_to_channel[future]
            Если future.result():
                working_channels.append(ch)

    priority_list = []
    other_list = []
    для имени и URL в working_channels:
        if any(p.lower() in name.lower() for p in PRIORITY_CHANNELS):
            priority_list.append((name, url))
        иначе:
            other_list.append((name, url))
    other_list.sort(key=lambda x: x[0].lower())
    final_channels = priority_list + other_list

    with open("my_iptv.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        для имени и URL в final_channels:
            f.write(f"{name}\n{url}\n")
    print("Умный плейлист готов!")

class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/my_iptv.m3u':
            self.send_response(200)
            self.send_header('Content-type', 'application/vnd.apple.mpegurl')
            self.end_headers()
            попробуйте:
                with open("my_iptv.m3u", "rb") as f:
                    self.wfile.write(f.read())
            except FileNotFoundError:
                пароль
        иначе:
            self.send_response(200)
            self.end_headers()

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

def run_server():
    порт = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), SimpleHTTPRequestHandler)
    server.serve_forever()

# --- Кулинария (с исправлением опечаток) ---
async def search_recipe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)
    Если это не запрос:
        await update.message.reply_text("Напиши название блюда. Пример: /recipe курица")
        возврат
        
    await update.message.reply_text(f"🍳 Ищу рецепт «{query}»…»)

    попробуйте:
        # 1. Перевести запрос на английский
        translate_url = f"https://api.mymemory.translated.net/get?q={query}&langpair=ru|en"
        translate_res = requests.get(translate_url, timeout=10)
        translated_data = translate_res.json()
        english_query = translated_data.get("responseData", {}).get("translatedText", query).lower()
        
        # 2. Исправляем опечатки (например, курица -> курица)
        # Разбиваем на слова и ищем самое близкое правильное
        words = english_query.split()
        corrected_words = []
        слово в словах:
            # Если слова нет в словаре, пытаемся найти правильный перевод
            Если слово написано неправильно:
                corrected = spell.correction(word)
                Если исправлено:
                    corrected_words.append(corrected)
                иначе:
                    corrected_words.append(word)
            иначе:
                corrected_words.append(word)
                
        final_query = " ".join(corrected_words)
        print(f"Перевод и коррекция: {query} -> {english_query} -> {final_query}")

        # 3. Найти рецепт
        url = f"https://www.themealdb.com/api/json/v1/1/search.php?s={final_query}"
        res = requests.get(url, timeout=10)
        data = res.json()
        
        if not data.get("meals"):
            await update.message.reply_text(
                f"😔 Рецепт по запросу «{final_query}» не найден.\n"
                f"Попробуй простые слова: Курица, Паста, Говядина, Суп, Торт."
            )
            возврат
            
        meal = data["meals"][0]
        name = me.get("strMeal", "Блюдо")
        category = meal.get("strCategory", "")
        area = food.get("strArea", "")
        Instructions = food.get("strInstructions", "Инструкции отсутствуют.")
        image_url = meal.get("strMealThumb")
        
        ингредиенты = []
        for i in range(1, 21):
            ing = meal.get(f"strIngredient{i}")
            meas = meal.get(f"strMeasure{i}")
            if ing and ing.strip():
                ingredients.append(f"• {ing} - {meas}")
                
        ing_text = "\n".join(ingredients)
        caption = f"🍳 **{name}**\n🌍 Кухня: {area} | 🍽 Категория: {category}\n\n🛒 **Ингредиенты:**\n{ing_text}\n\n📝 **Рецепт (на англ.):**\n{instructions[:800]}..."
        
        await update.message.reply_photo(photo=image_url, caption=caption, parse_mode="Markdown")
    за исключением исключения как e:
        await update.message.reply_text(f"❌ Ошибка при поиске рецепта: {e}")

# --- Игры ---
async def play_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("🪨Камь", callback_data="rock"),
            InlineKeyboardButton("✂️ Ножницы", callback_data="ножницы"),
            InlineKeyboardButton("📄 Бумага", callback_data="paper"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Выбирай!", reply_markup=reply_markup)

async def game_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_choice = query.data
    bot_choice = random.choice(["rock", "scissors", "paper"])
    
    выборы = {"камень": "🪨 Камень", "ножницы": "✂️ Ножницы", "бумага": "📄 Бумага"}
    
    если user_choice == bot_choice:
        результат = "🤝 мелочь!"
    elif (user_choice == "rock" and bot_choice == "scissors") or \
         (user_choice == "ножницы" и bot_choice == "бумага") или \
         (user_choice == "paper" and bot_choice == "rock"):
        result = "🎉 Ты победил!"
    иначе:
        result = "😔 Я победил!"
        
    await query.edit_message_text(f"Вы выбрали: {choices[user_choice]}\nЯ выбрали: {choices[bot_choice]}\n\n{result}")

async def guess_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    число = random.randint(1, 10)
    await update.message.reply_text(f"🔢 Я загадал число от 1 до 10. Попробуй угадать! Напиши число.")

# --- Базовые функции (Видео, Кино, Музыка) ---
async def search_movie(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)
    Если это не запрос:
        await update.message.reply_text("Напиши название фильма. Пример: /movie Интерстеллар")
        возврат
    await update.message.reply_text(f"🔎 Ищу фильм «{query}»…»)
    попробуйте:
        headers = {"X-API-KEY": KINOPOISK_KEY}
        url = f"https://api.poiskkino.dev/v1.4/movie/search?page=1&limit=1&query={query}"
        res = requests.get(url, headers=headers, timeout=25)
        res.raise_for_status()
        data = res.json()
        
        Если не data.get("docs":
            await update.message.reply_text("😔 Ничего не нашлось.")
            возврат
            
        movie = data["docs"][0]
        name = movie.get("name") или movie.get("alternativeName") или "Без названия"
        год = movie.get("год", "—")
        рейтинг = movie.get("rating", {}).get("kp", "—")
        описание = movie.get("описание", "Описание отсутствует.")
        poster = movie.get("poster", {}).get("url")
        caption = f"🎬 **{name}** ({year})\n⭐ Рейтинг: {rating}\n\n📝 {description}"
        
        если плакат:
            попробуйте:
                img_res = requests.get(poster, timeout=10)
                img_res.raise_for_status()
                with open("poster_temp.jpg", "wb") as f:
                    f.write(img_res.content)
                
                with open("poster_temp.jpg", "rb") as f:
                    await update.message.reply_photo(photo=f, caption=caption, parse_mode="Markdown")
                
                os.remove("poster_temp.jpg")
            кроме исключения:
                await update.message.reply_text(caption, parse_mode="Markdown")
        иначе:
            await update.message.reply_text(caption, parse_mode="Markdown")
    за исключением исключения как e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

async def search_music(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)
    Если это не запрос:
        await update.message.reply_text("Напиши название песни. Пример: /music Linkin Park")
        возврат

    await update.message.reply_text(f"🎵 Ищу песню «{query}»…»)
    попробуйте:
        url = f"https://itunes.apple.com/search?term={query}&entity=song&limit=1"
        res = requests.get(url, timeout=10)
        data = res.json()

        Если не data.get("results":
            await update.message.reply_text("😔 Ничего не нашлось.")
            возврат

        track = data["results"][0]
        track_name = track.get("trackName", "Неизвестный трек")
        Artist_name = track.get("artistName", "Неизвестный исполнитель")
        preview_url = track.get("previewUrl")
        artwork_url = track.get("artworkUrl100", "").replace("100x100", "600x600")

        caption = f"🎵 **{artist_name} — {track_name}**\n\n"
        
        если preview_url:
            await update.message.reply_audio(
                audio=preview_url,
                title=track_name,
                performer=artist_name,
                thumbnail=artwork_url,
                caption=caption,
                parse_mode="Markdown"
            )
        иначе:
            await update.message.reply_text("Нашел песню, но нет отрывка.")
    за исключением исключения как e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

async def create_video_task(update: Update, prompt, image_path=None):
    headers = {"Authorization": f"Bearer {MAGIC_HOUR_KEY}", "Content-Type": "application/json"}
    если image_path:
        payload = {"model": "ltx-2.5", "assets": {"image_file_path": image_path}, "end_seconds": 5, "resolution": "480p", "style": {"prompt": prompt}}
        endpoint = f"{MAGIC_HOUR_URL}/image-to-video"
    иначе:
        payload = {"model": "ltx-2.5", "prompt": prompt, "end_seconds": 5, "resolution": "480p", "aspect_ratio": "16:9", "style": {"prompt": prompt}}
        endpoint = f"{MAGIC_HOUR_URL}/text-to-video"

    попробуйте:
        res = requests.post(endpoint, headers=headers, json=payload, timeout=30)
        если res.status_code != 200:
            await update.message.reply_text(f"❌ Ошибка Волшебный час: {res.text}")
            возврат
        data = res.json()
        project_id = data.get("project_id") or data.get("id")
        
        for i in range(60):
            await asyncio.sleep(10)
            check = requests.get(f"{MAGIC_HOUR_URL}/projects/{project_id}", headers=headers, timeout=30)
            result = check.json()
            if str(result.get("status", "")).lower() in ["complete", "completed", "succeeded"]:
                video_url = result["downloads"][0].get("url")
                await update.message.reply_video(video=video_url, caption="Ваше видео готово!", support_streaming=True)
                возврат
            elif str(result.get("status", "")).lower() in ["failed", "error"]:
                await update.message.reply_text(f"❌ Генерация ошибки: {result}")
                возврат
        await update.message.reply_text("Прошло 10 минут. Видео всё ещё рендерится.")
    за исключением исключения как e:
        await update.message.reply_text(f"Ошибка: {e}")

async def photo_to_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Получил фото...")
    caption = update.message.caption or ""
    prompt = caption.replace("/photo", "").strip()
    Если подсказка не появилась: вернуться
    photo_file = await update.message.photo[-1].get_file()
    temp_image_path = "temp_image.jpg"
    await photo_file.download_to_drive(custom_path=temp_image_path)
    uploaded_file_path = mh_client.v1.files.upload_image(temp_image_path)
    os.remove(temp_image_path)
    await create_video_task(update, prompt, image_path=uploaded_file_path)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    print(f"Ошибка: {context.error}")

def main():
    threading.Thread(target=run_server, daemon=True).start()
    threading.Thread(target=update_playlist, daemon=True).start()
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tv", send_tv_link))
    app.add_handler(CommandHandler("movie", search_movie))
    app.add_handler(CommandHandler("music", search_music))
    app.add_handler(CommandHandler("recipe", search_recipe))
    app.add_handler(CommandHandler("game", play_game))      
    app.add_handler(CommandHandler("guess", guess_number))  
    app.add_handler(CallbackQueryHandler(game_callback))   
    app.add_handler(MessageHandler(filters.PHOTO, photo_to_video))
    app.add_error_handler(error_handler)
    
    print("Бот и IPTV серверы запущены!")
    app.run_polling()

# --- функции start и send_tv_link (объявляем их до основного, чтобы не было ошибок) ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я твой умный помощник.\n\n"
        "🎬 **Видео:** Отправь фото с подписью `/photo text`.\n"
        "🍿 **Кино:** Напиши `/название фильма`.\n"
        "🎵 **Музыка:** Напиши `/music Title`.\n"
        "📺 **ТВ:** Введи `/tv`.\n"
        "🍳 **Кулинария:** Введи `/recipe Название блюда (на английском).\n"
        "🎮 **Игры:** Введи `/game` (Камень-Ножницы-Бумага) или `/guess` (Угадай число).",
        parse_mode="Markdown"
    )

async def send_tv_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    playlist_url = "https://video-bot-kf62.onrender.com/my_iptv.m3u"
    await update.message.reply_text(
        f"📺 Вот ссылка на твой плейлист:\n\n`{playlist_url}`\n\n"
        f"Скопируй ее и вставь в OTT Navigator.",
        parse_mode="Markdown"
    )

если __name__ == "__main__":
    main()
