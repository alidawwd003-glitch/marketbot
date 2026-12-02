import requests

def _binance(sym):
    s = sym.upper()
    if s == "XAU":
        s = "PAXGUSDT"
    r = requests.get(f"https://api.binance.com/api/v3/klines?symbol={s}&interval=1h&limit=200", timeout=20)
    try:
        d = r.json()
    except Exception:
        return None, None
    if not isinstance(d, list) or not d:
        return None, None
    out = [{"t": c[0], "o": float(c[1]), "h": float(c[2]),
            "l": float(c[3]), "c": float(c[4]), "v": float(c[5])} for c in d]
    return out, "binance"

def _yahoo(sym):
    s = sym.upper()
    if s == "XAU":
        s = "GC=F"
    elif s == "SPX":
        s = "^GSPC"
    elif s == "BTC":
        s = "BTC-USD"
    elif s == "ETH":
        s = "ETH-USD"
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=10d&interval=1h"
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        j = r.json()["chart"]["result"][0]
        ts = j["timestamp"]
        q = j["indicators"]["quote"][0]
        out = []
        for i in range(len(ts)):
            if q["close"][i] is None:
                continue
            out.append({"t": ts[i] * 1000, "o": q["open"][i], "h": q["high"][i],
                        "l": q["low"][i], "c": q["close"][i], "v": q["volume"][i] or 0})
        return out, "yahoo"
    except Exception:
        return None, None

def get_candles(symbol, interval="1h", limit=200):
    d, src = _yahoo(symbol)
    if not d or len(d) < 60:
        d2, src2 = _binance(symbol)
        if d2 and len(d2) > len(d or []):
            return d2[-limit:], src2
    if not d:
        return [], None
    return d[-limit:], src
