import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timezone

def _get(c, *keys, default=None):
    if isinstance(c, dict):
        for k in keys:
            if k in c and c[k] is not None:
                return c[k]
        return default
    try:
        for i, k in enumerate(keys):
            if i < len(c):
                return c.iloc[i] if hasattr(c, "iloc") else c[i]
    except Exception:
        pass
    return default

def _f(v):
    try:
        return float(v)
    except Exception:
        return None

def render_chart(symbol, ohlc, path="chart.png", title=None):
    if ohlc is None:
        raise ValueError("no data")
    if hasattr(ohlc, "to_dict"):
        try:
            ohlc = ohlc.to_dict("records")
        except Exception:
            pass
    if isinstance(ohlc, dict):
        ohlc = [dict(zip(ohlc.keys(), vals)) for vals in zip(*ohlc.values())] if ohlc else []
    if not isinstance(ohlc, (list, tuple)):
        ohlc = list(ohlc)

    rows = []
    for c in ohlc:
        if isinstance(c, str) or not hasattr(c, "__getitem__"):
            continue
        t = _get(c, "t", "timestamp", "date", "time", "datetime")
        o = _f(_get(c, "o", "open", "Open"))
        h = _f(_get(c, "h", "high", "High"))
        l = _f(_get(c, "l", "low", "Low"))
        cl = _f(_get(c, "c", "close", "Close"))
        if cl is None:
            continue
        o = o if o is not None else cl
        h = h if h is not None else max(o, cl)
        l = l if l is not None else min(o, cl)
        if t is None:
            ts = datetime.now()
        elif isinstance(t, (int, float)):
            ts = datetime.fromtimestamp(t, tz=timezone.utc).replace(tzinfo=None)
        elif isinstance(t, datetime):
            ts = t
        else:
            try:
                ts = datetime.fromisoformat(str(t).replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                ts = datetime.now()
        rows.append((ts, o, h, l, cl))

    if not rows:
        raise ValueError("no parsable rows")

    fig, ax = plt.subplots(figsize=(10, 5))
    xs = [mdates.date2num(r[0]) for r in rows]
    ax.vlines(xs, [r[3] for r in rows], [r[2] for r in rows], color="black", linewidth=1)
    up = rows[-1][4] >= rows[0][1]
    ax.vlines(xs, [r[1] for r in rows], [r[4] for r in rows],
              color="green" if up else "red", linewidth=6)
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.set_title(title or symbol)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path
