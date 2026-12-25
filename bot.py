import json
import os
import logging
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
USERS_FILE = Path(os.environ.get("USERS_FILE", "bot_users.json"))

def load_users() -> set[int]:
    if not USERS_FILE.exists():
        return set()
    try:
        data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
        return {int(x) for x in data if str(x).isdigit()}
    except Exception as e:
        logging.error(f"Error loading users: {e}")
        return set()

def record_user(user_id: int) -> int:
    users = load_users()
    users.add(int(user_id))
    try:
        USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        USERS_FILE.write_text(json.dumps(sorted(users)), encoding="utf-8")
    except Exception as e:
        logging.error(f"Error saving user: {e}")
    return len(users)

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

    total_users = len(load_users())
    text = (
        "📊 **Bot Status**\n\n"
        f"• Bot Users: `{total_users}`\n"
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
