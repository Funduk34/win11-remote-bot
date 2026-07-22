import os
import sys
import time
import asyncio
import subprocess
import ctypes
import logging
import platform
import socket
from datetime import datetime
import psutil
import pyautogui
import requests
import pyperclip
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, CallbackQuery, BotCommand, BotCommandScopeDefault
from aiogram.utils.keyboard import InlineKeyboardBuilder

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

bot = Bot(token=TOKEN)
dp = Dispatcher()

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

# --- Безопасное получение статуса системы ---
def get_system_status() -> str:
    try:
        cpu = psutil.cpu_percent(interval=0.2)
        ram = psutil.virtual_memory()
        
        system_drive = os.environ.get("SystemDrive", "C:") + "\\"
        try:
            disk = psutil.disk_usage(system_drive)
        except Exception:
            disk = psutil.disk_usage("/")
            
        uptime_sec = int(time.time() - psutil.boot_time())
        hours, remainder = divmod(uptime_sec, 3600)
        minutes, _ = divmod(remainder, 60)
        
        return (
            f"📊 **Состояние системы:**\n\n"
            f"🔥 **CPU:** `{cpu}%`\n"
            f"🧠 **RAM:** `{ram.percent}%` ({ram.used // (1024**2)} МБ / {ram.total // (1024**2)} МБ)\n"
            f"💾 **Диск ({system_drive}):** `{disk.percent}%` (Свободно: {disk.free // (1024**3)} ГБ)\n"
            f"⏱ **Аптайм:** `{hours} ч. {minutes} мин.`"
        )
    except Exception as e:
        return f"❌ Ошибка получения статуса: {e}"

# --- Функция создания скриншота ---
async def take_and_send_screenshot(target: Message | CallbackQuery):
    shot_path = "screenshot.png"
    try:
        pyautogui.screenshot(shot_path)
        photo = FSInputFile(shot_path)
        if isinstance(target, Message):
            await target.answer_photo(photo, caption="📸 Снимок экрана")
        else:
            await target.message.answer_photo(photo, caption="📸 Снимок экрана")
    except Exception as e:
        msg = f"❌ Ошибка скриншота: {e}"
        if isinstance(target, Message):
            await target.answer(msg)
        else:
            await target.message.answer(msg)
    finally:
        if os.path.exists(shot_path):
            os.remove(shot_path)

# --- Регистрация встроенного меню команд Telegram ---
async def setup_bot_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="🟢 Запуск и главное инлайн-меню"),
        BotCommand(command="menu", description="📱 Открыть панель с кнопками"),
        BotCommand(command="status", description="📊 Загрузка CPU, RAM и диска"),
        BotCommand(command="top", description="🔥 Топ тяжелых процессов"),
        BotCommand(command="ip", description="🌐 Внешний и локальный IP"),
        BotCommand(command="screenshot", description="📸 Сделать снимок экрана"),
        BotCommand(command="clip", description="📋 Прочитать буфер обмена"),
        BotCommand(command="setclip", description="✏️ Записать в буфер: /setclip текст"),
        BotCommand(command="msg", description="💬 Сообщение на экран: /msg текст"),
        BotCommand(command="cmd", description="💻 Выполнить в консоли: /cmd ipconfig"),
        BotCommand(command="open", description="🚀 Запустить файл/URL: /open ссылка"),
        BotCommand(command="kill", description="❌ Завершить процесс: /kill chrome"),
        BotCommand(command="lock", description="🔒 Заблокировать экран"),
        BotCommand(command="sleep", description="💤 Спящий режим"),
        BotCommand(command="reboot", description="🔄 Перезагрузка ПК"),
        BotCommand(command="shutdown", description="🛑 Выключение ПК"),
        BotCommand(command="abort", description="❌ Отмена выключения"),
        BotCommand(command="help", description="❓ Справка по командам"),
    ]
    await bot.set_my_commands(commands, scope=BotCommandScopeDefault())

