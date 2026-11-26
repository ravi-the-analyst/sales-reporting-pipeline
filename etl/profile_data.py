import pandas as pd

CSV = "data/raw/Sample - Superstore.csv"   # change to your actual file name
df = pd.read_csv(CSV, encoding="latin-1")

print("Shape:", df.shape)
print(df.dtypes, "\n")
print(df.head(3).to_string(), "\n")

print("Columns with nulls:")
print(df.isna().sum()[lambda s: s > 0], "\n")

print("Row ID unique:", df["Row ID"].is_unique)
print("Unique Order IDs:", df["Order ID"].nunique(), "of", len(df), "rows")

print("Product IDs with more than 1 name:",
      (df.groupby("Product ID")["Product Name"].nunique() > 1).sum())
print("Customer IDs with more than 1 name:",
      (df.groupby("Customer ID")["Customer Name"].nunique() > 1).sum())
print("Customer IDs with more than 1 city:",
      (df.groupby("Customer ID")["City"].nunique() > 1).sum(), "\n")

print("Sample order dates:", df["Order Date"].head(3).tolist())
print(df[["Sales", "Quantity", "Discount", "Profit"]].describe().to_string())
