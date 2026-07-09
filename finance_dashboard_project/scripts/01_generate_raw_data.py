"""
Generates messy raw sales + expense data (24 months, 4 regions, 3 product lines).
Deliberately injects real-world data quality issues so the cleaning pipeline
has something genuine to fix: inconsistent casing, mixed date formats,
currency-formatted strings, missing values, duplicates, and outliers.
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

REGIONS = ["North", "South", "East", "West"]
REGION_VARIANTS = {
    "North": ["North", "north", "NORTH", " North", "Nort"],
    "South": ["South", "south", "SOUTH", " South"],
    "East": ["East", "east", "EAST"],
    "West": ["West", "west", "WEST", " West "],
}
PRODUCT_LINES = ["Software", "Hardware", "Services"]
SALESPEOPLE = ["A. Sharma", "R. Mehta", "P. Iyer", "S. Khan", "N. Verma", "T. Rao", "K. Joshi", "V. Nair"]

DEPARTMENTS = ["Sales", "Marketing", "R&D", "Operations", "Admin"]
DEPT_VARIANTS = {
    "Sales": ["Sales", "sales", "SALES"],
    "Marketing": ["Marketing", "marketing", "Mktg"],
    "R&D": ["R&D", "R & D", "RnD", "r&d"],
    "Operations": ["Operations", "operations", "Ops"],
    "Admin": ["Admin", "admin", "Administration"],
}
EXPENSE_CATEGORIES = {
    "Sales": ["Travel", "Commissions", "Client Entertainment"],
    "Marketing": ["Digital Ads", "Events", "Content"],
    "R&D": ["Salaries", "Software Licenses", "Prototyping"],
    "Operations": ["Logistics", "Utilities", "Maintenance"],
    "Admin": ["Office Rent", "Salaries", "Insurance"],
}

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%m/%d/%Y"]

def messy_date(d):
    fmt = random.choice(DATE_FORMATS)
    return d.strftime(fmt)

def messy_currency(value):
    r = random.random()
    if r < 0.15:
        return f"${value:,.2f}"
    elif r < 0.25:
        return f"{value:.0f} "
    else:
        return round(value, 2)

# ---------------- SALES DATA ----------------
months = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
rows = []
base_price = {"Software": 1200, "Hardware": 800, "Services": 500}

for i, month in enumerate(months):
    seasonal = 1 + 0.15 * np.sin((month.month / 12) * 2 * np.pi)
    trend = 1 + 0.012 * i  # ~1.2%/month compounding growth across the 24-month window
    for region in REGIONS:
        region_factor = {"North": 1.2, "South": 0.9, "East": 1.0, "West": 1.05}[region]
        for product in PRODUCT_LINES:
            n_transactions = np.random.randint(2, 5)
            for _ in range(n_transactions):
                day = random.randint(1, 28)
                date = month.replace(day=day)
                units = max(1, int(np.random.normal(25, 8) * seasonal * region_factor * trend))
                unit_price = base_price[product] * np.random.uniform(0.92, 1.08)
                revenue = round(units * unit_price, 2)
                rows.append({
                    "Date": messy_date(date),
                    "Region": random.choice(REGION_VARIANTS[region]),
                    "Product_Line": product,
                    "Salesperson": random.choice(SALESPEOPLE),
                    "Units_Sold": units,
                    "Unit_Price": round(unit_price, 2),
                    "Revenue": messy_currency(revenue),
                })

df_sales = pd.DataFrame(rows)

# Inject missing values (~6% of Units_Sold, ~4% of Revenue)
miss_idx = df_sales.sample(frac=0.06, random_state=1).index
df_sales.loc[miss_idx, "Units_Sold"] = np.nan
miss_idx2 = df_sales.sample(frac=0.04, random_state=2).index
df_sales.loc[miss_idx2, "Revenue"] = np.nan

# Inject duplicates (~3%)
dupes = df_sales.sample(frac=0.03, random_state=3)
df_sales = pd.concat([df_sales, dupes], ignore_index=True)

# Inject a few outlier / bad rows (data entry errors)
bad_rows = pd.DataFrame([
    {"Date": "2024-06-15", "Region": "North", "Product_Line": "Software", "Salesperson": "A. Sharma",
     "Units_Sold": -5, "Unit_Price": 1200, "Revenue": -6000},
    {"Date": "2025-03-10", "Region": "East", "Product_Line": "Hardware", "Salesperson": "N. Verma",
     "Units_Sold": 9999, "Unit_Price": 800, "Revenue": 7999200},
])
df_sales = pd.concat([df_sales, bad_rows], ignore_index=True)
df_sales = df_sales.sample(frac=1, random_state=7).reset_index(drop=True)
df_sales.to_csv("raw_data/sales_raw.csv", index=False)

# ---------------- EXPENSE DATA ----------------
rows = []
base_amount = {
    "Sales": 55000, "Marketing": 85000, "R&D": 140000, "Operations": 65000, "Admin": 48000
}
for i, month in enumerate(months):
    exp_trend = 1 + 0.006 * i  # expenses grow slower than revenue -> margin should improve slightly over time
    for dept in DEPARTMENTS:
        n_entries = np.random.randint(3, 6)
        for _ in range(n_entries):
            day = random.randint(1, 28)
            date = month.replace(day=day)
            category = random.choice(EXPENSE_CATEGORIES[dept])
            amount = round(base_amount[dept] / 3 * exp_trend * np.random.uniform(0.7, 1.4), 2)
            rows.append({
                "Date": messy_date(date),
                "Department": random.choice(DEPT_VARIANTS[dept]),
                "Category": category,
                "Amount": messy_currency(amount),
                "Description": random.choice(["Q" + str((date.month - 1) // 3 + 1) + " spend", "", "vendor payment", "internal"]),
            })

df_exp = pd.DataFrame(rows)

miss_idx = df_exp.sample(frac=0.05, random_state=4).index
df_exp.loc[miss_idx, "Amount"] = np.nan
miss_idx2 = df_exp.sample(frac=0.08, random_state=5).index
df_exp.loc[miss_idx2, "Description"] = np.nan

dupes = df_exp.sample(frac=0.025, random_state=6)
df_exp = pd.concat([df_exp, dupes], ignore_index=True)

bad_rows = pd.DataFrame([
    {"Date": "2024-09-20", "Department": "Marketing", "Category": "Events", "Amount": -1500, "Description": "refund error"},
    {"Date": "2025-11-05", "Department": "R&D", "Category": "Salaries", "Amount": 250000, "Description": "data entry error"},
])
df_exp = pd.concat([df_exp, bad_rows], ignore_index=True)
df_exp = df_exp.sample(frac=1, random_state=8).reset_index(drop=True)
df_exp.to_csv("raw_data/expenses_raw.csv", index=False)

print(f"Sales raw rows: {len(df_sales)}  |  Expense raw rows: {len(df_exp)}")
print("Sample sales dtypes/messiness:")
print(df_sales.head(6).to_string())
