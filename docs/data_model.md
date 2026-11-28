# Data model

How the Olist dashboard loads, shapes and relates its data. Counts are from the Power BI Data view.

## Load path

The nine Kaggle CSVs are read through Power Query:

- A parameter `DataPath` holds the folder of raw files (with a trailing backslash).
- A function `fnReadCsv(fileName)` reads one file from that folder.
- Two helper queries, `stg_customers` and `stg_orders`, have loading switched off. They only prepare data for the tables below.

`dim_date` and the measure table (`_Measures`) are created inside Power BI, not loaded from files.

## Schema

```
dim_date ──┐
           ▼
dim_customer ──► fact_orders ◄── fact_order_items ──► dim_product
                                         │
                                         ▼
                                    dim_seller
```

Arrows point from the "one" side to the "many" side.

## Relationships

All five are many-to-one with a single filter direction (the dimension filters the fact table).

| From (many) | To (one) |
|---|---|
| `fact_orders[purchase_date]` | `dim_date[Date]` |
| `fact_orders[customer_unique_id]` | `dim_customer[customer_unique_id]` |
| `fact_order_items[order_id]` | `fact_orders[order_id]` |
| `fact_order_items[product_id]` | `dim_product[product_id]` |
| `fact_order_items[seller_id]` | `dim_seller[seller_id]` |

`dim_date` connects only to `fact_orders`.

**Consequence of single direction.** A filter on product or seller reaches `fact_order_items` but not `fact_orders`, which sits on the "one" side of that link. Measures that count orders, late deliveries or reviews therefore use `CROSSFILTER(fact_order_items[order_id], fact_orders[order_id], BOTH)` so that a category or seller selection reaches them. This applies to `Orders`, `Late Delivery %`, `Avg Review Score` and the three seller measures. Revenue is summed from `fact_order_items`, so it needs no such rule. The relationships themselves stay single direction.

## Tables

### `fact_orders` (one order, 99,441 rows)

`order_id`, `customer_unique_id`, `order_status`, `purchase_date`, `is_valid_order`, `is_delivered`, `delivery_days`, `is_late`, `review_score`, plus two calculated columns:

- `Months Since First`: months between the customer's first order and this order. A few orders have negative values (-16 to -1); they have no retention value and do not appear in the cohort matrix. The likely cause is canceled or unavailable orders placed before the customer's first valid order.
- `Customer Type`: `"New"` if the order was placed on the customer's first-order day, otherwise `"Repeat"`. It labels **orders, not customers**, so a second order on the first day also counts as "New".

`delivery_days` and `is_late` are blank (not zero) for orders that were not delivered. The review score is the latest review per order (by answer timestamp), kept only when it is between 1 and 5.

### `fact_order_items` (one item, 112,650 rows)

`order_id`, `order_item_id`, `product_id`, `seller_id`, `price`, `freight_value`.

### `dim_customer` (one person, 96,096 rows)

City and state of the customer's most recent order, `customer_unique_id`, and fields computed in Power Query from valid orders only: `first_order_date`, `last_order_date`, `frequency`, `monetary`, `recency_days`, `cohort_month` and `rfm_segment`.

- 1,106 customers have no valid order, so their `cohort_month` and `rfm_segment` are blank. The remaining 94,990 customers are the base for segments and cohorts.
- Recency is measured from the last purchase date in the data, not from today.
- Cohort and segment columns are calculated in Power Query (not DAX) to avoid circular dependencies. To change segment rules, edit this table's M code.

**RFM segments** (rule-based; the thresholds are my assumptions, not derived from the data):

| Segment | Rule |
|---|---|
| Loyal | 2+ orders, last order within 180 days |
| At Risk | 2+ orders, last order older than 180 days |
| High-Value Recent | 1 order, within 180 days, spend of R$ 200 or more |
| Recent One-time | 1 order, within 180 days |
| Lapsed One-time | 1 order, older than 180 days |

### `dim_product` (one product, 32,951 rows)

`product_id`, `category` (English name from the translation file; the Portuguese name if there is no translation; otherwise "Unknown"; underscores replaced and proper case), `product_weight_g`.

### `dim_seller` (one seller, 3,095 rows)

The seller columns from the source, plus a calculated column `Seller Label` ("S-" followed by the first six characters of `seller_id`), used so sellers can be shown readably.

### `dim_date` (one day, 1,021 rows)

Built with DAX `CALENDAR` from 1 January of the first sale year to the last purchase date (not to 31 December, so the comparison "2018 against the same period of 2017" is like for like). Marked as the date table. Month is sorted by month number and weekday by weekday number.

## Business rules

- **Valid order:** status is not `canceled` and not `unavailable`. Every measure filters on `is_valid_order`.
- **Revenue:** sum of item `price`; freight is excluded.
- **Late-delivery rate:** late orders divided by delivered orders.
- **Orders count** is the distinct count of `order_id`, so an order with several items counts once.

## Known data limits

- 2016 holds only September to December, and September and October 2018 are sparse. Time charts therefore stop at August 2018 and start in January 2017, and year-over-year change for 2017 against 2016 is not meaningful.
- Orders total 98,207 valid orders against 99,441 in the file; the 1,234 difference is most likely canceled plus unavailable orders.
- Source identifiers for products and sellers are anonymised hashes.