import os, time, threading, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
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
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      json={"chat_id": CHAT_ID, "text": text,
                            "parse_mode": "HTML",
                            "disable_web_page_preview": True}, timeout=20)
    except Exception:
        pass

def send_photo(path, caption):
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
                      json={"chat_id": CHAT_ID, "caption": caption}, timeout=30,
                      files={"photo": open(path, "rb")})
    except Exception:
        pass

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
        except Exception:
            pass
        time.sleep(1)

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

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"bot alive")
    def log_message(self, *a):
        pass

def http_server():
    port = int(os.getenv("PORT", 8080))
    HTTPServer(("0.0.0.0", port), H).serve_forever()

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
    threading.Thread(target=http_server, daemon=True).start()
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
