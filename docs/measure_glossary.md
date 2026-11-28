# Measure glossary

All measures live in the measure table `_Measures` (29 in total). Every measure counts only **valid orders** (status not `canceled` or `unavailable`). Ratios are divided safely, so a zero denominator shows blank, not an error.

## Core

| Measure | What it shows |
|---|---|
| `Total Revenue` | Sum of item prices for valid orders; freight excluded. |
| `Orders` | Number of valid orders (an order with several items counts once). |
| `AOV` | Average order value: revenue divided by orders. |
| `Revenue PM` | Revenue of the previous month. A building block; no page uses it. |
| `MoM %` | Revenue change against the previous month. No page uses it. |
| `Revenue PY` | Revenue for the same period one year earlier. |
| `YoY %` | Revenue change against the same period one year earlier. |
| `Late Delivery %` | Share of delivered orders that arrived after the estimated date. |
| `Avg Delivery Days` | Average days from purchase to delivery, over delivered orders. |
| `Avg Review Score` | Average review score (1 to 5). |
| `Customers` | Number of distinct customers in the current selection. |
| `Repeat Customers` | Customers who bought more than once within the selected period. |
| `Repeat Customer %` | Repeat customers as a share of customers, within the selected period (not lifetime). |
| `Revenue Rank by Category` | Rank of a category by revenue. No page uses it. |
| `Running Total` | Cumulative revenue over time. No page uses it. |

## Comparison with last year

`Revenue vs PY`, `Orders vs PY`, `AOV vs PY`, `Late % vs PY (pp)` and `Review vs PY` give the change against the same period one year earlier (the late rate in percentage points). They show **blank unless exactly one year is selected**, so a blank "vs PY" line on a card means no single year is chosen. They appear under each KPI card on the Executive Summary.

## Sellers

| Measure | What it shows |
|---|---|
| `Seller Orders` | Valid orders containing the seller's items. |
| `Seller Late %` | Late-delivery share for the seller's orders. |
| `Seller Avg Review` | Average review score for the seller's orders. |

The seller table and scatter on the Operations page apply a minimum of 30 seller orders.

## Customer cohorts

A cohort is the group of customers whose first valid order fell in the same month. `Months Since First` counts the months from that first order.

| Measure | What it shows |
|---|---|
| `Cohort Size` | Customers in the cohort, leaving out the 1,106 customers with no valid order. |
| `Retention %` | Customers who ordered in month N divided by the full cohort size. Kept as a backup: its Total row reads too low for later months, because it includes cohorts too young to have reached that month. |
| `Retention % (Eligible)` | Same, but month N is divided only by cohorts old enough to have reached it, measured to the last date in the data. Kept as a backup. |
| `Retention % (Aug cutoff)` | The measure the cohort matrix uses. It cuts both the customers and the cohort size at August 2018, the last complete month, so a cell that would need September 2018 or later is blank. The cutoff is fixed in the measure, so it does not move if the data is refreshed. |

## Report helpers

| Measure | What it shows |
|---|---|
| `Late % (100+ Orders)` | The late-delivery share, shown only for categories with at least 100 orders. It drives the "Late Delivery % by Category" chart. The minimum sits inside the measure so the Top 10 is chosen only from categories with enough orders; with a separate filter, the Top 10 was picked first and most of it was then removed. |
| `No Data Message` | Text for the card that explains an empty selection ("No data for this selection..."). It returns a space when there is data, so the card is invisible in the normal view. |

## How filters reach the measures

Product and seller selections reach `fact_order_items` but not `fact_orders`, which sits on the "one" side of that link. `Orders`, `Late Delivery %`, `Avg Review Score` and the three seller measures therefore set the link between the two tables to filter in both directions inside the measure, so a category or seller selection reaches them. `Total Revenue` sums from `fact_order_items` and needs no such step. The model's relationships stay single direction.

## Notes

- The "vs PY" measures give very large percentages for 2017 against 2016, because 2016 holds only September to December. The headline comparison is 2018 against the same months of 2017.