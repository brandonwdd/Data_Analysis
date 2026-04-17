-- Amazon Product Performance and Pricing Analysis
-- Engine: DuckDB

CREATE OR REPLACE VIEW amazon_raw AS
SELECT *
FROM read_csv_auto(
  'data/amz_uk_processed_data.csv',
  HEADER = TRUE,
  IGNORE_ERRORS = TRUE
);

CREATE OR REPLACE VIEW amazon_clean AS
SELECT
  asin,
  trim(title) AS title,
  trim(categoryName) AS category_name,
  TRY_CAST(price AS DOUBLE) AS price,
  TRY_CAST(stars AS DOUBLE) AS stars,
  TRY_CAST(reviews AS BIGINT) AS reviews,
  CASE
    WHEN lower(trim(coalesce(CAST(isBestSeller AS VARCHAR), 'false'))) IN ('true', '1', 'yes') THEN 1
    ELSE 0
  END AS is_best_seller,
  TRY_CAST(boughtInLastMonth AS BIGINT) AS bought_in_last_month
FROM amazon_raw
WHERE asin IS NOT NULL
  AND categoryName IS NOT NULL
  AND TRY_CAST(price AS DOUBLE) IS NOT NULL
  AND TRY_CAST(stars AS DOUBLE) IS NOT NULL
  AND TRY_CAST(reviews AS BIGINT) IS NOT NULL;

CREATE OR REPLACE VIEW amazon_featured AS
SELECT
  *,
  CASE
    WHEN price < 10 THEN '<10'
    WHEN price < 25 THEN '10-25'
    WHEN price < 50 THEN '25-50'
    WHEN price < 100 THEN '50-100'
    ELSE '100+'
  END AS price_bucket,
  NTILE(4) OVER (ORDER BY reviews) AS review_quartile
FROM amazon_clean;

-- Core analysis queries
SELECT
  is_best_seller,
  COUNT(*) AS product_count,
  AVG(price) AS avg_price,
  AVG(stars) AS avg_stars,
  AVG(reviews) AS avg_reviews,
  AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month
FROM amazon_featured
GROUP BY is_best_seller
ORDER BY is_best_seller DESC;

SELECT
  price_bucket,
  COUNT(*) AS product_count,
  AVG(stars) AS avg_stars,
  AVG(reviews) AS avg_reviews,
  AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month,
  AVG(is_best_seller) AS bestseller_rate
FROM amazon_featured
GROUP BY price_bucket
ORDER BY
  CASE price_bucket
    WHEN '<10' THEN 1
    WHEN '10-25' THEN 2
    WHEN '25-50' THEN 3
    WHEN '50-100' THEN 4
    ELSE 5
  END;

SELECT
  category_name,
  COUNT(*) AS product_count,
  AVG(stars) AS avg_stars,
  AVG(reviews) AS avg_reviews,
  AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month,
  AVG(is_best_seller) AS bestseller_rate
FROM amazon_featured
GROUP BY category_name
HAVING COUNT(*) >= 1000
ORDER BY bestseller_rate DESC, avg_reviews DESC
LIMIT 20;

SELECT
  review_quartile,
  COUNT(*) AS product_count,
  AVG(is_best_seller) AS bestseller_rate,
  AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month
FROM amazon_featured
GROUP BY review_quartile
ORDER BY review_quartile;

-- Summary query
SELECT
  COUNT(*) AS total_products,
  AVG(price) AS overall_avg_price,
  AVG(stars) AS overall_avg_stars,
  AVG(reviews) AS overall_avg_reviews,
  AVG(is_best_seller) AS overall_bestseller_rate
FROM amazon_featured;
