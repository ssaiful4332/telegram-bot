import json
import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Keep-Alive Web Server (Flask)
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "Bot is live and running!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

# Bot Variables
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_ID = (os.environ.get("TELEGRAM_ADMIN_ID") or os.environ.get("ADMIN_TELEGRAM_IDS") or "").strip()

CHANNEL_USERNAME = "@viralvideo7885"
MINI_APP_URL = "https://t.me/saifulappbot?startapp=open"
SUPPORT_URL = "https://t.me/Saiful7579"
USERS_FILE = Path(os.environ.get("USERS_FILE", "bot_users_v2.json"))
BOT_START_TIME = datetime.now(timezone.utc)

def today_utc_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")

def load_users_data() -> dict[str, str]:
    if not USERS_FILE.exists():
        return {}
    try:
        data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items() if str(k).isdigit()}
        if isinstance(data, list):
            default_day = today_utc_str()
            return {str(x): default_day for x in data if str(x).isdigit()}
        return {}
    except Exception as e:
        logging.error(f"Error loading users: {e}")
        return {}

def record_user(user_id: int) -> dict[str, str]:
    users = load_users_data()
    uid = str(int(user_id))
    if uid not in users:
        users[uid] = today_utc_str()
        try:
            USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
            USERS_FILE.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            logging.error(f"Error saving user: {e}")
    return users

def format_uptime(start_time: datetime) -> str:
    delta = datetime.now(timezone.utc) - start_time
    total_seconds = max(0, int(delta.total_seconds()))
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)

def is_admin(user_id: int) -> bool:
    admin_ids = {x.strip() for x in ADMIN_ID.split(",") if x.strip()}
    if not admin_ids:
        return False
    return str(user_id) in admin_ids

async def is_user_member(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ['creator', 'administrator', 'member']
    except Exception as e:
        logging.error(f"Error checking membership: {e}")
        return False

def get_join_markup():
    channel_url = f"https://t.me/{CHANNEL_USERNAME.replace('@', '')}"
    keyboard = [
        [InlineKeyboardButton("📢 মেইন চ্যানেল জয়েন করুন", url=channel_url)],
        [InlineKeyboardButton("✅ জয়েন করেছি", callback_data="check_join")],
        [InlineKeyboardButton("💬 সাহায্য / সাপোর্ট", url=SUPPORT_URL)],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_verified_markup():
    keyboard = [
        [InlineKeyboardButton("🚀 Open Mini App", url=MINI_APP_URL)],
        [InlineKeyboardButton("💬 সাহায্য / সাপোর্ট", url=SUPPORT_URL)],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat_id = update.effective_chat.id
    record_user(user.id)

    is_member = await is_user_member(context, user.id)

    if is_member:
        welcome_text = (
            f"✅ **স্বাগতম, {user.first_name}!**\n\n"
            "আপনার চ্যানেল জয়েন ভেরিফিকেশন সফল হয়েছে। 🎉\n"
            "এখন নিচের বাটনে ক্লিক করে সরাসরি মিনি অ্যাপে প্রবেশ করুন।"
        )
        await context.bot.send_message(
            chat_id=chat_id,
            text=welcome_text,
            reply_markup=get_verified_markup(),
            parse_mode="Markdown",
        )
    else:
        join_prompt = (
            "👋 **স্বাগতম আমাদের চ্যানেলে!**\n\n"
            "🎬 এখানে পাবেন আনলিমিটেড এক্সক্লুসিভ ভিডিও কালেকশন।\n"
            "🔒 ভেতরের মিনি অ্যাপে প্রবেশ করতে হলে প্রথমে নিচের চ্যানেলটিতে জয়েন করা বাধ্যতামূলক!\n\n"
            "👇 প্রথমে চ্যানেলে জয়েন করুন, তারপর 'জয়েন করেছি' বাটনে ক্লিক করুন:"
        )
        await context.bot.send_message(
            chat_id=chat_id,
            text=join_prompt,
            reply_markup=get_join_markup(),
            parse_mode="Markdown",
        )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("⛔ এই কমান্ডটি শুধু অ্যাডমিনের জন্য।")
        return

    users = load_users_data()
    total_users = len(users)
    today_str = today_utc_str()
    today_new = sum(1 for joined_day in users.values() if joined_day == today_str)
    uptime = format_uptime(BOT_START_TIME)

    text = (
        "📊 **Bot Status**\n\n"
        f"• Bot Users: `{total_users}`\n"
        f"• Today New: `{today_new}`\n"
        f"• Uptime: `{uptime}`\n"
        f"• Mini App: `{MINI_APP_URL}`\n"
        "• Status: Online"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = query.from_user
    record_user(user.id)

    if query.data == "check_join":
        is_member = await is_user_member(context, user.id)
        if is_member:
            text = (
                "✅ **ভেরিফিকেশন সফল হয়েছে!** 🎉\n\n"
                "এখন নিচের বাটনে ক্লিক করে সরাসরি মিনি অ্যাপে প্রবেশ করুন।"
            )
            await query.edit_message_text(
                text=text,
                reply_markup=get_verified_markup(),
                parse_mode="Markdown",
            )
        else:
            text = (
                "❌ **আপনি এখনো চ্যানেলে জয়েন করেননি!**\n\n"
                "🎬 এখানে পাবেন আনলিমিটেড এক্সক্লুসিভ ভিডিও কালেকশন।\n"
                "🔒 ভেতরের মিনি অ্যাপে প্রবেশ করতে হলে প্রথমে নিচের চ্যানেলটিতে জয়েন করা বাধ্যতামূলক!\n\n"
                "👇 প্রথমে চ্যানেলে জয়েন করুন, তারপর 'জয়েন করেছি' বাটনে ক্লিক করুন:"
            )
            await query.edit_message_text(
                text=text,
                reply_markup=get_join_markup(),
                parse_mode="Markdown",
            )

if __name__ == '__main__':
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN environment variable not set.")
        exit(1)

    keep_alive()

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(button_callback))

    print("Bot is running...")
    app.run_polling()
