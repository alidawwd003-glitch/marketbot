import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

def render_chart(symbol, ohlc, path="chart.png", title=None):
    if not ohlc:
        raise ValueError("no data")
    fig, ax = plt.subplots(figsize=(10, 5))
    xs = [mdates.date2num(datetime.fromisoformat(c["t"])) for c in ohlc]
    for x, c in zip(xs, ohlc):
        ax.vlines(x, float(c["l"]), float(c["h"]), color="black", linewidth=1)
    ax.vlines(xs, [float(c["o"]) for c in ohlc], [float(c["c"]) for c in ohlc],
              color="green" if float(ohlc[-1]["c"]) >= float(ohlc[0]["o"]) else "red", linewidth=6)
    ax.xaxis_date()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.set_title(title or symbol)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path
