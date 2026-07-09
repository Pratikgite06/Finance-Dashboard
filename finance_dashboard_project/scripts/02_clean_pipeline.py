"""
Automated data cleaning & transformation pipeline.
Fixes: inconsistent casing, mixed date formats, currency-formatted strings,
missing values (recovered where derivable, imputed where reasonable, flagged
otherwise), duplicates, and invalid/outlier rows.
Tracks before/after quality metrics to quantify manual-effort reduction.
"""
import pandas as pd
import numpy as np
import json

REGION_MAP = {"north": "North", "nort": "North", "south": "South", "east": "East", "west": "West"}
DEPT_MAP = {"sales": "Sales", "marketing": "Marketing", "mktg": "Marketing",
            "r&d": "R&D", "r & d": "R&D", "rnd": "R&D", "operations": "Operations",
            "ops": "Operations", "admin": "Admin", "administration": "Admin"}

def clean_text_map(series, mapping):
    return series.astype(str).str.strip().str.lower().map(mapping).fillna(series)

def parse_mixed_dates(series):
    return pd.to_datetime(series.astype(str).str.strip(), format="mixed", dayfirst=False, errors="coerce")

def clean_currency(series):
    cleaned = (series.astype(str)
               .str.replace(r"[\$,]", "", regex=True)
               .str.strip())
    return pd.to_numeric(cleaned, errors="coerce")

quality_log = {"sales": {}, "expenses": {}}

# ---------------- SALES ----------------
raw = pd.read_csv("raw_data/sales_raw.csv")
n_raw = len(raw)

issues_before = {
    "missing_units": int(raw["Units_Sold"].isna().sum()),
    "missing_revenue": int(raw["Revenue"].isna().sum() if raw["Revenue"].dtype != object
                            else raw["Revenue"].astype(str).str.strip().eq("nan").sum()),
    "duplicate_rows": int(raw.duplicated().sum()),
    "inconsistent_region_casing": int((raw["Region"].astype(str).str.strip() != raw["Region"].astype(str).str.strip().str.title()).sum()),
}

df = raw.copy()
df["Date"] = parse_mixed_dates(df["Date"])
df["Region"] = clean_text_map(df["Region"], REGION_MAP)
df["Revenue"] = clean_currency(df["Revenue"])
df["Units_Sold"] = pd.to_numeric(df["Units_Sold"], errors="coerce")
df["Unit_Price"] = pd.to_numeric(df["Unit_Price"], errors="coerce")

before_dupes = len(df)
df = df.drop_duplicates()
duplicates_removed = before_dupes - len(df)

# Recover Revenue from Units_Sold * Unit_Price where Revenue missing but recoverable
recoverable = df["Revenue"].isna() & df["Units_Sold"].notna() & df["Unit_Price"].notna()
n_recovered_revenue = int(recoverable.sum())
df.loc[recoverable, "Revenue"] = df.loc[recoverable, "Units_Sold"] * df.loc[recoverable, "Unit_Price"]

# Recover Units_Sold from Revenue / Unit_Price where possible
recoverable_units = df["Units_Sold"].isna() & df["Revenue"].notna() & df["Unit_Price"].notna()
n_recovered_units = int(recoverable_units.sum())
df.loc[recoverable_units, "Units_Sold"] = (df.loc[recoverable_units, "Revenue"] / df.loc[recoverable_units, "Unit_Price"]).round()

# Remove invalid rows: negative values, missing Date, or unrecoverable nulls
invalid_mask = (
    (df["Revenue"] < 0) | (df["Units_Sold"] < 0) | df["Date"].isna() |
    df["Revenue"].isna() | df["Units_Sold"].isna()
)
# Outlier flag: revenue > 3 std dev from mean (data-entry error, e.g. 9999 units)
z = (df["Revenue"] - df["Revenue"].mean()) / df["Revenue"].std()
outlier_mask = z.abs() > 3
rows_removed = df[invalid_mask | outlier_mask]
n_removed = len(rows_removed)
df_clean = df[~(invalid_mask | outlier_mask)].reset_index(drop=True)

df_clean["Revenue"] = df_clean["Revenue"].round(2)
df_clean = df_clean.sort_values("Date").reset_index(drop=True)
df_clean.to_csv("data/sales_clean.csv", index=False)

