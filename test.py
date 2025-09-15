# pip install MetaTrader5 pandas pytz
from datetime import datetime, timezone

import MetaTrader5 as mt5
import pandas as pd

# map string to MT5 constants
TF_MAP = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
    "W1": mt5.TIMEFRAME_W1,
    "MN1": mt5.TIMEFRAME_MN1,
}


LOGIN = "10007508062"
PASSWORD = "6kPwO!Ot"
SERVER = "MetaQuotes-Demo"

# ----- define "today" in UTC -----
SYMBOL = "XAUUSD"

tf_str = "H1"
TF = TF_MAP[tf_str]  # M1/M5/M15/M30/H1/H4/D1/W1/MN1
START = datetime(2025, 4, 1, tzinfo=timezone.utc)
END = datetime(2025, 8, 28, tzinfo=timezone.utc)

if not mt5.initialize():
    raise RuntimeError(f"MT5 init failed: {mt5.last_error()}")

mt5.login(LOGIN, PASSWORD, SERVER)

# fetch all 1-minute bars from start of day to now
rates = mt5.copy_rates_range(SYMBOL, TF, START, END)
if rates is None or len(rates) == 0:
    raise RuntimeError(f"No data returned for {SYMBOL} {TF}")

df = pd.DataFrame(rates)

# convert MT5 epoch seconds → datetime (UTC) → local time (Asia/Bangkok)
df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
# df["time"] = df["time"].dt.tz_convert("Asia/Bangkok")

# tidy up columns
df = df.rename(
    columns={
        "time": "Time",
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "tick_volume": "TickVolume",
        "spread": "Spread",
        "real_volume": "RealVolume",
    }
)[["Time", "Open", "High", "Low", "Close", "TickVolume", "Spread", "RealVolume"]]

# save with today’s date in filename
csv_path = f"xauusd_{tf_str}_exness_{START.strftime('%Y-%m-%d')}.csv"
df.to_csv(csv_path, index=False)
mt5.shutdown()

print(f"Saved: {csv_path}, rows={len(df)}")
