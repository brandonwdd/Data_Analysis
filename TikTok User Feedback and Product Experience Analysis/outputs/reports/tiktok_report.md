# TikTok User Feedback and Product Experience Analysis

## Business Questions
1. What are the most common user complaints?
2. How does feedback differ across app versions?
3. How does user feedback evolve over time?
4. Which issues have the strongest user impact?

## Methodology
- Clean review text, upvotes, app version, and date fields in DuckDB.
- Use keyword-based complaint theme tagging and a lightweight negative flag.
- Aggregate by theme, version, and month to track issue distribution and trends.
- Visualize major patterns with reproducible pandas + matplotlib scripts.

## Key Findings
- Most frequent complaint theme: `Other` with `3,169,210` reviews.
- Most negative high-volume version: `7.3.0` (negative rate `0.0179`).
- Highest user-impact theme by upvotes: `Ads` (`919,548` upvotes).
- Overall negative rate: `0.0090` across `3,646,375` reviews.
- Highest composite severity theme: `Other` (`0.7125`).

## Recommendations
- Create version-level quality gates for themes with high negative spikes.
- Prioritize fixes for themes with both high volume and high upvote impact.
- Monitor monthly negative trend as an early-warning KPI after each release.

## Business Decision
1. Prioritize roadmap fixes by severity score instead of raw volume only.
2. Block release rollout when version-level negative rate exceeds baseline threshold.
3. Allocate triage bandwidth to high-severity themes with sustained monthly growth.
Estimated Outcome:
- Faster issue resolution on user-impacting defects
- Better release stability and retention protection

## Figures
- `tiktok_01_review_volume_by_theme.png`
- `tiktok_02_negative_rate_by_theme.png`
- `tiktok_03_top_versions_negative_rate.png`
- `tiktok_04_negative_trend_last_24m.png`
- `tiktok_05_total_upvotes_by_theme.png`
- `tiktok_06_issue_severity_by_theme.png`
