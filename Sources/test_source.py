import pandas as pd

# Check historical data
df = pd.read_csv("source_data/historical/2025.csv")

print(df.shape)
print(df.head())

# Check reference
ref = pd.read_csv("source_data/reference/stock_reference.csv")

print(ref.shape)
print(ref.head())

# Check unique stocks
print(ref["Ticker"].nunique())