total_issues_sales = (issues_before["missing_units"] + issues_before["missing_revenue"]
                       + issues_before["duplicate_rows"] + issues_before["inconsistent_region_casing"] + 2)
auto_fixed_sales = n_recovered_revenue + n_recovered_units + duplicates_removed + issues_before["inconsistent_region_casing"]

quality_log["sales"] = {
    "raw_rows": n_raw, "clean_rows": len(df_clean),
    "issues_detected": total_issues_sales,
    "auto_fixed": auto_fixed_sales,
    "flagged_for_removal": n_removed,
    "duplicates_removed": duplicates_removed,
    "revenue_values_recovered": n_recovered_revenue,
    "units_values_recovered": n_recovered_units,
}

# ---------------- EXPENSES ----------------
raw_e = pd.read_csv("raw_data/expenses_raw.csv")
n_raw_e = len(raw_e)

issues_before_e = {
    "missing_amount": int(raw_e["Amount"].isna().sum() if raw_e["Amount"].dtype != object
                           else raw_e["Amount"].astype(str).str.strip().eq("nan").sum()),
    "duplicate_rows": int(raw_e.duplicated().sum()),
    "inconsistent_dept_casing": int((raw_e["Department"].astype(str).str.strip() != raw_e["Department"].astype(str).str.strip().str.title()).sum()),
}

dfe = raw_e.copy()
dfe["Date"] = parse_mixed_dates(dfe["Date"])
dfe["Department"] = clean_text_map(dfe["Department"], DEPT_MAP)
dfe["Amount"] = clean_currency(dfe["Amount"])
dfe["Description"] = dfe["Description"].fillna("Not specified")

before_dupes_e = len(dfe)
dfe = dfe.drop_duplicates()
duplicates_removed_e = before_dupes_e - len(dfe)

# Impute missing Amount using department+category median (defensible, flagged)
dfe["Amount_Imputed"] = False
med = dfe.groupby(["Department", "Category"])["Amount"].transform("median")
missing_amt = dfe["Amount"].isna()
n_imputed = int(missing_amt.sum())
dfe.loc[missing_amt, "Amount_Imputed"] = True
dfe.loc[missing_amt, "Amount"] = med[missing_amt]

# Remove invalid: negative amounts, missing dates, or amounts still null
z_e = (dfe["Amount"] - dfe["Amount"].mean()) / dfe["Amount"].std()
invalid_mask_e = (dfe["Amount"] < 0) | dfe["Date"].isna() | dfe["Amount"].isna()
outlier_mask_e = z_e.abs() > 3
n_removed_e = int((invalid_mask_e | outlier_mask_e).sum())
dfe_clean = dfe[~(invalid_mask_e | outlier_mask_e)].reset_index(drop=True)

dfe_clean["Amount"] = dfe_clean["Amount"].round(2)
dfe_clean = dfe_clean.sort_values("Date").reset_index(drop=True)
dfe_clean.to_csv("data/expenses_clean.csv", index=False)

total_issues_exp = (issues_before_e["missing_amount"] + issues_before_e["duplicate_rows"]
                     + issues_before_e["inconsistent_dept_casing"] + 2)
auto_fixed_exp = n_imputed + duplicates_removed_e + issues_before_e["inconsistent_dept_casing"]

quality_log["expenses"] = {
    "raw_rows": n_raw_e, "clean_rows": len(dfe_clean),
    "issues_detected": total_issues_exp,
    "auto_fixed": auto_fixed_exp,
    "flagged_for_removal": n_removed_e,
    "duplicates_removed": duplicates_removed_e,
    "amount_values_imputed": n_imputed,
}

# ---------------- SUMMARY ----------------
total_issues = total_issues_sales + total_issues_exp
total_auto_fixed = auto_fixed_sales + auto_fixed_exp
pct_auto_resolved = round(100 * total_auto_fixed / total_issues, 1)

quality_log["overall"] = {
    "total_issues_detected": total_issues,
    "total_auto_fixed": total_auto_fixed,
    "pct_issues_auto_resolved": pct_auto_resolved,
    "note": "Manual effort reduction estimated from the share of data-quality issues "
            "(missing values, duplicates, inconsistent formatting) resolved automatically "
            "vs. requiring manual row-by-row review.",
}

with open("data/cleaning_quality_log.json", "w") as f:
    json.dump(quality_log, f, indent=2, default=str)

print(json.dumps(quality_log, indent=2, default=str))