# --- Генератор Главного Инлайн-Меню ---
def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    
    # Мониторинг
    builder.button(text="📊 Статус", callback_data="cb_status")
    builder.button(text="🔥 Топ процессов", callback_data="cb_top")
    builder.button(text="🌐 IP", callback_data="cb_ip")
    
    # Экран и буфер
    builder.button(text="📸 Скриншот", callback_data="cb_screenshot")
    builder.button(text="📋 Прочитать буфер", callback_data="cb_clip")
    
    # Мультимедиа
    builder.button(text="🔉 -5%", callback_data="cb_vol_down")
    builder.button(text="🔊 +5%", callback_data="cb_vol_up")
    builder.button(text="🔇 Звук", callback_data="cb_mute")
    builder.button(text="⏮ Назад", callback_data="cb_prev")
    builder.button(text="⏯ Пауза/Плей", callback_data="cb_play")
    builder.button(text="⏭ Вперед", callback_data="cb_next")
    
    # Питание
    builder.button(text="🔒 Заблокировать", callback_data="cb_lock")
    builder.button(text="💤 Спящий режим", callback_data="cb_sleep")
    builder.button(text="🔄 Перезагрузка", callback_data="cb_reboot")
    builder.button(text="🛑 Выключение", callback_data="cb_shutdown")
    builder.button(text="❌ Отмена выключения", callback_data="cb_abort")

    builder.adjust(3, 2, 3, 3, 2, 2, 1)
    return builder.as_markup()

