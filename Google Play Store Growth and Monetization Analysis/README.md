# Google Play Store Growth and Monetization Analysis

**This project builds an end-to-end growth and monetization analytics pipeline for Google Play apps, linking install scale to free/paid strategy, ads, in-app purchases, and category structure.**

**The model-free segmentation reveals strong strategy differences: free apps have much higher average installs (`188628.40` vs `8864.06`), and `Freemium (IAP)` shows the strongest install scale (`913954.98`). Beyond this headline finding, the project implements a full decision-ready analytics workflow, including monetization-model segmentation (`Paid`, `Free with Ads`, `Freemium (IAP)`, and mixed models), install-bucket lifecycle profiling, category-level growth benchmarking, release-year trend diagnostics, and concentration checks for top publishers. Together, these outputs provide an actionable basis for stage-based monetization policy design, category investment prioritization, and growth-risk monitoring.**

Dataset source: [Kaggle Google Play Store Apps Dataset](https://www.kaggle.com/datasets/gauthamp10/google-playstore-apps)

| File | Rows | Columns | Column examples |
|---|---:|---:|---|
| `Google-Playstore.csv` | 2312944 | 24 | `App Name`, `Category`, `Rating`, `Minimum Installs`, `Price`, `In App Purchases` |

## Pipeline steps

1. Input setup Place `Google-Playstore.csv` in `data/` and run `python src/main.py`
2. Load Read raw app-level table into DuckDB
3. Cleaning Cast installs, ratings, and price fields into numeric values and normalize monetization booleans
4. Feature layer Build `monetization_model` and `install_bucket` segments for strategy comparisons
5. Core analysis Aggregate performance by free vs paid, monetization model, category, and install bucket
6. Visualization Generate category and monetization comparison charts with matplotlib
7. Reporting Export markdown findings and CSV evidence files

## Outputs and evidence

| Metric | Value | Evidence file |
|---|---:|---|
| Total analyzed apps | 2290061 | `outputs/reports/google_play_summary.csv` |
| Overall average installs | 185108.49 | `outputs/reports/google_play_summary.csv` |
| Free app share | 0.9804 | `outputs/reports/google_play_summary.csv` |
| Avg installs (free) | 188628.40 | `outputs/reports/google_play_free_vs_paid.csv` |
| Avg installs (paid) | 8864.06 | `outputs/reports/google_play_free_vs_paid.csv` |
| Top monetization model by installs | `Freemium (IAP)` | `outputs/reports/google_play_monetization_perf.csv` |
| Top category by avg installs (min 1000 apps) | `Video Players & Editors` | `outputs/reports/google_play_category_growth.csv` |
| Correlation(rating, log installs) | 0.6399 | `outputs/reports/google_play_validation.csv` |
| Correlation(log rating count, log installs) | 0.8648 | `outputs/reports/google_play_validation.csv` |
| Top-20 developer install share (proxy) | 0.3656 | `outputs/reports/google_play_validation.csv` |

![Free vs paid installs](outputs/figures/google_play_01_free_vs_paid_installs.png)
![Installs by monetization](outputs/figures/google_play_02_installs_by_monetization.png)
![Top categories by installs](outputs/figures/google_play_03_top_categories_by_installs.png)
![Release trend](outputs/figures/google_play_06_release_year_trend.png)
![Top developers](outputs/figures/google_play_07_top_developers_total_installs.png)

## Interpretation

- **Growth driver evidence:** rating and rating-count both show strong positive relationships with install scale.
- **Strategy shift evidence:** release-year trend shows platform maturation effects and changing install intensity over cohorts.
- **Market structure evidence:** meaningful developer concentration suggests competitive benchmarking and publisher strategy matter.

## Business Decision

Based on the analysis:
1. Use freemium-first strategy in categories with strong install momentum.
2. Manage monetization by lifecycle stage using release-year and install-bucket patterns.
3. Track top publisher concentration when prioritizing category investment.

Estimated Outcome:
- Faster growth with lower monetization mismatch risk
- Better category-level strategy allocation

## Project directory

| Path | Description |
|---|---|
| `README.md` | Project objective, pipeline, evidence, and file map |
| `data/Google-Playstore.csv` | Raw Google Play app dataset |
| `sql/analysis.sql` | SQL cleaning, segmentation, and core growth/monetization analysis |
| `src/main.py` | End-to-end runner for analysis, visualization, and report export |
| `outputs/figures/google_play_01_free_vs_paid_installs.png` | Install comparison of free vs paid apps |
| `outputs/figures/google_play_02_installs_by_monetization.png` | Install scale across monetization models |
| `outputs/figures/google_play_03_top_categories_by_installs.png` | Top categories ranked by average installs |
| `outputs/figures/google_play_04_monetization_share_by_install_bucket.png` | Ads/IAP share trend across install stages |
| `outputs/figures/google_play_05_rating_by_monetization.png` | Rating comparison across monetization models |
| `outputs/figures/google_play_06_release_year_trend.png` | Release-year app volume and install trend |
| `outputs/figures/google_play_07_top_developers_total_installs.png` | Top developers ranked by total installs (proxy) |
| `outputs/reports/google_play_report.md` | Business findings and recommendations |
| `outputs/reports/google_play_free_vs_paid.csv` | Free vs paid aggregate metrics |
| `outputs/reports/google_play_monetization_perf.csv` | Monetization model performance table |
| `outputs/reports/google_play_category_growth.csv` | Category growth ranking table |
| `outputs/reports/google_play_install_bucket.csv` | Install bucket monetization profile table |
| `outputs/reports/google_play_summary.csv` | Overall project summary metrics |
| `outputs/reports/google_play_release_trend.csv` | Release-year app volume and install trend table |
| `outputs/reports/google_play_monetization_trend.csv` | Monetization model share over release years |
| `outputs/reports/google_play_developer_concentration.csv` | Top developer concentration table |
| `outputs/reports/google_play_validation.csv` | Correlation/regression validation metrics |
