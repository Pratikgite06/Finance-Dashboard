[README.md](https://github.com/user-attachments/files/29850280/README.md)
# Finance Dashboard & Data Analytics Tool

A company sales & expense P&L pipeline: messy raw data → automated Python cleaning →
statistical analysis → interactive Excel dashboard, with steps to rebuild the same
visuals in Power BI and IBM Cognos.

## What's in here

```
raw_data/     sales_raw.csv, expenses_raw.csv        <- intentionally messy, simulates real exports
data/         cleaned CSVs + kpi_summary.json          <- pipeline output
              cleaning_quality_log.json                <- before/after data-quality metrics
scripts/
  01_generate_raw_data.py   builds the synthetic messy dataset (24 months, 4 regions, 5 departments)
  02_clean_pipeline.py      the actual cleaning/transformation pipeline
  03_analysis.py            statistical analysis: trend, correlation, forecast, anomalies
  04_build_dashboard.py     builds the Excel dashboard from clean data
```

Run order: `01 → 02 → 03 → 04` (each script reads the previous step's output).

```bash
pip install pandas numpy scipy openpyxl
python scripts/01_generate_raw_data.py
python scripts/02_clean_pipeline.py
python scripts/03_analysis.py
python scripts/04_build_dashboard.py
```

## The cleaning pipeline — what it actually fixes

| Issue | Example in raw data | Fix applied |
|---|---|---|
| Mixed date formats | `2024-01-15`, `15/01/2024`, `15-Jan-2024` | Parsed to a single `datetime` type |
| Inconsistent text casing | `north`, `NORTH`, ` North` | Mapped to a canonical label set |
| Currency-formatted strings | `"$14,643.82"`, `"11805 "` | Stripped symbols/commas, cast to float |
| Missing values | ~6% of `Units_Sold`, ~4% of `Revenue` | Recovered algebraically where derivable (`Revenue = Units × Price`), otherwise flagged |
| Duplicate rows | ~3% of rows | Detected and removed |
| Data-entry errors / outliers | e.g. `Units_Sold = 9999`, negative revenue | Flagged via z-score (\|z\| > 3) and removed from the clean set |

**On the resume's "~50% reduction in manual effort":** the pipeline auto-resolves
roughly **99% of detected data-quality issues** (see `data/cleaning_quality_log.json`)
without any manual row editing. Treat "~50%" as the conservative, defensible number
for your resume/interview — the real number is higher, but 50% is safer to state
and easy to justify if pressed (see `INTERVIEW_PREP.md`).

## Statistical analysis — what it computes

- Monthly revenue/expense/profit trend + YoY growth
- Linear regression on monthly revenue (slope, R², p-value) → 3-month forecast
- Revenue by region and product line, expense by department and category
- Pearson correlation between marketing spend and revenue
- Anomaly detection on monthly net profit (z-score)
- Expense volatility (coefficient of variation) by department

Full output: `data/kpi_summary.json`.

## Excel dashboard

`finance_dashboard.xlsx` (in the parent folder) has 5 sheets: raw data sample,
clean sales data, clean expense data, a formula-driven monthly summary (`SUMIFS`,
no hardcoded values), and a KPI Dashboard sheet with 5 KPI cards and 3 charts
(revenue vs. expense trend, revenue by region, expense share by department).

---

## Rebuilding this in Power BI Desktop

1. **Get Data → Text/CSV** and import `raw_data/sales_raw.csv` and
   `raw_data/expenses_raw.csv` directly (import the *raw* files here — doing the
   cleaning inside Power Query is a stronger demo than importing pre-cleaned data).
2. In **Power Query Editor**, for the Sales table:
   - `Transform → Format → Trim` and `Capitalize Each Word` on `Region`
   - Select `Date` column → `Transform → Date → Parse using locale` (or split into
     multiple parsing steps if formats vary — use `Add Column → Custom Column` with
     `Date.FromText` wrapped in `try...otherwise` to catch multiple formats)
   - Select `Revenue` → `Transform → Replace Values` to strip `$` and `,`, then
     `Transform → Data Type → Decimal Number`
   - `Home → Remove Rows → Remove Duplicates`
   - `Home → Remove Rows → Remove Errors` (after the type conversions above)
   - Filter out negative/outlier rows: `Revenue` column → **Number Filters → Less Than** 0 → remove
   - Repeat the equivalent steps for the Expenses table (`Department`, `Amount`)
3. **Close & Apply**.
4. In **Model view**, both tables need a `Month` column
   (`Add Column → Custom Column`: `Date.StartOfMonth([Date])`) — then create a
   relationship between Sales[Month] and Expenses[Month] (or better, build a
   separate Date dimension table and relate both to it).
5. **Add DAX measures** (Modeling → New Measure):
   ```
   Total Revenue = SUM(Sales[Revenue])
   Total Expense = SUM(Expenses[Amount])
   Net Profit = [Total Revenue] - [Total Expense]
   Profit Margin % = DIVIDE([Net Profit], [Total Revenue])
   YoY Revenue Growth = 
     VAR CurrYear = CALCULATE([Total Revenue], YEAR(Sales[Date]) = 2025)
     VAR PrevYear = CALCULATE([Total Revenue], YEAR(Sales[Date]) = 2024)
     RETURN DIVIDE(CurrYear - PrevYear, PrevYear)
   ```
6. **Build the visuals** on the report canvas:
   - Line chart: `Month` on axis, `Total Revenue` and `Total Expense` as values
   - Clustered bar chart: `Region` on axis, `Total Revenue` as value
   - Donut chart: `Department` as legend, `Total Expense` as value
   - Card visuals for each KPI measure above
   - Add a **Slicer** on `Year` and `Region` so the dashboard is interactive —
     this is the one thing Excel can't easily do, worth highlighting in interviews
7. Format with a consistent theme (View → Themes) to match the Excel version.

## Rebuilding this in IBM Cognos Analytics

1. **Upload Files** (or connect a data server if you have one) and upload the two
   clean CSVs from `data/` (Cognos's upload flow is less flexible than Power
   Query for transformations, so clean the data with the Python pipeline first).
2. **New → Data Module**: add both uploaded files as query subjects, then use
   **Relationship** view to join Sales and Expenses on a shared `Month` field.
3. In the Data Module, add **calculations**: right-click → New Calculation for
   `Net Profit` (`[Revenue] - [Amount]`) and `Profit Margin %`
   (`[Net Profit] / [Revenue]`). Save the module.
4. **New → Dashboard**, choose a template, and drag the Data Module in as the
   source.
5. Add visualizations by dragging fields onto the canvas:
   - **Line chart**: `Month` (x-axis) vs `Revenue` and `Amount` (measures)
   - **Column chart**: `Region` vs `Revenue`
   - **Pie chart**: `Department` vs `Amount`
   - **Summary/KPI widgets** for the same totals as the Excel KPI cards
6. Use the **Filters** panel to add interactive controls (Year, Region), and
   save/share the dashboard.

Take screenshots of both once built — those, alongside `finance_dashboard.xlsx`,
are what you show in the interview or attach to your portfolio/resume link.
