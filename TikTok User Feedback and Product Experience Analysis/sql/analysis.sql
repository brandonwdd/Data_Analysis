-- TikTok User Feedback and Product Experience Analysis
-- Engine: DuckDB

CREATE OR REPLACE VIEW tt_raw AS
SELECT *
FROM read_csv_auto(
  'data/tiktok_app_reviews.csv',
  HEADER = TRUE,
  IGNORE_ERRORS = TRUE
);

CREATE OR REPLACE VIEW tt_clean AS
SELECT
  review_id,
  lower(trim(review_text)) AS review_text,
  TRY_CAST(upvotes AS BIGINT) AS upvotes,
  trim(app_version) AS app_version,
  TRY_CAST(posted_date AS DATE) AS posted_date
FROM tt_raw
WHERE review_id IS NOT NULL
  AND review_text IS NOT NULL
  AND trim(review_text) <> '';

CREATE OR REPLACE VIEW tt_featured AS
SELECT
  *,
  CASE
    WHEN review_text LIKE '%crash%' OR review_text LIKE '%bug%' OR review_text LIKE '%error%' OR review_text LIKE '%stuck%' THEN 'Stability'
    WHEN review_text LIKE '%ad%' OR review_text LIKE '%ads%' THEN 'Ads'
    WHEN review_text LIKE '%login%' OR review_text LIKE '%account%' OR review_text LIKE '%password%' THEN 'Account'
    WHEN review_text LIKE '%slow%' OR review_text LIKE '%lag%' OR review_text LIKE '%freeze%' OR review_text LIKE '%loading%' THEN 'Performance'
    WHEN review_text LIKE '%update%' OR review_text LIKE '%new version%' THEN 'Update'
    WHEN review_text LIKE '%ban%' OR review_text LIKE '%blocked%' OR review_text LIKE '%suspend%' THEN 'Moderation'
    WHEN review_text LIKE '%video%' OR review_text LIKE '%sound%' OR review_text LIKE '%music%' OR review_text LIKE '%camera%' THEN 'Media Experience'
    WHEN review_text LIKE '%feature%' OR review_text LIKE '%recommend%' OR review_text LIKE '%algorithm%' THEN 'Feature Quality'
    ELSE 'Other'
  END AS complaint_theme,
  (
    1 * (review_text LIKE '%bad%')::INTEGER +
    2 * (review_text LIKE '%worst%')::INTEGER +
    2 * (review_text LIKE '%hate%')::INTEGER +
    2 * (review_text LIKE '%terrible%')::INTEGER +
    2 * (review_text LIKE '%crash%')::INTEGER +
    1 * (review_text LIKE '%bug%')::INTEGER
  ) AS negative_score,
  CASE
    WHEN review_text LIKE '%bad%' OR review_text LIKE '%worst%' OR review_text LIKE '%hate%' OR review_text LIKE '%terrible%' THEN 1
    ELSE 0
  END AS negative_flag,
  DATE_TRUNC('month', posted_date) AS month_bucket
FROM tt_clean;

SELECT
  complaint_theme,
  COUNT(*) AS review_count,
  AVG(coalesce(upvotes, 0)) AS avg_upvotes,
  AVG(negative_flag) AS negative_rate
FROM tt_featured
GROUP BY complaint_theme
ORDER BY review_count DESC;

SELECT
  app_version,
  COUNT(*) AS review_count,
  AVG(negative_flag) AS negative_rate,
  AVG(coalesce(upvotes, 0)) AS avg_upvotes
FROM tt_featured
WHERE app_version IS NOT NULL AND app_version <> ''
GROUP BY app_version
HAVING COUNT(*) >= 5000
ORDER BY negative_rate DESC, review_count DESC
LIMIT 20;

SELECT
  month_bucket,
  COUNT(*) AS review_count,
  AVG(negative_flag) AS negative_rate,
  AVG(coalesce(upvotes, 0)) AS avg_upvotes
FROM tt_featured
WHERE month_bucket IS NOT NULL
GROUP BY month_bucket
ORDER BY month_bucket;

SELECT
  complaint_theme,
  SUM(coalesce(upvotes, 0)) AS total_upvotes,
  COUNT(*) AS review_count
FROM tt_featured
GROUP BY complaint_theme
ORDER BY total_upvotes DESC;

SELECT
  COUNT(*) AS total_reviews,
  AVG(negative_flag) AS overall_negative_rate,
  AVG(coalesce(upvotes, 0)) AS overall_avg_upvotes
FROM tt_featured;
