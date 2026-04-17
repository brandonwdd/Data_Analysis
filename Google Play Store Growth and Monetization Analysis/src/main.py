from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = ROOT / "sql" / "analysis.sql"
FIG_DIR = ROOT / "outputs" / "figures"
REPORT_DIR = ROOT / "outputs" / "reports"
DATASET_PATH = ROOT / "data" / "Google-Playstore.csv"


def ensure_dirs() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_sql() -> str:
    text = SQL_PATH.read_text(encoding="utf-8")
    return text.replace(
        "data/Google-Playstore.csv",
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
        "monetization_perf": """
            SELECT
              monetization_model,
              COUNT(*) AS app_count,
              AVG(min_installs) AS avg_min_installs,
              AVG(rating) AS avg_rating,
              AVG(price) AS avg_price
            FROM gp_featured
            GROUP BY monetization_model
            ORDER BY avg_min_installs DESC
        """,
        "free_vs_paid": """
            SELECT
              is_free,
              COUNT(*) AS app_count,
              AVG(min_installs) AS avg_min_installs,
              AVG(rating) AS avg_rating,
              AVG(rating_count) AS avg_rating_count
            FROM gp_featured
            GROUP BY is_free
            ORDER BY is_free DESC
        """,
        "category_growth": """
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
            LIMIT 20
        """,
        "install_bucket": """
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
              END
        """,
        "summary": """
            SELECT
              COUNT(*) AS total_apps,
              AVG(min_installs) AS overall_avg_installs,
              AVG(rating) AS overall_avg_rating,
              AVG(CASE WHEN is_free = 1 THEN 1 ELSE 0 END) AS free_share
            FROM gp_featured
        """,
        "release_trend": """
            SELECT
              released_year,
              COUNT(*) AS app_count,
              AVG(min_installs) AS avg_min_installs
            FROM gp_featured
            WHERE released_year BETWEEN 2010 AND 2025
            GROUP BY released_year
            ORDER BY released_year
        """,
        "monetization_trend": """
            SELECT
              released_year,
              monetization_model,
              COUNT(*) AS app_count
            FROM gp_featured
            WHERE released_year BETWEEN 2010 AND 2025
            GROUP BY released_year, monetization_model
            ORDER BY released_year, monetization_model
        """,
        "developer_concentration": """
            SELECT
              developer_id,
              COUNT(*) AS app_count,
              SUM(min_installs) AS total_installs
            FROM gp_featured
            WHERE developer_id IS NOT NULL AND developer_id <> ''
            GROUP BY developer_id
            HAVING COUNT(*) >= 5
            ORDER BY total_installs DESC
            LIMIT 20
        """,
        "model_sample": """
            SELECT
              min_installs,
              rating,
              rating_count,
              price
            FROM gp_featured
            WHERE min_installs > 0 AND rating IS NOT NULL
            ORDER BY random()
            LIMIT 150000
        """,
    }
    return {name: con.execute(query).df() for name, query in queries.items()}


