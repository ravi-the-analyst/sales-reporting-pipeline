import pandas as pd

h = pd.read_csv("data/processed/orders_history.csv", encoding="latin-1")
print(len(h), round(h["Sales"].sum(), 4), round(h["Profit"].sum(), 4))
