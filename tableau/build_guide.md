# Tableau Public: Executive Summary build guide

## 0. Export the extract
```
pip install -r tableau/requirements.txt
python tableau/export_extract.py --data-dir data/raw
```
Output: `data/tableau/olist_exec_summary.csv`. The script prints the KPI values your tiles must show.

## Data dictionary
One row per item of a valid order (status not canceled or unavailable). Eight valid orders have
no items and keep one row with a blank price.

| Column | Type | Meaning |
|---|---|---|
| order_id | text | Order key. Count it distinct |
| order_item_id | number | Item number inside the order |
| purchase_date | date | Purchase date |
| compare_end_date | date | Last day of the last complete month (same on every row) |
| customer_unique_id | text | One person |
| state, state_name, country | text | State on the person's most recent order |
| category | text | English category; "No Items" for orders without items |
| price | number | Item price in BRL, freight excluded |
| is_delivered | 0/1 | Delivered with a delivery date |
| is_late | 0/1/blank | Delivered after the estimate; blank if not delivered |
| delivery_days | number | Purchase to delivery, blank if not delivered |
| review_score | 1-5 | Latest review of the order, repeated on each item row |

## 1. Connect
Text file > the CSV. Check types: both date columns are Date, ids are Text.
Set `state_name` > Geographic Role > State/Province, and `country` > Country/Region.
One flat table, so no relationships are needed.

## 2. Parameter and calculated fields
Parameter **Year**: integer, list 2017 and 2018, current value 2018. Show the control.
Do not also filter on year: that would remove last year's rows.

| Field | Formula |
|---|---|
| Is CY | `YEAR([Purchase Date]) = [Year] AND [Purchase Date] <= [Compare End Date]` |
| Is PY | `YEAR([Purchase Date]) = [Year] - 1 AND [Purchase Date] <= DATEADD('year', -1, [Compare End Date])` |
| Revenue CY | `SUM(IF [Is CY] THEN [Price] END)` |
| Revenue PY | `SUM(IF [Is PY] THEN [Price] END)` |
| Orders CY | `COUNTD(IF [Is CY] THEN [Order Id] END)` |
| Orders PY | `COUNTD(IF [Is PY] THEN [Order Id] END)` |
| AOV CY | `IF [Orders CY] > 0 THEN [Revenue CY] / [Orders CY] END` |
| AOV PY | `IF [Orders PY] > 0 THEN [Revenue PY] / [Orders PY] END` |
| Late % CY | `COUNTD(IF [Is CY] AND [Is Late] = 1 THEN [Order Id] END) / COUNTD(IF [Is CY] AND [Is Delivered] = 1 THEN [Order Id] END)` |
| Late % PY | same with `[Is PY]` |
| Review CY | `AVG({INCLUDE [Order Id] : MIN(IF [Is CY] THEN [Review Score] END)})` |
| Review PY | same with `[Is PY]` |
| Revenue vs PY | `([Revenue CY] - [Revenue PY]) / [Revenue PY]` (repeat for orders and AOV) |
| Late vs PY (pp) | `([Late % CY] - [Late % PY]) * 100` |
| MoM % | `(SUM([Price]) - LOOKUP(SUM([Price]), -1)) / ABS(LOOKUP(SUM([Price]), -1))`, compute along month |
| Orders per customer (CY) | `{FIXED [Customer Unique Id] : COUNTD(IF [Is CY] THEN [Order Id] END)}` |
| Repeat % CY | `COUNTD(IF [Orders per customer (CY)] > 1 THEN [Customer Unique Id] END) / COUNTD(IF [Is CY] THEN [Customer Unique Id] END)` |

Tableau returns null when it divides by zero; format nulls as "n/a" (Format > Pane > Special values).
`FIXED` ignores ordinary filters, so right-click the state and category filters > **Add to Context**.

## 3. Sheets
1. **KPI tiles**: five sheets (Revenue, Orders, AOV, Late %, Review), each with the value and the
   change on Text. Currency format: prefix `R$ `.
2. **Trend (dual axis)**: continuous MONTH(purchase_date) on Columns; SUM(price) and COUNTD(order_id)
   on Rows; right-click the second > Dual Axis. Do not synchronize: the units differ. Filter
   purchase_date to 1 Jan 2017 through 31 Aug 2018. Add MoM % to the tooltip.
3. **Map**: double-click state_name, colour by Revenue CY, filled map.
4. **Top categories**: category by Revenue CY, sorted, filter Top 10 by Revenue CY, exclude "No Items".
5. **Tooltip viz**: a small monthly revenue line. In the map: Tooltip > Insert > Sheets > this sheet.

## 4. Dashboard
Size 1200 x 800. Top: Year control, state and category filters. Row 2: five tiles. Middle: trend and
map. Bottom: categories. Apply the filters to all sheets (Apply to Worksheets > All Using This Data Source).

Actions (Dashboard > Actions):
- **Filter**: source map, run on Select, target tiles, trend and categories; clearing shows all values.
- **Highlight**: source categories, run on Hover, field category.

Empty selections: add a sheet with the text "No data for this selection" behind the charts, or set
each filter's action to show all values when cleared.

## 5. Story
Three story points, one per recommendation in the README: worst-hit states, delay notice before
about 16 days, re-engagement of recent one-time buyers. The third needs the segment counts from
Power BI, because this extract holds no segments; say so in its caption.

## 6. Check, then publish
With Year = 2018 and no filters, the tiles must match the numbers the export script printed.
File > Save to Tableau Public. The extract is about 112k rows, far below the row limit.
Published data can be downloadable: credit Olist (CC BY-NC-SA 4.0 on Kaggle) in the description
and keep the use non-commercial. Then add the link and a screenshot to the README.

## Power BI vs Tableau
| Topic | Power BI (this project) | Tableau |
|---|---|---|
| Model | Star schema, 2 fact and 4 dimension tables | One flat extract at item grain |
| Calculations | DAX measures and filter context | Calculated fields, LOD expressions, table calcs |
| Period comparison | `SAMEPERIODLASTYEAR` on a date table | Year parameter and explicit date conditions |
| Order-level average | Measure over `fact_orders` | `INCLUDE [Order Id]` to avoid counting items twice |
| Sharing | Needs an account allowed to publish to web | Tableau Public, everything is public |
