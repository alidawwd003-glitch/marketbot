import matplotlib
matplotlib.use("Agg")
import mplfinance as mpf
import pandas as pd

def render_chart(candles, symbol, path):
    df = pd.DataFrame(candles)
    df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    df = df.set_index("t")
    mpf.plot(df, type="candle", style="charles",
             title=f"{symbol} - 1H",
             figsize=(8, 5),
             ylabel="Price",
             volume=True,
             volume_panel=True,
             savefig=dict(fname=path, dpi=110))
    return path
