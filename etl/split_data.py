import pandas as pd
from pathlib import Path

SRC = Path("data/raw/Sample - Superstore.csv")   # change if your name differs
CUTOFF = pd.Timestamp("2017-12-01")              # last month becomes the daily feed

df = pd.read_csv(SRC, encoding="latin-1")
dates = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")

history = df[dates < CUTOFF]
feed = df[dates >= CUTOFF]

Path("data/inbox").mkdir(parents=True, exist_ok=True)
Path("data/feed").mkdir(parents=True, exist_ok=True)

history.to_csv("data/inbox/orders_history.csv", index=False, encoding="latin-1")
days = feed.groupby(dates[dates >= CUTOFF].dt.date)
for day, part in days:
    part.to_csv(f"data/feed/orders_{day}.csv", index=False, encoding="latin-1")

print("History rows:", len(history), "| Feed rows:", len(feed), "| Feed files:", days.ngroups)
