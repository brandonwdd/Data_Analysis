from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = ROOT / "sql" / "analysis.sql"
FIG_DIR = ROOT / "outputs" / "figures"
REPORT_DIR = ROOT / "outputs" / "reports"
DATASET_PATH = ROOT / "data" / "tiktok_app_reviews.csv"


def ensure_dirs() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_sql() -> str:
    text = SQL_PATH.read_text(encoding="utf-8")
    return text.replace(
        "data/tiktok_app_reviews.csv",
        str(DATASET_PATH).replace("\\", "/"),
    )


def setup_views(con: duckdb.DuckDBPyConnection, sql_text: str) -> None:
    for statement in sql_text.split(";"):
        s = statement.strip()
        upper_s = s.upper()
        if "CREATE OR REPLACE VIEW" in upper_s:
            idx = upper_s.find("CREATE OR REPLACE VIEW")
            con.execute(s[idx:])


def run_queries(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    queries = {
        "complaint_theme": """
            SELECT
              complaint_theme,
              COUNT(*) AS review_count,
              AVG(coalesce(upvotes, 0)) AS avg_upvotes,
              AVG(negative_flag) AS negative_rate,
              AVG(negative_score) AS avg_negative_score
            FROM tt_featured
            GROUP BY complaint_theme
            ORDER BY review_count DESC
        """,
        "version_feedback": """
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
            LIMIT 20
        """,
        "time_trend": """
            SELECT
              month_bucket,
              COUNT(*) AS review_count,
              AVG(negative_flag) AS negative_rate,
              AVG(coalesce(upvotes, 0)) AS avg_upvotes
            FROM tt_featured
            WHERE month_bucket IS NOT NULL
            GROUP BY month_bucket
            ORDER BY month_bucket
        """,
        "theme_upvotes": """
            SELECT
              complaint_theme,
              SUM(coalesce(upvotes, 0)) AS total_upvotes,
              COUNT(*) AS review_count
            FROM tt_featured
            GROUP BY complaint_theme
            ORDER BY total_upvotes DESC
        """,
        "summary": """
            SELECT
              COUNT(*) AS total_reviews,
              AVG(negative_flag) AS overall_negative_rate,
              AVG(coalesce(upvotes, 0)) AS overall_avg_upvotes,
              AVG(negative_score) AS overall_avg_negative_score
            FROM tt_featured
        """,
        "theme_severity": """
            WITH base AS (
              SELECT
                complaint_theme,
                COUNT(*) AS review_count,
                AVG(negative_flag) AS negative_rate,
                SUM(coalesce(upvotes, 0)) AS total_upvotes
              FROM tt_featured
              GROUP BY complaint_theme
            )
            SELECT
              complaint_theme,
              review_count,
              negative_rate,
              total_upvotes,
              (review_count * 1.0 / SUM(review_count) OVER()) AS review_share,
              (total_upvotes * 1.0 / NULLIF(MAX(total_upvotes) OVER(), 0)) AS upvote_norm,
              (0.5 * (review_count * 1.0 / SUM(review_count) OVER())
               + 0.3 * (total_upvotes * 1.0 / NULLIF(MAX(total_upvotes) OVER(), 0))
               + 0.2 * negative_rate) AS severity_score
            FROM base
            ORDER BY severity_score DESC
        """,
    }
    return {name: con.execute(query).df() for name, query in queries.items()}


def save_csv(frames: dict[str, pd.DataFrame]) -> None:
    for name, frame in frames.items():
        frame.to_csv(REPORT_DIR / f"tiktok_{name}.csv", index=False)


def make_figures(frames: dict[str, pd.DataFrame]) -> list[str]:
    plt.style.use("seaborn-v0_8-whitegrid")
    output: list[str] = []

    df = frames["complaint_theme"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["complaint_theme"], df["review_count"], color="#3d85c6")
    ax.set_title("TikTok: Review Volume by Complaint Theme")
    ax.set_xlabel("Complaint Theme")
    ax.set_ylabel("Review Count")
    ax.tick_params(axis="x", rotation=30)
    p = FIG_DIR / "tiktok_01_review_volume_by_theme.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["complaint_theme"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["complaint_theme"], df["negative_rate"], color="#cc4125")
    ax.set_title("TikTok: Negative Rate by Complaint Theme")
    ax.set_xlabel("Complaint Theme")
    ax.set_ylabel("Negative Rate")
    ax.tick_params(axis="x", rotation=30)
    p = FIG_DIR / "tiktok_02_negative_rate_by_theme.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["version_feedback"].head(10).copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(df["app_version"], df["negative_rate"], color="#674ea7")
    ax.set_title("TikTok: Top 10 Versions by Negative Rate")
    ax.set_xlabel("Negative Rate")
    ax.invert_yaxis()
    p = FIG_DIR / "tiktok_03_top_versions_negative_rate.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["time_trend"].copy().tail(24)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(pd.to_datetime(df["month_bucket"]), df["negative_rate"], marker="o", color="#cc4125")
    ax.set_title("TikTok: Negative Feedback Trend (Last 24 Months)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Negative Rate")
    p = FIG_DIR / "tiktok_04_negative_trend_last_24m.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["theme_upvotes"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["complaint_theme"], df["total_upvotes"], color="#6aa84f")
    ax.set_title("TikTok: Total Upvotes by Complaint Theme")
    ax.set_xlabel("Complaint Theme")
    ax.set_ylabel("Total Upvotes")
    ax.tick_params(axis="x", rotation=30)
    p = FIG_DIR / "tiktok_05_total_upvotes_by_theme.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["theme_severity"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["complaint_theme"], df["severity_score"], color="#8e7cc3")
    ax.set_title("TikTok: Issue Severity Score by Complaint Theme")
    ax.set_xlabel("Complaint Theme")
    ax.set_ylabel("Severity Score")
    ax.tick_params(axis="x", rotation=30)
    p = FIG_DIR / "tiktok_06_issue_severity_by_theme.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    return output


def write_report(frames: dict[str, pd.DataFrame], figure_files: list[str]) -> Path:
    summary = frames["summary"].iloc[0]
    top_theme = frames["complaint_theme"].iloc[0]
    top_negative_version = frames["version_feedback"].iloc[0]
    top_upvoted_theme = frames["theme_upvotes"].iloc[0]
    top_severity_theme = frames["theme_severity"].iloc[0]

    lines = [
        "# TikTok User Feedback and Product Experience Analysis",
        "",
        "## Business Questions",
        "1. What are the most common user complaints?",
        "2. How does feedback differ across app versions?",
        "3. How does user feedback evolve over time?",
        "4. Which issues have the strongest user impact?",
        "",
        "## Methodology",
        "- Clean review text, upvotes, app version, and date fields in DuckDB.",
        "- Use keyword-based complaint theme tagging and a lightweight negative flag.",
        "- Aggregate by theme, version, and month to track issue distribution and trends.",
        "- Visualize major patterns with reproducible pandas + matplotlib scripts.",
        "",
        "## Key Findings",
        f"- Most frequent complaint theme: `{top_theme['complaint_theme']}` with `{int(top_theme['review_count']):,}` reviews.",
        f"- Most negative high-volume version: `{top_negative_version['app_version']}` (negative rate `{top_negative_version['negative_rate']:.4f}`).",
        f"- Highest user-impact theme by upvotes: `{top_upvoted_theme['complaint_theme']}` (`{int(top_upvoted_theme['total_upvotes']):,}` upvotes).",
        f"- Overall negative rate: `{summary['overall_negative_rate']:.4f}` across `{int(summary['total_reviews']):,}` reviews.",
        f"- Highest composite severity theme: `{top_severity_theme['complaint_theme']}` (`{top_severity_theme['severity_score']:.4f}`).",
        "",
        "## Recommendations",
        "- Create version-level quality gates for themes with high negative spikes.",
        "- Prioritize fixes for themes with both high volume and high upvote impact.",
        "- Monitor monthly negative trend as an early-warning KPI after each release.",
        "",
        "## Business Decision",
        "1. Prioritize roadmap fixes by severity score instead of raw volume only.",
        "2. Block release rollout when version-level negative rate exceeds baseline threshold.",
        "3. Allocate triage bandwidth to high-severity themes with sustained monthly growth.",
        "Estimated Outcome:",
        "- Faster issue resolution on user-impacting defects",
        "- Better release stability and retention protection",
        "",
        "## Figures",
    ]
    lines.extend([f"- `{Path(p).name}`" for p in figure_files])
    out = REPORT_DIR / "tiktok_report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main() -> None:
    ensure_dirs()
    con = duckdb.connect(database=":memory:")
    sql_text = load_sql()
    setup_views(con, sql_text)
    frames = run_queries(con)
    save_csv(frames)
    figs = make_figures(frames)
    report = write_report(frames, figs)
    print("TikTok analysis complete.")
    print(f"Report: {report}")
    print(f"Figures: {len(figs)} saved to {FIG_DIR}")


if __name__ == "__main__":
    main()
