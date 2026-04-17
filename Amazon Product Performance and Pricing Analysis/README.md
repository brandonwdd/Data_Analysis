# Amazon Product Performance and Pricing Analysis

**This project builds an end-to-end product performance scoring and segmentation pipeline for Amazon UK listings, focusing on bestseller behavior, pricing structure, engagement signals, and category-level performance.**

**The analysis shows clear performance separation: bestsellers have much higher average reviews (`6340.62` vs `365.99`) and stronger purchase proxy (`837.31` vs `16.35`), with the highest bestseller rate in the `<10` price bucket. Beyond this headline pattern, the project implements an end-to-end decision workflow across data cleaning, price-bucket and review-quartile segmentation, category-level benchmarking (with volume thresholds), and validation checks using correlation and regression diagnostics. It also produces reproducible chart and CSV evidence outputs to support practical pricing, assortment, and merchandising allocation decisions.**

Dataset source: [Kaggle Amazon UK Products Dataset](https://www.kaggle.com/datasets/asaniczka/amazon-uk-products-dataset)

| File | Rows | Columns | Column examples |
|---|---:|---:|---|
| `amz_uk_processed_data.csv` | 2222742 | 10 | `asin`, `title`, `stars`, `reviews`, `price`, `isBestSeller` |

## Pipeline steps

1. Input setup Place `amz_uk_processed_data.csv` in `data/` and run `python src/main.py`
2. Load Use DuckDB `read_csv_auto` to load raw Amazon listing data
3. Cleaning Cast `price`, `stars`, `reviews`, and `boughtInLastMonth` to numeric types and normalize bestseller flag
4. Feature layer Build `price_bucket` and `review_quartile` features on cleaned data
5. Core analysis Compute bestseller factor comparison, price bucket performance, and category ranking (with minimum volume threshold)
6. Visualization Generate reproducible matplotlib charts from query outputs
7. Reporting Export markdown findings and CSV snapshots for downstream review

## Outputs and evidence

| Metric | Value | Evidence file |
|---|---:|---|
| Total cleaned products | 2222742 | `outputs/reports/amazon_summary.csv` |
| Overall bestseller rate | 0.0027 | `outputs/reports/amazon_summary.csv` |
| Avg reviews (bestseller) | 6340.62 | `outputs/reports/amazon_bestseller_factors.csv` |
| Avg reviews (non-bestseller) | 365.99 | `outputs/reports/amazon_bestseller_factors.csv` |
| Avg bought last month (bestseller) | 837.31 | `outputs/reports/amazon_bestseller_factors.csv` |
| Avg bought last month (non-bestseller) | 16.35 | `outputs/reports/amazon_bestseller_factors.csv` |
| Top price bucket by bestseller rate | `<10` | `outputs/reports/amazon_price_bucket_perf.csv` |
| Top category by bestseller rate (min 1000 products) | `Health & Personal Care` | `outputs/reports/amazon_category_perf.csv` |
| Correlation(price, stars) | -0.1216 | `outputs/reports/amazon_validation.csv` |
| Regression slope stars~log(price) | -0.2796 | `outputs/reports/amazon_validation.csv` |
| Bestseller review lift ratio | 17.32x | `outputs/reports/amazon_validation.csv` |

![Bestseller reviews](outputs/figures/amazon_01_avg_reviews_by_bestseller.png)
![Bestseller rate by price bucket](outputs/figures/amazon_02_bestseller_rate_by_price_bucket.png)
![Category bestseller rate](outputs/figures/amazon_04_top_categories_bestseller_rate.png)
![Stars vs log price regression](outputs/figures/amazon_06_stars_vs_log_price_regression.png)

## Interpretation

- **Bestseller gap:** review volume and purchase proxy are materially higher for bestsellers, so early engagement acquisition is a high-leverage action.
- **Price relationship:** negative slope in `stars ~ log(price)` indicates higher-price SKUs need stronger value signaling to avoid rating pressure.
- **Decision relevance:** category and price-band differences support assortment and pricing policy segmentation rather than one global rule.

## Business Decision

Based on the analysis:
1. Focus merchandising and ad budget on high-performing category and price-band intersections.
2. Prioritize review acceleration for new SKUs because bestseller review lift is large.
3. De-prioritize low-review, low-conversion segments unless margin justifies support.

Estimated Outcome:
- Better conversion efficiency from tighter assortment focus
- Lower campaign waste on low-probability bestseller candidates

## Project directory

| Path | Description |
|---|---|
| `README.md` | Project objective, pipeline, evidence, and file map |
| `data/amz_uk_processed_data.csv` | Raw Amazon UK product listing dataset |
| `sql/analysis.sql` | SQL cleaning, feature creation, and core analysis queries |
| `src/main.py` | End-to-end pipeline runner for analysis, charts, and report export |
| `outputs/figures/amazon_01_avg_reviews_by_bestseller.png` | Bestsellers vs non-bestsellers review comparison |
| `outputs/figures/amazon_02_bestseller_rate_by_price_bucket.png` | Bestseller rate trend across price buckets |
| `outputs/figures/amazon_03_avg_bought_by_price_bucket.png` | Purchase proxy by price segment |
| `outputs/figures/amazon_04_top_categories_bestseller_rate.png` | Top categories ranked by bestseller rate |
| `outputs/figures/amazon_05_bestseller_rate_by_review_quartile.png` | Review-volume quartile impact on bestseller rate |
| `outputs/reports/amazon_report.md` | Business-oriented markdown findings and recommendations |
| `outputs/reports/amazon_bestseller_factors.csv` | Bestseller vs non-bestseller aggregate metrics |
| `outputs/reports/amazon_price_bucket_perf.csv` | Price bucket performance table |
| `outputs/reports/amazon_category_perf.csv` | Category-level performance table |
| `outputs/reports/amazon_review_quartile_perf.csv` | Review quartile segmentation metrics |
| `outputs/reports/amazon_summary.csv` | Overall cleaned dataset summary |
| `outputs/reports/amazon_validation.csv` | Correlation and regression validation metrics |
| `outputs/reports/amazon_top_category_drilldown.csv` | Top-category price-band drill-down table |
