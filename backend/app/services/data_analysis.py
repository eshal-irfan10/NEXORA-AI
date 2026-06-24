import base64
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def _fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=120)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def dataset_preview(path: Path, preview_rows: int = 8) -> dict:
    df = load_csv(path)
    columns = [{"name": str(col), "dtype": str(dtype)} for col, dtype in df.dtypes.items()]
    preview = df.head(preview_rows).fillna("").astype(str).to_dict(orient="records")
    return {
        "rows": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": columns,
        "preview": preview,
    }


def dataset_context_summary(path: Path, max_chars: int = 2000) -> str:
    df = load_csv(path)
    lines = [
        f"Rows: {len(df)}, Columns: {len(df.columns)}",
        f"Column names: {', '.join(str(c) for c in df.columns[:20])}",
        f"Null counts: {df.isnull().sum().to_dict()}",
    ]
    numeric = df.select_dtypes(include="number")
    if not numeric.empty:
        desc = numeric.describe().round(2).to_string()
        lines.append(f"Numeric summary:\n{desc}")
    text = "\n".join(lines)
    return text[:max_chars]


def analyze_dataset(path: Path) -> dict:
    df = load_csv(path)
    charts: list[dict] = []

    numeric = df.select_dtypes(include="number")
    categorical = df.select_dtypes(exclude="number")

    nulls = df.isnull().sum()
    dupes = int(df.duplicated().sum())

    lines = [
        "### Data Science Agent — Dataset Analysis",
        "",
        f"**Shape:** {len(df):,} rows × {len(df.columns)} columns",
        f"**Duplicate rows:** {dupes:,}",
        "",
        "#### Column types",
    ]
    for col, dtype in df.dtypes.items():
        lines.append(f"- `{col}` — `{dtype}`")

    lines.extend(["", "#### Missing values"])
    if nulls.sum() == 0:
        lines.append("- No missing values.")
    else:
        for col, count in nulls.items():
            if count:
                pct = (count / len(df)) * 100
                lines.append(f"- `{col}`: {int(count):,} ({pct:.1f}%)")

    if not numeric.empty:
        desc = numeric.describe().round(2)
        lines.extend(["", "#### Numeric summary", "```", desc.to_string(), "```"])

        first_num = numeric.columns[0]
        fig, ax = plt.subplots(figsize=(6, 3.5))
        numeric[first_num].dropna().hist(ax=ax, bins=min(20, max(5, len(df) // 10)), color="#6366f1", edgecolor="white")
        ax.set_title(f"Distribution: {first_num}")
        ax.set_xlabel(first_num)
        charts.append({"title": f"Histogram — {first_num}", "image_base64": _fig_to_base64(fig)})

        if len(numeric.columns) >= 2:
            corr = numeric.corr().round(2)
            lines.extend(["", "#### Correlation matrix", "```", corr.to_string(), "```"])
            fig, ax = plt.subplots(figsize=(5, 4))
            im = ax.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
            ax.set_xticks(range(len(corr.columns)))
            ax.set_yticks(range(len(corr.columns)))
            ax.set_xticklabels(corr.columns, rotation=45, ha="right", fontsize=8)
            ax.set_yticklabels(corr.columns, fontsize=8)
            ax.set_title("Correlation heatmap")
            fig.colorbar(im, ax=ax, fraction=0.046)
            charts.append({"title": "Correlation heatmap", "image_base64": _fig_to_base64(fig)})

    if not categorical.empty:
        lines.extend(["", "#### Top categories"])
        for col in list(categorical.columns)[:3]:
            top = df[col].astype(str).value_counts().head(5)
            lines.append(f"**{col}**")
            for val, count in top.items():
                lines.append(f"- {val}: {count:,}")

    sample = df.head(5).fillna("").astype(str)
    lines.extend(["", "#### Sample rows", "```", sample.to_string(index=False), "```"])
    lines.append("")
    lines.append("*Analysis powered by Pandas + Matplotlib in Nexora Data Lab.*")

    return {
        "rows": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_rows": dupes,
        "missing_total": int(nulls.sum()),
        "numeric_columns": [str(c) for c in numeric.columns],
        "report_markdown": "\n".join(lines),
        "charts": charts,
    }