def compute_validation(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    sample = frames["model_sample"].dropna().copy()
    sample = sample[sample["min_installs"] > 0]
    sample["log_installs"] = np.log1p(sample["min_installs"])
    sample["log_rating_count"] = np.log1p(sample["rating_count"].clip(lower=0))

    slope_rating, intercept_rating = np.polyfit(sample["rating"], sample["log_installs"], 1)
    slope_votes, intercept_votes = np.polyfit(sample["log_rating_count"], sample["log_installs"], 1)
    corr_rating_installs = float(np.corrcoef(sample["rating"], sample["log_installs"])[0, 1])
    corr_votes_installs = float(np.corrcoef(sample["log_rating_count"], sample["log_installs"])[0, 1])

    dev = frames["developer_concentration"].copy()
    total_installs_top20 = float(dev["total_installs"].sum()) if not dev.empty else 0.0
    total_installs_proxy = float(frames["summary"]["overall_avg_installs"].iloc[0] * frames["summary"]["total_apps"].iloc[0])
    top20_share = total_installs_top20 / max(total_installs_proxy, 1e-9)

    return pd.DataFrame(
        [
            {"metric": "corr_rating_log_installs", "value": corr_rating_installs},
            {"metric": "corr_log_votes_log_installs", "value": corr_votes_installs},
            {"metric": "slope_log_installs_vs_rating", "value": slope_rating},
            {"metric": "slope_log_installs_vs_log_rating_count", "value": slope_votes},
            {"metric": "intercept_log_installs_vs_rating", "value": intercept_rating},
            {"metric": "intercept_log_installs_vs_log_rating_count", "value": intercept_votes},
            {"metric": "top20_developer_install_share_proxy", "value": top20_share},
        ]
    )


def save_csv(frames: dict[str, pd.DataFrame]) -> None:
    for name, frame in frames.items():
        frame.to_csv(REPORT_DIR / f"google_play_{name}.csv", index=False)


def make_figures(frames: dict[str, pd.DataFrame]) -> list[str]:
    plt.style.use("seaborn-v0_8-whitegrid")
    output: list[str] = []

    df = frames["free_vs_paid"].copy()
    df["label"] = df["is_free"].map({1: "Free", 0: "Paid"})
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(df["label"], df["avg_min_installs"], color=["#3d85c6", "#cc4125"])
    ax.set_title("Google Play: Avg Minimum Installs (Free vs Paid)")
    ax.set_ylabel("Average Minimum Installs")
    p = FIG_DIR / "google_play_01_free_vs_paid_installs.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["monetization_perf"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["monetization_model"], df["avg_min_installs"], color="#6aa84f")
    ax.set_title("Google Play: Avg Installs by Monetization Model")
    ax.set_xlabel("Monetization Model")
    ax.set_ylabel("Average Minimum Installs")
    ax.tick_params(axis="x", rotation=20)
    p = FIG_DIR / "google_play_02_installs_by_monetization.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["category_growth"].head(10).copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(df["category"], df["avg_min_installs"], color="#2f5597")
    ax.set_title("Google Play: Top 10 Categories by Avg Installs")
    ax.set_xlabel("Average Minimum Installs")
    ax.invert_yaxis()
    p = FIG_DIR / "google_play_03_top_categories_by_installs.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["install_bucket"].copy()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(df["install_bucket"], df["iap_share"], marker="o", label="IAP share", color="#674ea7")
    ax.plot(df["install_bucket"], df["ads_share"], marker="o", label="Ads share", color="#e69138")
    ax.set_title("Google Play: Monetization Share by Install Bucket")
    ax.set_xlabel("Install Bucket")
    ax.set_ylabel("Share")
    ax.legend()
    p = FIG_DIR / "google_play_04_monetization_share_by_install_bucket.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["monetization_perf"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df["monetization_model"], df["avg_rating"], color="#3d85c6")
    ax.set_title("Google Play: Average Rating by Monetization Model")
    ax.set_xlabel("Monetization Model")
    ax.set_ylabel("Average Rating")
    ax.tick_params(axis="x", rotation=20)
    p = FIG_DIR / "google_play_05_rating_by_monetization.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["release_trend"].copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(df["released_year"], df["app_count"], marker="o", color="#2f5597")
    ax.set_title("Google Play: App Volume by Release Year")
    ax.set_xlabel("Release Year")
    ax.set_ylabel("App Count")
    p = FIG_DIR / "google_play_06_release_year_trend.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    df = frames["developer_concentration"].head(10).copy()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(df["developer_id"], df["total_installs"], color="#674ea7")
    ax.set_title("Google Play: Top Developers by Total Installs")
    ax.set_xlabel("Total Installs")
    ax.invert_yaxis()
    p = FIG_DIR / "google_play_07_top_developers_total_installs.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    output.append(str(p))

    return output


def write_report(
    frames: dict[str, pd.DataFrame], figure_files: list[str], validation_df: pd.DataFrame
) -> Path:
    summary = frames["summary"].iloc[0]
    best_model = frames["monetization_perf"].iloc[0]
    best_cat = frames["category_growth"].iloc[0]
    free_paid = frames["free_vs_paid"].set_index("is_free")
    free_inst = free_paid.loc[1, "avg_min_installs"]
    paid_inst = free_paid.loc[0, "avg_min_installs"]
    val_map = dict(zip(validation_df["metric"], validation_df["value"]))

    lines = [
        "# Google Play Store Growth and Monetization Analysis",
        "",
        "## Business Questions",
        "1. What factors are associated with high installs?",
        "2. How do free, paid, ads, and in-app purchase models differ?",
        "3. Which categories show stronger growth and monetization potential?",
        "",
        "## Methodology",
        "- Clean install/rating/price fields and create monetization model segments.",
        "- Aggregate installs and ratings by monetization model, free-vs-paid, and category.",
        "- Evaluate monetization shares (ads/IAP) across install buckets.",
        "- Build reproducible charts with pandas + matplotlib.",
        "",
        "## Key Findings",
        f"- Free apps average higher installs than paid apps: `{free_inst:.2f}` vs `{paid_inst:.2f}`.",
        f"- Top monetization model by installs: `{best_model['monetization_model']}` ({best_model['avg_min_installs']:.2f}).",
        f"- Highest-growth category (min 1,000 apps): `{best_cat['category']}` ({best_cat['avg_min_installs']:.2f} avg installs).",
        f"- Overall average installs: `{summary['overall_avg_installs']:.2f}` across `{int(summary['total_apps']):,}` apps.",
        "",
        "## Recommendations",
        "- Prioritize freemium and ad-supported experiments before pure paid-only strategy.",
        "- Build category-specific monetization playbooks instead of one global model.",
        "- Use install-bucket progression metrics to shift monetization as apps scale.",
        "",
        "## Quantitative Validation",
        f"- Correlation(rating, log installs): `{val_map['corr_rating_log_installs']:.4f}`.",
        f"- Correlation(log rating count, log installs): `{val_map['corr_log_votes_log_installs']:.4f}`.",
        f"- Regression slope (log installs ~ rating): `{val_map['slope_log_installs_vs_rating']:.4f}`.",
        f"- Regression slope (log installs ~ log rating count): `{val_map['slope_log_installs_vs_log_rating_count']:.4f}`.",
        f"- Top-20 developer install concentration proxy: `{val_map['top20_developer_install_share_proxy']:.4f}`.",
        "",
        "## Business Decision",
        "1. Prioritize freemium model in high-growth categories where install scale is strongest.",
        "2. Use release-year trend and install-bucket progression to set stage-specific monetization switches.",
        "3. Track developer concentration risk and benchmark against top publishers in each category.",
        "Estimated Outcome:",
        "- Better monetization fit by lifecycle stage",
        "- Faster install growth with lower strategy mismatch risk",
        "",
        "## Figures",
    ]
    lines.extend([f"- `{Path(p).name}`" for p in figure_files])
    report_path = REPORT_DIR / "google_play_report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def main() -> None:
    ensure_dirs()
    con = duckdb.connect(database=":memory:")
    sql_text = load_sql()
    setup_views(con, sql_text)
    frames = run_queries(con)
    validation_df = compute_validation(frames)
    frames["validation"] = validation_df
    save_csv(frames)
    figs = make_figures(frames)
    report = write_report(frames, figs, validation_df)
    print("Google Play analysis complete.")
    print(f"Report: {report}")
    print(f"Figures: {len(figs)} saved to {FIG_DIR}")


if __name__ == "__main__":
    main()
