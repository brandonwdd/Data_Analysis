-- Google Play Store Growth and Monetization Analysis
-- Engine: DuckDB

CREATE OR REPLACE VIEW gp_raw AS
SELECT *
FROM read_csv_auto(
  'data/Google-Playstore.csv',
  HEADER = TRUE,
  IGNORE_ERRORS = TRUE
);

CREATE OR REPLACE VIEW gp_clean AS
SELECT
  trim("App Name") AS app_name,
  trim("Category") AS category,
  trim("Developer Id") AS developer_id,
  TRY_CAST("Rating" AS DOUBLE) AS rating,
  TRY_CAST("Rating Count" AS BIGINT) AS rating_count,
  TRY_CAST("Minimum Installs" AS BIGINT) AS min_installs,
  TRY_CAST("Maximum Installs" AS BIGINT) AS max_installs,
  TRY_CAST("Price" AS DOUBLE) AS price,
  TRY_CAST(regexp_extract(CAST("Released" AS VARCHAR), '([0-9]{4})', 1) AS INTEGER) AS released_year,
  TRY_CAST(regexp_extract(CAST("Last Updated" AS VARCHAR), '([0-9]{4})', 1) AS INTEGER) AS last_updated_year,
  CASE WHEN CAST("Free" AS BOOLEAN) THEN 1 ELSE 0 END AS is_free,
  CASE WHEN CAST("Ad Supported" AS BOOLEAN) THEN 1 ELSE 0 END AS ad_supported,
  CASE WHEN CAST("In App Purchases" AS BOOLEAN) THEN 1 ELSE 0 END AS in_app_purchases
FROM gp_raw
WHERE "App Name" IS NOT NULL
  AND "Category" IS NOT NULL
  AND TRY_CAST("Minimum Installs" AS BIGINT) IS NOT NULL;

CREATE OR REPLACE VIEW gp_featured AS
SELECT
  *,
  CASE
    WHEN is_free = 0 THEN 'Paid'
    WHEN is_free = 1 AND in_app_purchases = 1 THEN 'Freemium (IAP)'
    WHEN is_free = 1 AND ad_supported = 1 THEN 'Free + Ads'
    ELSE 'Free (Basic)'
  END AS monetization_model,
  CASE
    WHEN min_installs < 1000 THEN '<1K'
    WHEN min_installs < 10000 THEN '1K-10K'
    WHEN min_installs < 100000 THEN '10K-100K'
    WHEN min_installs < 1000000 THEN '100K-1M'
    WHEN min_installs < 10000000 THEN '1M-10M'
    ELSE '10M+'
  END AS install_bucket
FROM gp_clean
WHERE rating IS NOT NULL;

SELECT
  monetization_model,
  COUNT(*) AS app_count,
  AVG(min_installs) AS avg_min_installs,
  AVG(rating) AS avg_rating,
  AVG(price) AS avg_price
FROM gp_featured
GROUP BY monetization_model
ORDER BY avg_min_installs DESC;

SELECT
  is_free,
  COUNT(*) AS app_count,
  AVG(min_installs) AS avg_min_installs,
  AVG(rating) AS avg_rating,
  AVG(rating_count) AS avg_rating_count
FROM gp_featured
GROUP BY is_free
ORDER BY is_free DESC;

SELECT
  category,
  COUNT(*) AS app_count,
  AVG(min_installs) AS avg_min_installs,
  AVG(rating) AS avg_rating,
  AVG(CASE WHEN in_app_purchases = 1 THEN 1 ELSE 0 END) AS iap_share,
  AVG(CASE WHEN ad_supported = 1 THEN 1 ELSE 0 END) AS ads_share
FROM gp_featured
GROUP BY category
HAVING COUNT(*) >= 1000
ORDER BY avg_min_installs DESC
LIMIT 20;

SELECT
  install_bucket,
  COUNT(*) AS app_count,
  AVG(rating) AS avg_rating,
  AVG(CASE WHEN in_app_purchases = 1 THEN 1 ELSE 0 END) AS iap_share,
  AVG(CASE WHEN ad_supported = 1 THEN 1 ELSE 0 END) AS ads_share
FROM gp_featured
GROUP BY install_bucket
ORDER BY
  CASE install_bucket
    WHEN '<1K' THEN 1
    WHEN '1K-10K' THEN 2
    WHEN '10K-100K' THEN 3
    WHEN '100K-1M' THEN 4
    WHEN '1M-10M' THEN 5
    ELSE 6
  END;

SELECT
  COUNT(*) AS total_apps,
  AVG(min_installs) AS overall_avg_installs,
  AVG(rating) AS overall_avg_rating,
  AVG(CASE WHEN is_free = 1 THEN 1 ELSE 0 END) AS free_share
FROM gp_featured;
