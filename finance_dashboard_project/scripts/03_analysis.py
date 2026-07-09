"""
Statistical analysis on cleaned data: trend/growth analysis, correlation,
linear regression forecast, variance analysis, and anomaly detection.
Outputs a JSON of KPIs/insights consumed by the Excel dashboard build step.
"""
import pandas as pd
import numpy as np
from scipy import stats
import json

sales = pd.read_csv("data/sales_clean.csv", parse_dates=["Date"])
exp = pd.read_csv("data/expenses_clean.csv", parse_dates=["Date"])

sales["Month"] = sales["Date"].dt.to_period("M").dt.to_timestamp()
exp["Month"] = exp["Date"].dt.to_period("M").dt.to_timestamp()

monthly_rev = sales.groupby("Month")["Revenue"].sum().sort_index()
monthly_exp = exp.groupby("Month")["Amount"].sum().sort_index()
monthly = pd.DataFrame({"Revenue": monthly_rev, "Expense": monthly_exp}).fillna(0)
monthly["Net_Profit"] = monthly["Revenue"] - monthly["Expense"]
monthly["Profit_Margin_Pct"] = (monthly["Net_Profit"] / monthly["Revenue"] * 100).round(2)

# YoY growth (Dec 2025 vs Dec 2024, and full-year 2025 vs 2024)
rev_2024 = sales[sales["Date"].dt.year == 2024]["Revenue"].sum()
rev_2025 = sales[sales["Date"].dt.year == 2025]["Revenue"].sum()
yoy_growth_pct = round((rev_2025 - rev_2024) / rev_2024 * 100, 2)

# Trend regression: revenue over time (linear fit), t-stat and R^2 for significance
x = np.arange(len(monthly_rev))
slope, intercept, r_value, p_value, std_err = stats.linregress(x, monthly_rev.values)
forecast_next_3 = [round(intercept + slope * (len(x) + i), 2) for i in range(3)]

# Revenue by region / product line
rev_by_region = sales.groupby("Region")["Revenue"].sum().sort_values(ascending=False).round(2)
rev_by_product = sales.groupby("Product_Line")["Revenue"].sum().sort_values(ascending=False).round(2)

# Expense by department / category
exp_by_dept = exp.groupby("Department")["Amount"].sum().sort_values(ascending=False).round(2)
exp_by_category = exp.groupby("Category")["Amount"].sum().sort_values(ascending=False).round(2)

# Correlation: Marketing spend vs overall Revenue (same month)
mkt_monthly = exp[exp["Department"] == "Marketing"].groupby("Month")["Amount"].sum()
joined = pd.DataFrame({"Marketing_Spend": mkt_monthly, "Revenue": monthly_rev}).dropna()
corr, corr_p = stats.pearsonr(joined["Marketing_Spend"], joined["Revenue"])

# Anomaly detection: months where Net Profit z-score > 2 (unusually high/low)
z_profit = stats.zscore(monthly["Net_Profit"])
anomalous_months = monthly.index[np.abs(z_profit) > 2].strftime("%Y-%m").tolist()

# Expense variance: coefficient of variation by department (volatility indicator)
exp_variance = exp.groupby("Department")["Amount"].agg(["mean", "std"])
exp_variance["CV_pct"] = (exp_variance["std"] / exp_variance["mean"] * 100).round(1)

insights = {
    "total_revenue": round(sales["Revenue"].sum(), 2),
    "total_expense": round(exp["Amount"].sum(), 2),
    "net_profit": round(sales["Revenue"].sum() - exp["Amount"].sum(), 2),
    "avg_profit_margin_pct": round(monthly["Profit_Margin_Pct"].mean(), 2),
    "yoy_revenue_growth_pct_2025_vs_2024": yoy_growth_pct,
    "revenue_trend": {
        "monthly_slope": round(slope, 2),
        "r_squared": round(r_value ** 2, 3),
        "p_value": round(p_value, 5),
        "interpretation": "statistically significant upward trend" if p_value < 0.05 and slope > 0
                           else "no statistically significant trend",
        "next_3_months_forecast": forecast_next_3,
    },
    "revenue_by_region": rev_by_region.to_dict(),
    "revenue_by_product_line": rev_by_product.to_dict(),
    "expense_by_department": exp_by_dept.to_dict(),
    "expense_by_category": exp_by_category.to_dict(),
    "marketing_revenue_correlation": {
        "pearson_r": round(corr, 3),
        "p_value": round(corr_p, 5),
        "interpretation": "moderate-to-strong positive relationship" if corr > 0.5 and corr_p < 0.05
                           else "weak or non-significant relationship",
    },
    "anomalous_months_net_profit": anomalous_months,
    "expense_volatility_by_department_cv_pct": exp_variance["CV_pct"].to_dict(),
}

with open("data/kpi_summary.json", "w") as f:
    json.dump(insights, f, indent=2, default=str)

monthly.reset_index().rename(columns={"index": "Month"}).to_csv("data/monthly_summary.csv", index=False)

print(json.dumps(insights, indent=2, default=str))
