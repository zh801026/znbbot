import re
import json
import os
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, ContextTypes, filters

BOT_TOKEN = "8412159052:AAFGjWGTIRbU0uUZuGyqdrz8Ul2uUJvlNYA"
DATA_FILE = "address_db.json"

# 加载数据
def load_address_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

# 保存数据
def save_address_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(address_db, f, indent=2, ensure_ascii=False)

# 初始化数据库
address_db = load_address_data()

ETH_PATTERN = r"0x[a-fA-F0-9]{40}"
BTC_PATTERN = r"\b(?:bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b"

# /start 命令
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("你好，我是地址验证机器人。请在群组中发送地址，我会检测是否首次出现并提示风险。")

# 群聊消息处理
async def handle_group_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user_fullname = update.effective_user.full_name or "未知用户"
    user_username = f"@{update.effective_user.username}" if update.effective_user.username else "(无用户名)"
    chat_id = update.effective_chat.id
    text = update.message.text

    eth_addresses = re.findall(ETH_PATTERN, text)
    btc_addresses = re.findall(BTC_PATTERN, text)

    reply_lines = []

    for addr in eth_addresses + btc_addresses:
        if addr not in address_db:
            # 首次验证该地址
            address_db[addr] = {
                "first_verifier": user_fullname,
                "first_username": user_username,
                "last_verifier": user_fullname,
                "last_username": user_username,
                "count": 1
            }
            save_address_data()

            reply_lines.append(
                f"⚠️ 发现新地址：`{addr}`\n🚨 **该地址可能存在风险，请谨慎核实！**\n✅ 首次验证人：{user_fullname} ({user_username})"
            )
        else:
            # 地址已存在
            record = address_db[addr]
            previous_verifier = record["last_verifier"]
            previous_username = record["last_username"]

            record["last_verifier"] = user_fullname
            record["last_username"] = user_username
            record["count"] += 1
            save_address_data()

            reply_lines.append(
                f"📍 地址：`{addr}`\n✅ 首次验证人：{record['first_verifier']} ({record['first_username']})\n👤 上次验证人：{previous_verifier} ({previous_username})\n🔁 当前为第 {record['count']} 次验证"
            )

    if reply_lines:
        reply = "\n\n".join(reply_lines)
        await context.bot.send_message(chat_id=chat_id, text=reply, parse_mode="Markdown")

# 运行 Bot
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.GROUPS, handle_group_message))

print("✅ Bot 已启动，支持永久保存、验证人追踪、风险提示")
app.run_polling()