# --- Команды меню и информации ---
@dp.message(Command("start", "menu"))
async def start_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user = os.getlogin()
    pc_name = platform.node()
    
    await message.answer(
        f"🟢 **Управление ПК активно!**\n\n"
        f"👤 Пользователь: `{user}`\n"
        f"🖥 Имя ПК: `{pc_name}`\n"
        f"🕒 Время: `{now}`\n\n"
        f"Используйте кнопки ниже или меню команд:",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

@dp.message(Command("help"))
async def help_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    help_text = (
        "🛠 **Подробная справка по командам**\n\n"
        "❌ `/kill <имя или PID>` — Завершить процесс\n"
        "📸 `/screenshot` — Сделать снимок экрана\n"
        "📋 `/clip` — Прочитать буфер обмена\n"
        "✏️ `/setclip <текст>` — Записать в буфер обмена\n"
        "💬 `/msg <текст>` — Сообщение на экран ПК\n"
        "💻 `/cmd <команда>` — Выполнить в CMD/PowerShell\n"
        "🚀 `/open <путь/URL>` — Запустить файл или сайт\n\n"
        "💡 *Отправь любой файл или фото в этот чат, чтобы сохранить его на рабочий стол ПК.*"
    )
    await message.answer(help_text, parse_mode="Markdown")

@dp.message(Command("status"))
async def status_text_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    await message.answer(get_system_status(), parse_mode="Markdown")

@dp.message(Command("screenshot"))
async def screenshot_text_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    await take_and_send_screenshot(message)

@dp.message(Command("top"))
async def top_text_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    try:
        processes = [proc.info for proc in psutil.process_iter(['name', 'cpu_percent', 'memory_percent'])]
        top_cpu = sorted(processes, key=lambda p: p['cpu_percent'] or 0, reverse=True)[:5]
        top_ram = sorted(processes, key=lambda p: p['memory_percent'] or 0, reverse=True)[:5]
        
        msg = "🔥 **Топ по CPU:**\n" + "".join([f"• `{p['name']}` — {p['cpu_percent']}%\n" for p in top_cpu])
        msg += "\n🧠 **Топ по RAM:**\n" + "".join([f"• `{p['name']}` — {round(p['memory_percent'], 1)}%\n" for p in top_ram])
        await message.answer(msg, parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"❌ Ошибка получения процессов: {e}")

@dp.message(Command("ip"))
async def ip_text_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    try: ext_ip = requests.get('https://api.ipify.org', timeout=5).text
    except Exception: ext_ip = "Не определен"
    try: local_ip = socket.gethostbyname(socket.gethostname())
    except Exception: local_ip = "Не определен"
    await message.answer(f"🌐 **Сетевые данные:**\n\nВнешний IP: `{ext_ip}`\nЛокальный IP: `{local_ip}`", parse_mode="Markdown")

@dp.message(Command("clip"))
async def clip_text_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    text = pyperclip.paste()
    if text:
        await message.answer(f"📋 **Буфер обмена:**\n\n`{text[:3800]}`", parse_mode="Markdown")
    else:
        await message.answer("📋 Буфер обмена пуст.")

# --- Обработчики Инлайн Кнопок ---
@dp.callback_query()
async def process_callback(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Доступ запрещен!", show_alert=True)

    data = callback.data
    await callback.answer()

    if data == "cb_status":
        await callback.message.answer(get_system_status(), parse_mode="Markdown")

    elif data == "cb_top":
        try:
            processes = [proc.info for proc in psutil.process_iter(['name', 'cpu_percent', 'memory_percent'])]
            top_cpu = sorted(processes, key=lambda p: p['cpu_percent'] or 0, reverse=True)[:5]
            top_ram = sorted(processes, key=lambda p: p['memory_percent'] or 0, reverse=True)[:5]
            
            msg = "🔥 **Топ по CPU:**\n" + "".join([f"• `{p['name']}` — {p['cpu_percent']}%\n" for p in top_cpu])
            msg += "\n🧠 **Топ по RAM:**\n" + "".join([f"• `{p['name']}` — {round(p['memory_percent'], 1)}%\n" for p in top_ram])
            await callback.message.answer(msg, parse_mode="Markdown")
        except Exception as e:
            await callback.message.answer(f"❌ Ошибка получения процессов: {e}")

    elif data == "cb_ip":
        try: ext_ip = requests.get('https://api.ipify.org', timeout=5).text
        except Exception: ext_ip = "Не определен"
        try: local_ip = socket.gethostbyname(socket.gethostname())
        except Exception: local_ip = "Не определен"
        await callback.message.answer(f"🌐 **Сетевые данные:**\n\nВнешний IP: `{ext_ip}`\nЛокальный IP: `{local_ip}`", parse_mode="Markdown")

    elif data == "cb_screenshot":
        await take_and_send_screenshot(callback)

    elif data == "cb_clip":
        text = pyperclip.paste()
        if text:
            await callback.message.answer(f"📋 **Буфер обмена:**\n\n`{text[:3800]}`", parse_mode="Markdown")
        else:
            await callback.message.answer("📋 Буфер обмена пуст.")

    elif data == "cb_vol_up":
        pyautogui.press("volumeup", presses=5)
        await callback.message.answer("🔊 Громкость +5%")
    elif data == "cb_vol_down":
        pyautogui.press("volumedown", presses=5)
        await callback.message.answer("🔉 Громкость -5%")
    elif data == "cb_mute":
        pyautogui.press("volumemute")
        await callback.message.answer("🔇 Звук переключен")
    elif data == "cb_play":
        pyautogui.press("playpause")
        await callback.message.answer("⏯ Воспроизведение / Пауза")
    elif data == "cb_next":
        pyautogui.press("nexttrack")
        await callback.message.answer("⏭ Следующий трек")
    elif data == "cb_prev":
        pyautogui.press("prevtrack")
        await callback.message.answer("⏮ Предыдущий трек")

    elif data == "cb_lock":
        ctypes.windll.user32.LockWorkStation()
        await callback.message.answer("🔒 Сеанс Windows заблокирован.")
    elif data == "cb_sleep":
        await callback.message.answer("💤 Спящий режим...")
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    elif data == "cb_reboot":
        await callback.message.answer("🔄 Перезагрузка ПК через 10 секунд...\nДля отмены нажмите кнопку **Отмена выключения**.", parse_mode="Markdown")
        os.system("shutdown /r /t 10")
    elif data == "cb_shutdown":
        await callback.message.answer("🛑 Выключение ПК через 10 секунд...\nДля отмены нажмите кнопку **Отмена выключения**.", parse_mode="Markdown")
        os.system("shutdown /s /t 10")
    elif data == "cb_abort":
        res = os.system("shutdown /a")
        if res == 0:
            await callback.message.answer("✅ Выключение/перезагрузка отменена!")
        else:
            await callback.message.answer("⚠️ Нет активных задач на выключение.")

# --- Управление процессами и консолью ---
@dp.message(Command("kill"))
async def kill_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        return await message.answer("⚠️ Укажите процесс или PID:\n`/kill chrome` или `/kill 1234`", parse_mode="Markdown")
    
    target = args[1].lower().strip()
    killed_count = 0
    
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            p_name = proc.info['name'].lower()
            p_pid = str(proc.info['pid'])
            
            if target == p_name or target == p_name.replace('.exe', '') or target == p_pid:
                proc.kill()
                killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
            
    if killed_count > 0:
        await message.answer(f"✅ Успешно завершено процессов (`{target}`): **{killed_count}**", parse_mode="Markdown")
    else:
        await message.answer(f"❌ Процесс `{target}` не найден или недостаточно прав для его закрытия.", parse_mode="Markdown")

@dp.message(Command("setclip"))
async def setclip_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    args = message.text.split(maxsplit=1)
    if len(args) < 2: return await message.answer("⚠️ Пример: `/setclip ваш текст`", parse_mode="Markdown")
    pyperclip.copy(args[1])
    await message.answer("✅ Скопировано в буфер обмена ПК.")

@dp.message(Command("msg"))
async def msg_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    args = message.text.split(maxsplit=1)
    if len(args) < 2: return await message.answer("⚠️ Пример: `/msg Привет`", parse_mode="Markdown")
    ctypes.windll.user32.MessageBoxW(0, args[1], "Сообщение от Бота", 0x40 | 0x10000)
    await message.answer("💬 Окно с сообщением показано на ПК.")

@dp.message(Command("open"))
async def open_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    args = message.text.split(maxsplit=1)
    if len(args) < 2: return await message.answer("⚠️ Пример: `/open https://google.com`", parse_mode="Markdown")
    try:
        os.startfile(args[1].strip('"'))
        await message.answer(f"🚀 Запущено: `{args[1]}`", parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"❌ Ошибка запуска: {e}")

@dp.message(Command("cmd"))
async def cmd_cmd(message: Message):
    if not is_admin(message.from_user.id): return
    args = message.text.split(maxsplit=1)
    if len(args) < 2: return await message.answer("⚠️ Пример: `/cmd ipconfig`", parse_mode="Markdown")
    try:
        res = subprocess.run(args[1], shell=True, capture_output=True, text=True, encoding='cp866', errors='replace')
        out = (res.stdout or res.stderr or "Команда выполнена")[:3800]
        await message.answer(f"💻 **Результат:**\n```\n{out}\n```", parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# --- Сохранение присланных файлов на рабочий стол ---
@dp.message(F.document | F.photo)
async def file_handler(message: Message):
    if not is_admin(message.from_user.id): return
    try:
        if message.document:
            file_id, file_name = message.document.file_id, message.document.file_name
        else:
            file_id, file_name = message.photo[-1].file_id, f"photo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            
        file_info = await bot.get_file(file_id)
        save_dir = os.path.join(os.path.expanduser("~"), "Desktop", "BotReceived")
        os.makedirs(save_dir, exist_ok=True)
        save_path = os.path.join(save_dir, file_name)
        
        await bot.download_file(file_info.file_path, save_path)
        await message.answer(f"📥 **Файл сохранен!**\n\n📁 Путь: `{save_path}`", parse_mode="Markdown")
    except Exception as e:
        await message.answer(f"❌ Ошибка сохранения: {e}")

# --- Главная функция запуска ---
async def main():
    await setup_bot_commands(bot)
    
    try:
        await bot.send_message(
            ADMIN_ID, 
            "🟢 **ПК запущен!** Управляйте через меню или кнопки:", 
            reply_markup=get_main_keyboard()
        )
    except Exception as e:
        logging.error(f"Не удалось отправить стартовое сообщение: {e}")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())