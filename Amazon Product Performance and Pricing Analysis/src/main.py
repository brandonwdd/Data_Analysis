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
DATASET_PATH = ROOT / "data" / "amz_uk_processed_data.csv"


def ensure_dirs() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_sql() -> str:
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    return sql_text.replace(
        "data/amz_uk_processed_data.csv",
        str(DATASET_PATH).replace("\\", "/"),
    )


def setup_views(con: duckdb.DuckDBPyConnection, sql_text: str) -> None:
    for statement in sql_text.split(";"):
        s = statement.strip()
        upper_s = s.upper()
        if "CREATE OR REPLACE VIEW" in upper_s:
            start = upper_s.find("CREATE OR REPLACE VIEW")
            con.execute(s[start:])


def query_frames(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    queries = {
        "bestseller_factors": """
            SELECT
              is_best_seller,
              COUNT(*) AS product_count,
              AVG(price) AS avg_price,
              AVG(stars) AS avg_stars,
              AVG(reviews) AS avg_reviews,
              AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month
            FROM amazon_featured
            GROUP BY is_best_seller
            ORDER BY is_best_seller DESC
        """,
        "price_bucket_perf": """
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
              END
        """,
        "category_perf": """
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
            LIMIT 20
        """,
        "review_quartile_perf": """
            SELECT
              review_quartile,
              COUNT(*) AS product_count,
              AVG(is_best_seller) AS bestseller_rate,
              AVG(coalesce(bought_in_last_month, 0)) AS avg_bought_last_month
            FROM amazon_featured
            GROUP BY review_quartile
            ORDER BY review_quartile
        """,
        "summary": """
            SELECT
              COUNT(*) AS total_products,
              AVG(price) AS overall_avg_price,
              AVG(stars) AS overall_avg_stars,
              AVG(reviews) AS overall_avg_reviews,
              AVG(is_best_seller) AS overall_bestseller_rate
            FROM amazon_featured
        """,
        "price_model_sample": """
            SELECT
              price,
              stars,
              reviews,
              category_name
            FROM amazon_featured
            WHERE price > 0 AND stars IS NOT NULL
            ORDER BY random()
            LIMIT 120000
        """,
        "top_category_drilldown": """
            WITH top_categories AS (
              SELECT category_name
              FROM amazon_featured
              GROUP BY category_name
              ORDER BY AVG(is_best_seller) DESC
              LIMIT 5
            )
            SELECT
              category_name,
              CASE
                WHEN price < 10 THEN '<10'
                WHEN price < 25 THEN '10-25'
                WHEN price < 50 THEN '25-50'
                WHEN price < 100 THEN '50-100'
                ELSE '100+'
              END AS price_band,
              AVG(stars) AS avg_stars,
              AVG(reviews) AS avg_reviews,
              COUNT(*) AS product_count
            FROM amazon_featured
            WHERE category_name IN (SELECT category_name FROM top_categories)
            GROUP BY category_name, price_band
            ORDER BY category_name, price_band
        """,
    }
    return {k: con.execute(v).df() for k, v in queries.items()}


def compute_validation(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    sample = frames["price_model_sample"].dropna().copy()
    sample = sample[sample["price"] > 0]
    sample["log_price"] = np.log1p(sample["price"])

    x = sample["log_price"].to_numpy()
    y_stars = sample["stars"].to_numpy()
    y_reviews = np.log1p(sample["reviews"].clip(lower=0).to_numpy())

    slope_stars, intercept_stars = np.polyfit(x, y_stars, 1)
    slope_reviews, intercept_reviews = np.polyfit(x, y_reviews, 1)
    corr_price_stars = float(np.corrcoef(sample["price"], sample["stars"])[0, 1])
    corr_price_reviews = float(np.corrcoef(sample["price"], sample["reviews"])[0, 1])

    bf = frames["bestseller_factors"].copy()
    best_reviews = float(bf.loc[bf["is_best_seller"] == 1, "avg_reviews"].iloc[0])
    non_reviews = float(bf.loc[bf["is_best_seller"] == 0, "avg_reviews"].iloc[0])
    effect_ratio_reviews = best_reviews / max(non_reviews, 1e-9)

    out = pd.DataFrame(
        [
            {"metric": "price_stars_corr", "value": corr_price_stars},
            {"metric": "price_reviews_corr", "value": corr_price_reviews},
            {"metric": "stars_vs_log_price_slope", "value": slope_stars},
            {"metric": "log_reviews_vs_log_price_slope", "value": slope_reviews},
            {"metric": "stars_regression_intercept", "value": intercept_stars},
            {"metric": "log_reviews_regression_intercept", "value": intercept_reviews},
            {"metric": "bestseller_nonbestseller_review_ratio", "value": effect_ratio_reviews},
        ]
    )
    return out


def save_csv_outputs(frames: dict[str, pd.DataFrame]) -> None:
    for name, frame in frames.items():
        frame.to_csv(REPORT_DIR / f"amazon_{name}.csv", index=False)


def make_figures(frames: dict[str, pd.DataFrame]) -> list[str]:
    plt.style.use("seaborn-v0_8-whitegrid")
    figure_paths: list[str] = []

    bf = frames["bestseller_factors"].copy()
    bf["label"] = bf["is_best_seller"].map({1: "Best Seller", 0: "Non Best Seller"})
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(bf["label"], bf["avg_reviews"], color=["#2f5597", "#93c47d"])
    ax.set_title("Amazon: Average Reviews by Bestseller Status")
    ax.set_ylabel("Average Reviews")
    p = FIG_DIR / "amazon_01_avg_reviews_by_bestseller.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    pb = frames["price_bucket_perf"].copy()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(pb["price_bucket"], pb["bestseller_rate"], marker="o", color="#2f5597")
    ax.set_title("Amazon: Bestseller Rate by Price Bucket")
    ax.set_xlabel("Price Bucket")
    ax.set_ylabel("Bestseller Rate")
    p = FIG_DIR / "amazon_02_bestseller_rate_by_price_bucket.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(pb["price_bucket"], pb["avg_bought_last_month"], color="#6aa84f")
    ax.set_title("Amazon: Average Bought-in-Last-Month by Price Bucket")
    ax.set_xlabel("Price Bucket")
    ax.set_ylabel("Average Bought In Last Month")
    p = FIG_DIR / "amazon_03_avg_bought_by_price_bucket.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    cp = frames["category_perf"].head(10).copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(cp["category_name"], cp["bestseller_rate"], color="#3d85c6")
    ax.set_title("Amazon: Top 10 Categories by Bestseller Rate")
    ax.set_xlabel("Bestseller Rate")
    ax.invert_yaxis()
    p = FIG_DIR / "amazon_04_top_categories_bestseller_rate.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    rq = frames["review_quartile_perf"].copy()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(rq["review_quartile"], rq["bestseller_rate"], marker="o", color="#cc4125")
    ax.set_title("Amazon: Bestseller Rate Across Review Quartiles")
    ax.set_xlabel("Review Quartile (1=Lowest)")
    ax.set_ylabel("Bestseller Rate")
    p = FIG_DIR / "amazon_05_bestseller_rate_by_review_quartile.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    sample = frames["price_model_sample"].copy()
    sample = sample[sample["price"] > 0].copy()
    sample["log_price"] = np.log1p(sample["price"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(sample["log_price"], sample["stars"], s=6, alpha=0.2, color="#2f5597")
    z = np.polyfit(sample["log_price"], sample["stars"], 1)
    x_line = np.linspace(sample["log_price"].min(), sample["log_price"].max(), 200)
    ax.plot(x_line, z[0] * x_line + z[1], color="#cc4125", linewidth=2)
    ax.set_title("Amazon: Stars vs Log(Price) with Regression Line")
    ax.set_xlabel("log(1 + price)")
    ax.set_ylabel("Stars")
    p = FIG_DIR / "amazon_06_stars_vs_log_price_regression.png"
    fig.tight_layout()
    fig.savefig(p, dpi=140)
    plt.close(fig)
    figure_paths.append(str(p))

    return figure_paths


def write_report(
    frames: dict[str, pd.DataFrame], figure_paths: list[str], validation_df: pd.DataFrame
) -> Path:
    summary = frames["summary"].iloc[0]
    bf = frames["bestseller_factors"]
    best = bf.loc[bf["is_best_seller"] == 1].iloc[0]
    non = bf.loc[bf["is_best_seller"] == 0].iloc[0]
    top_price = frames["price_bucket_perf"].sort_values("bestseller_rate", ascending=False).iloc[0]
    top_cat = frames["category_perf"].iloc[0]
    val_map = dict(zip(validation_df["metric"], validation_df["value"]))

    lines = [
        "# Amazon Product Performance and Pricing Analysis",
        "",
        "## Business Questions",
        "1. What factors are associated with bestseller / high purchase signals?",
        "2. How do `price`, `stars`, `reviews`, and `category` relate to performance?",
        "3. Which categories are more likely to contain high-performing products?",
        "",
        "## Methodology",
        "- Load raw CSV with DuckDB and clean numeric fields (`price`, `stars`, `reviews`, `boughtInLastMonth`).",
        "- Build feature layer with `price_bucket` and `review_quartile`.",
        "- Run SQL aggregations for bestseller factors, price segments, category performance, and review-volume tiers.",
        "- Generate reproducible Python visualizations using pandas + matplotlib.",
        "",
        "## Key Findings",
        f"- Bestsellers have much higher review volume: `{best['avg_reviews']:.2f}` vs `{non['avg_reviews']:.2f}`.",
        f"- Bestsellers also show stronger monthly purchase proxy: `{best['avg_bought_last_month']:.2f}` vs `{non['avg_bought_last_month']:.2f}`.",
        f"- Highest-performing price bucket by bestseller rate: `{top_price['price_bucket']}` ({top_price['bestseller_rate']:.4f}).",
        f"- Top category (min 1,000 products) by bestseller rate: `{top_cat['category_name']}` ({top_cat['bestseller_rate']:.4f}).",
        f"- Overall bestseller rate in cleaned data: `{summary['overall_bestseller_rate']:.4f}` across `{int(summary['total_products']):,}` products.",
        "",
        "## Recommendations",
        "- Prioritize products and campaigns that can accelerate review accumulation early.",
        "- Use price-band experiments around high-performing buckets rather than one-size-fits-all pricing.",
        "- Allocate merchandising focus to categories with consistently high bestseller incidence.",
        "- Monitor low-review quartile products for listing quality and conversion friction.",
        "",
        "## Quantitative Validation",
        f"- Correlation(price, stars): `{val_map['price_stars_corr']:.4f}`.",
        f"- Correlation(price, reviews): `{val_map['price_reviews_corr']:.4f}`.",
        f"- Regression slope (stars ~ log(price)): `{val_map['stars_vs_log_price_slope']:.4f}`.",
        f"- Regression slope (log(reviews) ~ log(price)): `{val_map['log_reviews_vs_log_price_slope']:.4f}`.",
        f"- Bestseller review lift ratio vs non-bestseller: `{val_map['bestseller_nonbestseller_review_ratio']:.2f}x`.",
        "",
        "## Business Decision",
        "1. Prioritize SKUs in proven price bands and categories with high bestseller incidence for merchandising allocation.",
        "2. Set review-acceleration as a top objective in early lifecycle because review volume has a large effect ratio.",
        "3. De-prioritize low-review SKUs with weak category-level performance unless margin strategy justifies support.",
        "Estimated Outcome:",
        "- Higher conversion efficiency from better assortment focus",
        "- Lower campaign waste on low-probability SKUs",
        "",
        "## Figures",
    ]
    lines.extend([f"- `{Path(p).name}`" for p in figure_paths])
    report = "\n".join(lines) + "\n"
    out = REPORT_DIR / "amazon_report.md"
    out.write_text(report, encoding="utf-8")
    return out


def main() -> None:
    ensure_dirs()
    con = duckdb.connect(database=":memory:")
    sql_text = load_sql()
    setup_views(con, sql_text)
    frames = query_frames(con)
    validation_df = compute_validation(frames)
    frames["validation"] = validation_df
    save_csv_outputs(frames)
    figure_paths = make_figures(frames)
    report = write_report(frames, figure_paths, validation_df)
    print("Amazon analysis complete.")
    print(f"Report: {report}")
    print(f"Figures: {len(figure_paths)} saved to {FIG_DIR}")


if __name__ == "__main__":
    main()
