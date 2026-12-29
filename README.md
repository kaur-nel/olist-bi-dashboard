# Olist E-commerce Dashboard (Power BI)

<div align="left">
  <img src="https://img.shields.io/badge/Power%20BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" alt="Power BI" />
  <img src="https://img.shields.io/badge/DAX-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" alt="DAX" />
  <img src="https://img.shields.io/badge/Power%20Query-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" alt="Power Query" />
  <img src="https://img.shields.io/badge/Tableau-E97627?style=for-the-badge&logo=tableau&logoColor=white" alt="Tableau" />
</div>

An interactive four-page Power BI report on the Olist Brazilian e-commerce dataset: sales, delivery performance, customer retention, and three data-backed recommendations.

**Walkthrough video (60 seconds):** [add Loom link here]
**Report file:** [`powerbi/olist_dashboard.pbix`](powerbi/olist_dashboard.pbix) (open in Power BI Desktop for Windows). The report is not published online, because my college account cannot publish to the web, so the screenshots and the video show it in use.

## What it answers

1. How is revenue trending, and where does it come from (states, categories)?
2. Where and why do deliveries run late, and does lateness hurt reviews?
3. Do customers come back?

## Screenshots

![Executive Summary](images/01-executive-summary.png)
*Executive Summary: KPIs with change against the same period last year, monthly revenue, top categories and states. Year, State and Category filters.*

![Operations](images/02-operations.png)
*Operations: late delivery by state and by category, delivery days by review score, seller table and scatter.*

![Customers](images/03-customers.png)
*Customers: RFM segments, new vs repeat orders, and a cohort retention matrix.*

![Insights](images/04-insights.png)
*Insights: three recommendations, each with its evidence.*

![Filtered view](images/05-interaction.png)
*Filtered to São Paulo and Health Beauty: every number and chart on the page responds.*

## Key findings (2018 unless stated)

- **Growth with a service problem.** For January to August, revenue is up 138.3% and orders up 137.3% on 2017, but the late-delivery rate rose from 4.2% to 9.4%. The Power BI cards show smaller changes (68.3% revenue) because they compare against January to October 2017.
- **Lateness depends more on location than on product.** The ten worst states run at 16.0% to 24.2% late (AL, MA and CE are highest); the ten worst categories run at 9.7% to 13.9%. Only states and categories with 100+ orders are counted.
- **Slow delivery goes with bad reviews.** Orders rated 1 star took 21.4 days on average, orders rated 5 stars 10.1 days. This is an association, not proof that delay alone causes the rating.
- **Few customers return.** 97.0% of customers bought only once, repeat orders are 2.4% of orders, and month-1 retention is about 0.2% to 0.7% per monthly cohort.

## Recommendations

1. Target carrier and fulfilment fixes at the worst-hit states before changing anything product-specific.
2. Send customers a delay notice before an order passes about 16 days (the average for 2-star orders is 16.5 days). The threshold is a suggestion, not a measured breakpoint.
3. Run a re-engagement offer for the 26,770 customers who bought recently but only once (Recent One-time and High-Value Recent segments).

## Tableau version

The Executive Summary can be rebuilt in Tableau Public: [build guide](tableau/build_guide.md), with an export script in `tableau/`.

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle): 9 CSV files, orders from September 2016 to October 2018. The raw files are not in this repository (`data/` is git-ignored); download them from Kaggle to refresh the report.

## Data model

A star schema with one fact table at order level and one at item level, loaded through Power Query.

| Table | Grain | Rows |
|---|---|---|
| `fact_orders` | one order | 99,441 |
| `fact_order_items` | one item in an order | 112,650 |
| `dim_customer` | one person (`customer_unique_id`) | 96,096 |
| `dim_product` | one product | 32,951 |
| `dim_seller` | one seller | 3,095 |
| `dim_date` | one day | 1,021 |

Business rules: a valid order is any order not canceled or unavailable; revenue is the sum of item prices (freight excluded); the review score is the latest review per order; late-delivery rate is late orders divided by delivered orders. Customer segments (RFM) and cohorts are calculated in Power Query. More detail: [`docs/data_model.md`](docs/data_model.md), [`docs/measure_glossary.md`](docs/measure_glossary.md).

## Features

- Year, State and Category slicers (State and Year are synced between Executive Summary and Operations)
- Hover tooltip on the states chart showing that state's monthly revenue
- Page navigator and a Reset Filters button (bookmark)
- Message shown when a filter combination has no data
- Alt text and keyboard order on every page
- Mobile layout for the Executive Summary, previewed in Power BI Desktop only (not tested on a phone)

## Limitations

- **Partial periods.** 2016 holds only September to December, and September and October 2018 are sparse. The monthly revenue line therefore covers January 2017 to August 2018, and the title says so. The 2018 comparisons are against the same months of 2017.
- **Cohorts before January 2017 are left out** of the retention matrix (fewer than 300 customers). Retention is cut off at August 2018, the last complete month.
- **"New" and "Repeat" label orders, not customers.** An order placed on a customer's first-order day counts as "New", even if it is their second order that day.
- **Category order counts overlap.** An order with items from two categories is counted in both, so category counts do not add up to the total.
- **RFM thresholds are my assumptions** (180 days for recency, R$ 200 for high value), not taken from the data.
- **Seller and product identities are anonymised** in the source data, so sellers appear as short codes.
- Findings describe patterns in this dataset; they do not prove causes.

## Repository layout

```
olist-bi-dashboard/
├── powerbi/
│   ├── olist_dashboard.pbix
│   └── theme.json
├── docs/              data model, measure glossary, data dictionary, changelog
├── images/            screenshots used above
└── README.md
```

## How to open it

1. Install Power BI Desktop (Windows) and open `powerbi/olist_dashboard.pbix`. The imported data is stored in the file, so the raw CSVs are not needed to view it.
2. To refresh the data: download the CSVs from Kaggle, then in Power BI go to Transform data > Manage parameters and set `DataPath` to the folder holding them (with a trailing backslash).

## Tools

Power BI Desktop, Power Query (M), DAX.
