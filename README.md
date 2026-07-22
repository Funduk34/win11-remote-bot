# 💻 Windows 11 Remote Management Bot

A Telegram bot for remote management and monitoring of a Windows 11 PC, built with Python (`aiogram 3`).

## 🚀 Key Features

* **System Monitoring:** Live CPU, RAM, and Disk usage, system uptime, local & public IP addresses, top resource-heavy processes.
* **PC Control & Media:** Screen captures, clipboard read/write, volume control, media playback, custom screen popup notifications (`/msg`).
* **Commands & Automation:** Shell execution (`/cmd`), launch local files or web URLs (`/open`), process manager/killer (`/kill`), auto-save incoming files and images to Desktop.
* **Power Management:** Lock session, sleep mode, system reboot, and shutdown (with abort option).

## 🛠 Tech Stack

* **Python 3.10+**
* **Aiogram 3** (Async Telegram Bot framework)
* **Psutil** (System metrics)
* **PyAutoGUI & Pyperclip** (Screen capture, media & clipboard control)
* **python-dotenv** (Environment variable management)

## 📦 Quick Start

1. **Install dependencies:**
```bash
pip install aiogram psutil pyautogui requests pyperclip python-dotenv
```

2. **Configure environment:**
Create a `.env` file in the project root:
```env
BOT_TOKEN=your_telegram_bot_token
ADMIN_ID=your_telegram_user_id
```

3. **Run the bot:**
```bash
python cont.py
```

## 🔒 Security

* Restricted access bound exclusively to `ADMIN_ID`.
* Sensitive tokens and credentials are saved in `.env` and excluded from version control via `.gitignore`.