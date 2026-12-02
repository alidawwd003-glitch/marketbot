import os, time, threading, requests
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from analyst import analyze, format_msg
from sources import get_candles
from charts import render_chart

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
WATCH = ["BTC", "ETH", "XAU", "SPX", "AAPL"]
last_signals = {}

def send_text(text):
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                  json={"chat_id": CHAT_ID, "text": text,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": True}, timeout=20)

def send_photo(path, caption):
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
                  json={"chat_id": CHAT_ID, "caption": caption}, timeout=30,
                  files={"photo": open(path, "rb")})

def run_analysis():
    for s in WATCH:
        try:
            a = analyze(s)
            if not a:
                continue
            last_signals[s] = a["signal"]
            send_text(format_msg(a))
            candles, _ = get_candles(s, "1h", 200)
            if candles:
                p = render_chart(candles, s, f"{s}.png")
                send_photo(p, f"{s} - {a['signal']}")
                os.remove(p)
            time.sleep(1)
        except Exception:
            pass

def scheduler():
    while True:
        try:
            changed = []
            for s in WATCH:
                a = analyze(s)
                if not a:
                    continue
                prev = last_signals.get(s)
                if prev and prev != a["signal"]:
                    changed.append(f"{a['symbol']}: {prev} -> {a['signal']} ({a['conf']}%)")
                last_signals[s] = a["signal"]
            if changed:
                send_text("<b>Signal changed</b>\n\n" + "\n".join(changed))
        except Exception:
            pass
        time.sleep(1800)

async def cmd_start(update, ctx):
    await update.message.reply_text("Market Analysis Bot\n\n/analysis\n/chart BTC\n/help")

async def cmd_analysis(update, ctx):
    await update.message.reply_text("Analyzing... up to 30s")
    threading.Thread(target=run_analysis).start()

async def cmd_chart(update, ctx):
    sym = ctx.args[0].upper() if ctx.args else "BTC"
    await update.message.reply_text(f"Drawing {sym}...")
    try:
        candles, _ = get_candles(sym, "1h", 200)
        if not candles:
            await update.message.reply_text("No data")
            return
        p = render_chart(candles, sym, f"{sym}.png")
        await update.message.reply_photo(photo=open(p, "rb"))
        os.remove(p)
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def cmd_update(update, ctx):
    await update.message.reply_text("Updated.")

async def cmd_help(update, ctx):
    await update.message.reply_text("/analysis\n/chart SYMBOL\n/update\n/start")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("analysis", cmd_analysis))
    app.add_handler(CommandHandler("chart", cmd_chart))
    app.add_handler(CommandHandler("update", cmd_update))
    app.add_handler(CommandHandler("help", cmd_help))
    threading.Thread(target=scheduler, daemon=True).start()
    print("ALL SET", flush=True)
    app.run_polling()

if __name__ == "__main__":
    main()
