# Amazon Product Performance and Pricing Analysis

## Business Questions
1. What factors are associated with bestseller / high purchase signals?
2. How do `price`, `stars`, `reviews`, and `category` relate to performance?
3. Which categories are more likely to contain high-performing products?

## Methodology
- Load raw CSV with DuckDB and clean numeric fields (`price`, `stars`, `reviews`, `boughtInLastMonth`).
- Build feature layer with `price_bucket` and `review_quartile`.
- Run SQL aggregations for bestseller factors, price segments, category performance, and review-volume tiers.
- Generate reproducible Python visualizations using pandas + matplotlib.

## Key Findings
- Bestsellers have much higher review volume: `6340.62` vs `365.99`.
- Bestsellers also show stronger monthly purchase proxy: `837.31` vs `16.35`.
- Highest-performing price bucket by bestseller rate: `<10` (0.0045).
- Top category (min 1,000 products) by bestseller rate: `Health & Personal Care` (0.0589).
- Overall bestseller rate in cleaned data: `0.0027` across `2,222,742` products.

## Recommendations
- Prioritize products and campaigns that can accelerate review accumulation early.
- Use price-band experiments around high-performing buckets rather than one-size-fits-all pricing.
- Allocate merchandising focus to categories with consistently high bestseller incidence.
- Monitor low-review quartile products for listing quality and conversion friction.

## Quantitative Validation
- Correlation(price, stars): `-0.1216`.
- Correlation(price, reviews): `-0.0178`.
- Regression slope (stars ~ log(price)): `-0.2796`.
- Regression slope (log(reviews) ~ log(price)): `-0.3088`.
- Bestseller review lift ratio vs non-bestseller: `17.32x`.

## Business Decision
1. Prioritize SKUs in proven price bands and categories with high bestseller incidence for merchandising allocation.
2. Set review-acceleration as a top objective in early lifecycle because review volume has a large effect ratio.
3. De-prioritize low-review SKUs with weak category-level performance unless margin strategy justifies support.
Estimated Outcome:
- Higher conversion efficiency from better assortment focus
- Lower campaign waste on low-probability SKUs

## Figures
- `amazon_01_avg_reviews_by_bestseller.png`
- `amazon_02_bestseller_rate_by_price_bucket.png`
- `amazon_03_avg_bought_by_price_bucket.png`
- `amazon_04_top_categories_bestseller_rate.png`
- `amazon_05_bestseller_rate_by_review_quartile.png`
- `amazon_06_stars_vs_log_price_regression.png`
