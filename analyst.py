import pandas as pd
import numpy as np
from sources import get_candles

def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()

def rsi(s, n=14):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def macd(s, fast=12, slow=26, sig=9):
    m = ema(s, fast) - ema(s, slow)
    sg = ema(m, sig)
    return m, sg, m - sg

def atr(df, n=14):
    h, l, c = df["h"], df["l"], df["c"].shift()
    tr = pd.concat([h - l, (h - c).abs(), (l - c).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def support_resistance(df, lookback=60):
    d = df.tail(lookback)
    return round(d["l"].min(), 4), round(d["h"].max(), 4)

def analyze(symbol, interval="1h"):
    data, src = get_candles(symbol, interval, 200)
    if len(data) < 60:
        return None
    df = pd.DataFrame(data)
    c = df["c"]
    price = float(c.iloc[-1])
    r = float(rsi(c).iloc[-1])
    m, sg, hist = macd(c)
    macd_cross = "positive" if (m.iloc[-1] > sg.iloc[-1] and m.iloc[-2] <= sg.iloc[-2]) else \
                 "negative" if (m.iloc[-1] < sg.iloc[-1] and m.iloc[-2] >= sg.iloc[-2]) else "none"
    e20, e50 = ema(c, 20), ema(c, 50)
    a = float(atr(df).iloc[-1])
    sup, res = support_resistance(df)
    score = 0
    reasons = []
    if r < 30:
        score += 2
        reasons.append(f"RSI {r:.0f} oversold")
    elif r > 70:
        score -= 2
        reasons.append(f"RSI {r:.0f} overbought")
    if macd_cross == "positive":
        score += 2
        reasons.append("MACD bullish cross")
    elif macd_cross == "negative":
        score -= 2
        reasons.append("MACD bearish cross")
    if price > float(e20.iloc[-1]) > float(e50.iloc[-1]):
        score += 1
        reasons.append("Price above EMA20 > EMA50")
    elif price < float(e20.iloc[-1]) < float(e50.iloc[-1]):
        score -= 1
        reasons.append("Price below EMA20 < EMA50")
    if score >= 2:
        signal, label = "BUY", "GREEN"
    elif score <= -2:
        signal, label = "SELL", "RED"
    else:
        signal, label = "HOLD", "YELLOW"
    sl = round(price - 1.5 * a, 4) if signal == "BUY" else round(price + 1.5 * a, 4)
    tp1 = round(res, 4) if signal == "BUY" else round(sup, 4)
    tp2 = round(res + a, 4) if signal == "BUY" else round(sup - a, 4)
    conf = min(95, max(10, 50 + score * 9))
    return {"symbol": symbol, "src": src, "price": price, "signal": signal,
            "label": label, "rsi": r, "macd": macd_cross, "ema20": float(e20.iloc[-1]),
            "ema50": float(e50.iloc[-1]), "atr": a, "support": sup, "resistance": res,
            "sl": sl, "tp1": tp1, "tp2": tp2, "conf": conf,
            "reasons": reasons or ["No strong signals"]}

def format_msg(a):
    L = [f"{a['label']} {a['symbol']} - {a['signal']}", ""]
    L.append(f"Price: {a['price']:,.4f}")
    L.append(f"RSI: {a['rsi']:.0f} | MACD: {a['macd']}")
    L.append(f"Support: {a['support']:,.4f} | Resistance: {a['resistance']:,.4f}")
    L.append(f"Stop Loss: {a['sl']:,.4f}")
    L.append(f"TP1: {a['tp1']:,.4f} | TP2: {a['tp2']:,.4f}")
    L.append(f"Confidence: {a['conf']}%")
    L.append(f"{a['reasons'][0]}")
    L.append(f"\nAuto technical analysis - not financial advice | Source: {a['src']}")
    return "\n".join(L)
