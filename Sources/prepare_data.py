import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_DIR / "Sources" / "raw" / "nifty50_historical_data.csv"

HISTORICAL_DIR = PROJECT_DIR / "Sources" / "source_data" / "historical"
REFERENCE_DIR = PROJECT_DIR / "Sources" / "source_data" / "reference"

HISTORICAL_DIR.mkdir(parents=True, exist_ok=True)
REFERENCE_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Read source dataset
# --------------------------------------------------

print("Reading source dataset...")

df = pd.read_csv(INPUT_FILE)

print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns)}")


# --------------------------------------------------
# Clean Date
# --------------------------------------------------

df["Date"] = pd.to_datetime(df["Date"], utc=True)

# Extract year for file partitioning
df["year"] = df["Date"].dt.year


# --------------------------------------------------
# Create historical files
# --------------------------------------------------

print("\nCreating yearly historical files...")

for year, year_df in df.groupby("year"):

    # Remove helper column
    year_df = year_df.drop(columns=["year"])

    output_file = HISTORICAL_DIR / f"{year}.csv"

    year_df.to_csv(output_file, index=False)

    print(
        f"{year}: "
        f"{len(year_df):,} rows -> {output_file}"
    )


# --------------------------------------------------
# Create stock reference/dimension dataset
# --------------------------------------------------

print("\nCreating stock reference dataset...")

reference = (
    df[
        [
            "Ticker",
            "Company_Name",
            "Sector"
        ]
    ]
    .drop_duplicates(subset=["Ticker"])
    .sort_values("Ticker")
)

reference["Exchange"] = "NSE"

reference = reference[
    [
        "Ticker",
        "Company_Name",
        "Sector",
        "Exchange"
    ]
]

reference.to_csv(
    REFERENCE_DIR / "stock_reference.csv",
    index=False
)

print(
    f"Created stock_reference.csv "
    f"with {len(reference):,} stocks"
)


# --------------------------------------------------
# Summary
# --------------------------------------------------

print("\nPreparation complete.")

print("\nHistorical files:")
for file in sorted(HISTORICAL_DIR.glob("*.csv")):
    print(f"  {file.name}")

print("\nReference:")
print(reference.head(10))