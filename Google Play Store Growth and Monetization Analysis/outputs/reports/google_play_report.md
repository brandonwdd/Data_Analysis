# Google Play Store Growth and Monetization Analysis

## Business Questions
1. What factors are associated with high installs?
2. How do free, paid, ads, and in-app purchase models differ?
3. Which categories show stronger growth and monetization potential?

## Methodology
- Clean install/rating/price fields and create monetization model segments.
- Aggregate installs and ratings by monetization model, free-vs-paid, and category.
- Evaluate monetization shares (ads/IAP) across install buckets.
- Build reproducible charts with pandas + matplotlib.

## Key Findings
- Free apps average higher installs than paid apps: `188628.40` vs `8864.06`.
- Top monetization model by installs: `Freemium (IAP)` (913954.98).
- Highest-growth category (min 1,000 apps): `Video Players & Editors` (1334588.48 avg installs).
- Overall average installs: `185108.49` across `2,290,061` apps.

## Recommendations
- Prioritize freemium and ad-supported experiments before pure paid-only strategy.
- Build category-specific monetization playbooks instead of one global model.
- Use install-bucket progression metrics to shift monetization as apps scale.

## Quantitative Validation
- Correlation(rating, log installs): `0.6399`.
- Correlation(log rating count, log installs): `0.8648`.
- Regression slope (log installs ~ rating): `0.9491`.
- Regression slope (log installs ~ log rating count): `1.0481`.
- Top-20 developer install concentration proxy: `0.3656`.

## Business Decision
1. Prioritize freemium model in high-growth categories where install scale is strongest.
2. Use release-year trend and install-bucket progression to set stage-specific monetization switches.
3. Track developer concentration risk and benchmark against top publishers in each category.
Estimated Outcome:
- Better monetization fit by lifecycle stage
- Faster install growth with lower strategy mismatch risk

## Figures
- `google_play_01_free_vs_paid_installs.png`
- `google_play_02_installs_by_monetization.png`
- `google_play_03_top_categories_by_installs.png`
- `google_play_04_monetization_share_by_install_bucket.png`
- `google_play_05_rating_by_monetization.png`
- `google_play_06_release_year_trend.png`
- `google_play_07_top_developers_total_installs.png`
