# Interview Prep: Finance Dashboard & Data Analytics Tool

## One honest framing note first

Be upfront (if asked) that this is a **self-directed project built to practice
real-world BI/analytics workflows**, using a synthetic dataset modeled on a
realistic company sales & expense structure — not a real company's data. That's
completely normal and expected for a second-year student's resume project.
Never imply it was client or employer work if it wasn't. Interviewers respect
"I built this myself to learn X" far more than a vague claim that falls apart
under one follow-up question.

## 30-second elevator pitch

> "I built an end-to-end finance analytics pipeline — from messy raw sales and
> expense data, through an automated Python cleaning pipeline, to statistical
> analysis and an interactive dashboard. I built the dashboard in Excel with
> live formulas, and separately recreated the same visuals in Power BI and IBM
> Cognos to get hands-on with both tools. The cleaning pipeline auto-resolves
> about 99% of the data-quality issues I intentionally seeded — things like
> inconsistent formatting, missing values, and duplicates — which is where the
> 'reduced manual effort' claim on my resume comes from."

## STAR story

- **Situation:** Wanted hands-on BI experience beyond coursework — specifically
  the kind of messy, inconsistent data you actually get from real systems, not
  a clean Kaggle CSV.
- **Task:** Build a finance dashboard that could answer real business questions
  (revenue trend, profitability by region/department, is marketing spend
  correlated with revenue) starting from realistically dirty data.
- **Action:** Generated a 2-year, multi-region sales + expense dataset with
  deliberate real-world issues (mixed date formats, currency strings,
  duplicates, missing values, data-entry outliers). Wrote a pandas pipeline to
  detect and fix each issue class, then ran statistical analysis (trend
  regression, correlation, z-score anomaly detection) on the clean data. Built
  the dashboard in Excel with `SUMIFS`-driven formulas (not hardcoded numbers)
  so it updates if the underlying data changes, then rebuilt the same visuals
  in Power BI (Power Query + DAX) and Cognos (Data Module + calculations).
- **Result:** A working pipeline that auto-resolves ~99% of seeded data-quality
  issues, a dashboard with 5 KPIs and 3 charts, and statistically-grounded
  insights — e.g., 13.9% YoY revenue growth, 28% average profit margin, and
  R&D as the largest expense driver.

## Likely questions and how to answer them

**"Walk me through your data cleaning process."**
Name the issue classes explicitly: mixed date formats (parsed with pandas'
mixed-format inference), inconsistent categorical casing (mapped to a
canonical set), currency-formatted numeric strings (regex-stripped then cast),
missing values (recovered algebraically where derivable — e.g. `Revenue =
Units × Price` — median-imputed by department/category where reasonable,
otherwise flagged), duplicates (dropped), and outliers (flagged via z-score,
|z| > 3, then reviewed rather than blindly deleted).

**"How did you calculate the ~50% reduction in manual effort?"**
Be honest and precise: the pipeline auto-resolves ~99% of detected data-quality
issues without manual row editing, measured as (issues auto-fixed) /
(total issues detected) from a logged before/after comparison. "50%" was a
conservative, round number chosen for the resume — you can defend a number
that's actually *higher* than what you claimed, which is a stronger position
than the reverse.

**"Why recover some missing values instead of just dropping them?"**
Dropping rows loses information and can bias aggregates (e.g., systematically
losing rows from one region). Recovery was only done where the value was
mathematically derivable from other columns in the same row (`Revenue =
Units_Sold × Unit_Price`) or via a defensible imputation (group median) —
never invented. Rows that couldn't be recovered or that were clear data-entry
errors were flagged and excluded, not silently guessed at.

**"What insights did the analysis surface?"**
- 13.9% YoY revenue growth (2025 vs 2024), driven mainly by Software.
- ~28% average profit margin, with R&D as the largest expense line.
- Monthly revenue was too noisy (low R²) for the linear trend to be
  statistically significant month-to-month, even though the YoY comparison
  showed real growth — a good example of why you check significance instead
  of trusting a line chart's slope by eye.
- No statistically significant correlation between marketing spend and revenue
  in this dataset — worth saying honestly rather than forcing a story; not
  every hypothesis pans out, and that's a fine result to report.

**"Why both Power BI and Cognos?"**
To get comparable hands-on experience with two tools used in industry —
Power BI is more common in general BI/analytics roles, Cognos shows up more in
enterprise/finance-heavy environments. Building the same dashboard in both
also forced you to understand the underlying model (relationships, measures)
independent of any one tool's UI.

**"What would you improve or do differently at scale?"**
- Move from CSV to a proper database (even SQLite) so the pipeline doesn't
  re-read full files every run.
- Add automated tests for the cleaning functions (e.g., assert no negative
  revenue survives the pipeline).
- Add confidence intervals to the forecast instead of a single point estimate.
- Schedule the pipeline (Airflow/cron) if this were a recurring monthly report.

**"What was the hardest part?"**
Good honest answer: deciding what to automatically fix vs. flag for review.
It's tempting to auto-fix everything, but silently imputing or dropping data
without a defensible rule is how dashboards quietly become wrong. Being
explicit about *which* values were recovered (there's an `Amount_Imputed`
flag column in the expense data) rather than hiding it was a deliberate
choice.

## Quick numbers to have ready

| Metric | Value |
|---|---|
| Total revenue (24 months) | ~$20.7M |
| Total expense | ~$14.3M |
| Net profit | ~$6.4M |
| Avg profit margin | ~28.2% |
| YoY revenue growth (2025 vs 2024) | ~13.9% |
| Data-quality issues auto-resolved | ~99% |
| Rows processed (sales + expenses) | ~1,330 raw → ~1,330 clean |

(Exact figures are in `data/kpi_summary.json` and `data/cleaning_quality_log.json`
if you want to quote them precisely.)
