# TikTok User Feedback and Product Experience Analysis

**This project builds an end-to-end user feedback analytics pipeline from TikTok app reviews, combining text-rule complaint tagging, version-level diagnostics, and time trend monitoring for product quality decisions.**

**The pipeline provides operational issue visibility at scale: it processes `3,646,375` cleaned reviews, quantifies negative-rate spikes by version (`7.3.0` highest among high-volume versions), and ranks high-impact themes using upvote-weighted evidence. Beyond this headline result, the project implements an end-to-end product feedback diagnostics workflow, covering text normalization, rule-based complaint taxonomy tagging, lightweight negative-signal detection, version-level quality monitoring, and month-level trend tracking. It then consolidates these outputs into reproducible CSV, chart, and markdown evidence to support release gating, issue prioritization, and triage resource allocation.**

Dataset source: [Kaggle TikTok App Reviews Dataset](https://www.kaggle.com/datasets/shivkumarganesh/tiktok-google-play-store-review)

| File | Rows | Columns | Column examples |
|---|---:|---:|---|
| `tiktok_app_reviews.csv` | 3646476 | 5 | `review_id`, `review_text`, `upvotes`, `app_version`, `posted_date` |

## Pipeline steps

1. Input setup Place `tiktok_app_reviews.csv` in `data/` and run `python src/main.py`
2. Load Read raw review-level data into DuckDB
3. Cleaning Normalize text to lowercase, cast `upvotes` and `posted_date`, and remove empty reviews
4. Theme tagging Assign complaint themes (`Stability`, `Ads`, `Account`, `Performance`, `Update`, `Moderation`, `Other`) using keyword rules
5. Negative flagging Build a lightweight negative indicator from critical sentiment keywords
6. Core analysis Aggregate by complaint theme, app version, and month to identify volume, severity, and trend shifts
7. Visualization and reporting Export charts, markdown findings, and CSV evidence tables

## Outputs and evidence

| Metric | Value | Evidence file |
|---|---:|---|
| Total cleaned reviews | 3646375 | `outputs/reports/tiktok_summary.csv` |
| Overall negative rate | 0.0090 | `outputs/reports/tiktok_summary.csv` |
| Overall average upvotes | 0.6875 | `outputs/reports/tiktok_summary.csv` |
| Most frequent complaint theme | `Other` (3377153) | `outputs/reports/tiktok_complaint_theme.csv` |
| Highest negative-rate high-volume version | `7.3.0` | `outputs/reports/tiktok_version_feedback.csv` |
| Highest upvote-impact theme | `Other` (1350766 upvotes) | `outputs/reports/tiktok_theme_upvotes.csv` |
| Highest issue severity theme | `Other` (0.7125) | `outputs/reports/tiktok_theme_severity.csv` |

![Review volume by theme](outputs/figures/tiktok_01_review_volume_by_theme.png)
![Negative rate by theme](outputs/figures/tiktok_02_negative_rate_by_theme.png)
![Version negative rate](outputs/figures/tiktok_03_top_versions_negative_rate.png)
![Issue severity](outputs/figures/tiktok_06_issue_severity_by_theme.png)

## Interpretation

- **Theme quality:** expanded taxonomy reduces pure rule-only grouping and improves actionable issue categorization.
- **Release quality signal:** version-level negative-rate ranking highlights where release controls should tighten.
- **Prioritization logic:** severity score combines frequency, upvotes, and negativity, giving a better roadmap signal than raw counts.

## Business Decision

Based on the analysis:
1. Prioritize fixes by severity score, not frequency alone.
2. Add version-level quality gates when negative-rate exceeds baseline.
3. Allocate triage resources to themes with both sustained trend growth and high impact.

Estimated Outcome:
- Faster resolution of high-impact product issues
- Lower dissatisfaction risk after releases

## Project directory

| Path | Description |
|---|---|
| `README.md` | Project objective, workflow, evidence, and file map |
| `data/tiktok_app_reviews.csv` | Raw TikTok app reviews dataset |
| `sql/analysis.sql` | SQL cleaning, complaint tagging, and diagnostic analysis |
| `src/main.py` | End-to-end pipeline runner for aggregations, charts, and reports |
| `outputs/figures/tiktok_01_review_volume_by_theme.png` | Complaint theme volume distribution |
| `outputs/figures/tiktok_02_negative_rate_by_theme.png` | Negative-rate comparison by theme |
| `outputs/figures/tiktok_03_top_versions_negative_rate.png` | Top high-volume versions by negative rate |
| `outputs/figures/tiktok_04_negative_trend_last_24m.png` | Monthly negative feedback trend |
| `outputs/figures/tiktok_05_total_upvotes_by_theme.png` | Upvote-weighted impact by complaint theme |
| `outputs/reports/tiktok_report.md` | Structured findings and recommendations |
| `outputs/reports/tiktok_complaint_theme.csv` | Complaint theme volume/severity metrics |
| `outputs/reports/tiktok_version_feedback.csv` | Version-level diagnostics |
| `outputs/reports/tiktok_time_trend.csv` | Monthly trend table for review and negative rates |
| `outputs/reports/tiktok_theme_upvotes.csv` | Theme-level upvote impact table |
| `outputs/reports/tiktok_summary.csv` | Overall summary metrics |
| `outputs/reports/tiktok_theme_severity.csv` | Composite issue severity ranking table |
