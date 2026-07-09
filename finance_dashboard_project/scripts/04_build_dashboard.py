import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, BarChart, PieChart, Reference
from openpyxl.utils import get_column_letter

NAVY = "1F3864"
GREY = "F2F2F2"
WHITE_FONT = Font(color="FFFFFFFF", bold=True, name="Arial", size=11)
HEADER_FILL = PatternFill("solid", start_color=NAVY, end_color=NAVY)
BLUE_INPUT = Font(color="0000FF", name="Arial", size=10)
BLACK_FORMULA = Font(color="000000", name="Arial", size=10)
GREEN_LINK = Font(color="008000", name="Arial", size=10)
TITLE_FONT = Font(bold=True, name="Arial", size=16, color=NAVY)
KPI_LABEL = Font(bold=True, name="Arial", size=10, color="595959")
KPI_VALUE = Font(bold=True, name="Arial", size=18, color=NAVY)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

wb = Workbook()

def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = WHITE_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")

def autofit(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

# ---------------- SHEET 1: Raw Data Sample (shows the "before") ----------------
ws_raw = wb.active
ws_raw.title = "Raw Data Sample"
raw_sales = pd.read_csv("raw_data/sales_raw.csv").head(25)
ws_raw["A1"] = "RAW SALES DATA (sample) \u2014 before automated cleaning"
ws_raw["A1"].font = TITLE_FONT
ws_raw.append([])
headers = list(raw_sales.columns)
ws_raw.append(headers)
style_header(ws_raw, 3, len(headers))
for _, r in raw_sales.iterrows():
    ws_raw.append(list(r))
for row in ws_raw.iter_rows(min_row=4, max_row=3 + len(raw_sales), min_col=1, max_col=len(headers)):
    for cell in row:
        cell.font = BLUE_INPUT
        cell.border = BORDER
autofit(ws_raw, [14, 10, 14, 14, 12, 12, 12])
ws_raw["A30"] = "Note: mixed date formats, inconsistent Region casing, currency-formatted strings, and missing values are intentional \u2014 see Clean Data sheets for the automated fix."
ws_raw["A30"].font = Font(italic=True, size=9, color="808080")

# ---------------- SHEET 2: Clean Sales Data ----------------
ws_s = wb.create_sheet("Clean Sales Data")
sales = pd.read_csv("data/sales_clean.csv", parse_dates=["Date"])
headers = ["Date", "Region", "Product_Line", "Salesperson", "Units_Sold", "Unit_Price", "Revenue", "Month"]
ws_s.append(headers)
style_header(ws_s, 1, len(headers))
for i, r in sales.iterrows():
    row = i + 2
    ws_s.cell(row=row, column=1, value=r["Date"].to_pydatetime()).number_format = "yyyy-mm-dd"
    ws_s.cell(row=row, column=2, value=r["Region"])
    ws_s.cell(row=row, column=3, value=r["Product_Line"])
    ws_s.cell(row=row, column=4, value=r["Salesperson"])
    ws_s.cell(row=row, column=5, value=float(r["Units_Sold"]))
    ws_s.cell(row=row, column=6, value=float(r["Unit_Price"])).number_format = "$#,##0.00"
    ws_s.cell(row=row, column=7, value=float(r["Revenue"])).number_format = "$#,##0.00"
    c8 = ws_s.cell(row=row, column=8, value=f"=DATE(YEAR(A{row}),MONTH(A{row}),1)")
    c8.number_format = "yyyy-mm"
    c8.font = BLACK_FORMULA
n_sales = len(sales)
autofit(ws_s, [12, 10, 13, 13, 11, 12, 14, 10])
ws_s.freeze_panes = "A2"

# ---------------- SHEET 3: Clean Expense Data ----------------
ws_e = wb.create_sheet("Clean Expense Data")
exp = pd.read_csv("data/expenses_clean.csv", parse_dates=["Date"])
headers = ["Date", "Department", "Category", "Amount", "Description", "Amount_Imputed", "Month"]
ws_e.append(headers)
style_header(ws_e, 1, len(headers))
for i, r in exp.iterrows():
    row = i + 2
    ws_e.cell(row=row, column=1, value=r["Date"].to_pydatetime()).number_format = "yyyy-mm-dd"
    ws_e.cell(row=row, column=2, value=r["Department"])
    ws_e.cell(row=row, column=3, value=r["Category"])
    ws_e.cell(row=row, column=4, value=float(r["Amount"])).number_format = "$#,##0.00"
    ws_e.cell(row=row, column=5, value=str(r["Description"]))
    ws_e.cell(row=row, column=6, value=bool(r["Amount_Imputed"]))
    c7 = ws_e.cell(row=row, column=7, value=f"=DATE(YEAR(A{row}),MONTH(A{row}),1)")
    c7.number_format = "yyyy-mm"
    c7.font = BLACK_FORMULA
n_exp = len(exp)
autofit(ws_e, [12, 12, 16, 12, 18, 14, 10])
ws_e.freeze_panes = "A2"

# ---------------- SHEET 4: Monthly Summary (formula-driven) ----------------
ws_m = wb.create_sheet("Monthly Summary")
headers = ["Month", "Revenue", "Expense", "Net Profit", "Profit Margin %"]
ws_m.append(headers)
style_header(ws_m, 1, len(headers))
months = pd.date_range("2024-01-01", "2025-12-01", freq="MS")
for i, m in enumerate(months):
    row = i + 2
    mc = ws_m.cell(row=row, column=1, value=m.to_pydatetime())
    mc.number_format = "yyyy-mm"
    mc.font = BLUE_INPUT
    rev = ws_m.cell(row=row, column=2,
        value=f"=SUMIFS('Clean Sales Data'!$G$2:$G${n_sales+1},'Clean Sales Data'!$H$2:$H${n_sales+1},A{row})")
    rev.number_format = "$#,##0"
    rev.font = GREEN_LINK
    expc = ws_m.cell(row=row, column=3,
        value=f"=SUMIFS('Clean Expense Data'!$D$2:$D${n_exp+1},'Clean Expense Data'!$G$2:$G${n_exp+1},A{row})")
    expc.number_format = "$#,##0"
    expc.font = GREEN_LINK
    npf = ws_m.cell(row=row, column=4, value=f"=B{row}-C{row}")
    npf.number_format = "$#,##0"
    npf.font = BLACK_FORMULA
    mgn = ws_m.cell(row=row, column=5, value=f"=IF(B{row}=0,0,D{row}/B{row})")
    mgn.number_format = "0.0%"
    mgn.font = BLACK_FORMULA
autofit(ws_m, [10, 14, 14, 14, 16])
ws_m.freeze_panes = "A2"
last_row = len(months) + 1

# ---------------- SHEET 5: KPI Dashboard ----------------
ws_k = wb.create_sheet("KPI Dashboard")
ws_k["B2"] = "Finance Dashboard & Data Analytics Tool"
ws_k["B2"].font = TITLE_FONT
ws_k["B3"] = "Company Sales & Expense P&L \u2014 FY2024\u2013FY2025"
ws_k["B3"].font = Font(italic=True, size=11, color="808080")

kpi_specs = [
    ("Total Revenue", f"=SUM('Monthly Summary'!B2:B{last_row})", "$#,##0"),
    ("Total Expense", f"=SUM('Monthly Summary'!C2:C{last_row})", "$#,##0"),
    ("Net Profit", f"=SUM('Monthly Summary'!D2:D{last_row})", "$#,##0"),
    ("Avg Profit Margin", f"=AVERAGE('Monthly Summary'!E2:E{last_row})", "0.0%"),
    ("YoY Revenue Growth",
     f"=(SUMPRODUCT(('Monthly Summary'!A2:A{last_row}>=DATE(2025,1,1))*'Monthly Summary'!B2:B{last_row})"
     f"-SUMPRODUCT(('Monthly Summary'!A2:A{last_row}<DATE(2025,1,1))*'Monthly Summary'!B2:B{last_row}))"
     f"/SUMPRODUCT(('Monthly Summary'!A2:A{last_row}<DATE(2025,1,1))*'Monthly Summary'!B2:B{last_row})",
     "0.0%"),
]
col = 2
for label, formula, fmt in kpi_specs:
    lbl = ws_k.cell(row=5, column=col, value=label)
    lbl.font = KPI_LABEL
    val = ws_k.cell(row=6, column=col, value=formula)
    val.font = KPI_VALUE
    val.number_format = fmt
    for r in (5, 6):
        ws_k.cell(row=r, column=col).fill = PatternFill("solid", start_color=GREY, end_color=GREY)
        ws_k.cell(row=r, column=col).border = BORDER
    col += 2
autofit(ws_k, [3, 15, 3, 15, 3, 15, 3, 15, 3, 15])

# --- Chart data tables (formula-driven, small helper tables) ---
ws_k["B9"] = "Revenue by Region"
ws_k["B9"].font = Font(bold=True, size=11, color=NAVY)
regions = ["North", "South", "East", "West"]
ws_k.append([])
row0 = 10
ws_k.cell(row=row0, column=2, value="Region").font = Font(bold=True)
ws_k.cell(row=row0, column=3, value="Revenue").font = Font(bold=True)
for i, reg in enumerate(regions):
    r = row0 + 1 + i
    ws_k.cell(row=r, column=2, value=reg).font = BLUE_INPUT
    f = ws_k.cell(row=r, column=3,
        value=f"=SUMIFS('Clean Sales Data'!$G$2:$G${n_sales+1},'Clean Sales Data'!$B$2:$B${n_sales+1},B{r})")
    f.number_format = "$#,##0"
    f.font = GREEN_LINK

ws_k["E9"] = "Expense by Department"
ws_k["E9"].font = Font(bold=True, size=11, color=NAVY)
depts = ["Sales", "Marketing", "R&D", "Operations", "Admin"]
ws_k.cell(row=row0, column=5, value="Department").font = Font(bold=True)
ws_k.cell(row=row0, column=6, value="Expense").font = Font(bold=True)
for i, d in enumerate(depts):
    r = row0 + 1 + i
    ws_k.cell(row=r, column=5, value=d).font = BLUE_INPUT
    f = ws_k.cell(row=r, column=6,
        value=f"=SUMIFS('Clean Expense Data'!$D$2:$D${n_exp+1},'Clean Expense Data'!$B$2:$B${n_exp+1},E{r})")
    f.number_format = "$#,##0"
    f.font = GREEN_LINK

# --- Charts ---
line = LineChart()
line.title = "Monthly Revenue vs Expense Trend"
line.style = 12
line.y_axis.title = "Amount ($)"
line.x_axis.title = "Month"
data = Reference(ws_m, min_col=2, max_col=3, min_row=1, max_row=last_row)
cats = Reference(ws_m, min_col=1, min_row=2, max_row=last_row)
line.add_data(data, titles_from_data=True)
line.set_categories(cats)
line.width, line.height = 24, 10
ws_k.add_chart(line, "B18")

bar_region = BarChart()
bar_region.title = "Revenue by Region"
bar_region.y_axis.title = "Revenue ($)"
data = Reference(ws_k, min_col=3, min_row=row0, max_row=row0 + len(regions))
cats = Reference(ws_k, min_col=2, min_row=row0 + 1, max_row=row0 + len(regions))
bar_region.add_data(data, titles_from_data=True)
bar_region.set_categories(cats)
bar_region.width, bar_region.height = 14, 10
ws_k.add_chart(bar_region, "B38")

pie_dept = PieChart()
pie_dept.title = "Expense Share by Department"
data = Reference(ws_k, min_col=6, min_row=row0, max_row=row0 + len(depts))
cats = Reference(ws_k, min_col=5, min_row=row0 + 1, max_row=row0 + len(depts))
pie_dept.add_data(data, titles_from_data=True)
pie_dept.set_categories(cats)
pie_dept.width, pie_dept.height = 14, 10
ws_k.add_chart(pie_dept, "J38")

wb.save("outputs/finance_dashboard.xlsx")
print("saved")
