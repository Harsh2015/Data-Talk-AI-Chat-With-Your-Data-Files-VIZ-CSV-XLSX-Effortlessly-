# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                        viz_backend.py                                  ║
# ║   Visualization intelligence layer.                                    ║
# ║   Responsibilities:                                                    ║
# ║     • Parse NLP chart requests via LLM → structured JSON config        ║
# ║     • Validate column names against actual DataFrame                   ║
# ║     • Generate chart insights via LLM                                  ║
# ║     • Suggest smart chart types from dataset profile                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import json
import re
import pandas as pd
import numpy as np
import ollama
from config.config import OLLAMA_HOST, MODEL_NAME

_client = ollama.Client(host=OLLAMA_HOST)

# ── Supported chart types ─────────────────────────────────────────────────────
CHART_TYPES = [
    "bar", "line", "scatter", "histogram", "pie",
    "box", "area", "heatmap", "violin", "funnel",
]


# ══════════════════════════════════════════════════════════════════════════════
#  NLP  →  CHART  CONFIG
# ══════════════════════════════════════════════════════════════════════════════

def parse_viz_request(
    user_query: str,
    df: pd.DataFrame,
) -> dict:
    """
    Send the user's NLP request + column metadata to qwen2.5:7b-instruct-q4_K_M.
    Returns a structured chart config dict.

    Return schema:
    {
        "chart_type": "bar" | "line" | "scatter" | "histogram" | "pie"
                      | "box" | "area" | "heatmap" | "violin" | "funnel",
        "x_col":      str | null,
        "y_col":      str | null,
        "color_col":  str | null,
        "title":      str,
        "x_label":    str,
        "y_label":    str,
        "legend":     str | null,
        "agg":        "none" | "sum" | "mean" | "count" | "median",
        "top_n":      int | null,   # limit to top N categories
        "error":      str | null,   # non-null if request cannot be fulfilled
    }
    """
    col_meta = _build_col_meta(df)

    prompt = f"""You are a data visualization expert. Parse the user's chart request into a JSON config.

AVAILABLE COLUMNS:
{col_meta}

USER REQUEST:
"{user_query}"

RULES:
- Only use column names EXACTLY as listed above (case-sensitive)
- chart_type must be one of: {', '.join(CHART_TYPES)}
- If user says "bar chart", "bar graph" → chart_type = "bar"
- If user says "line chart", "trend" → chart_type = "line"
- If user says "scatter", "correlation" → chart_type = "scatter"
- If user says "histogram", "distribution" → chart_type = "histogram"
- If user says "pie", "proportion", "share" → chart_type = "pie"
- If user says "box", "boxplot", "quartile", "outlier" → chart_type = "box"
- If user says "area" → chart_type = "area"
- If user says "heatmap", "correlation matrix" → chart_type = "heatmap"
- For histogram: x_col = the column to distribute, y_col = null
- For pie: x_col = category column, y_col = value column (or null for counts)
- For heatmap: x_col = null, y_col = null (uses all numeric columns)
- Generate a clear descriptive title
- Generate short axis labels
- If a column name is ambiguous or misspelled, pick the closest match
- If request is impossible, set error field with explanation

Respond ONLY with valid JSON. No markdown, no explanation, no ```json fences.

Example output:
{{"chart_type":"bar","x_col":"Category","y_col":"Sales","color_col":null,"title":"Sales by Category","x_label":"Category","y_label":"Total Sales","legend":null,"agg":"sum","top_n":10,"error":null}}"""

    try:
        response = _client.chat(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            options={"temperature": 0.05, "num_predict": 300},
        )
        raw = response["message"]["content"].strip()

        # Strip any accidental markdown fences
        raw = re.sub(r"^```json\s*", "", raw)
        raw = re.sub(r"^```\s*",     "", raw)
        raw = re.sub(r"```$",        "", raw).strip()

        config = json.loads(raw)

        # Validate column names
        config = _validate_columns(config, df)
        return config

    except json.JSONDecodeError as e:
        return _error_config(f"LLM returned invalid JSON: {e}")
    except Exception as e:
        return _error_config(str(e))


def generate_insight(
    user_query: str,
    df: pd.DataFrame,
    config: dict,
) -> str:
    """
    Generate 2-3 sentence insight about the chart.
    Non-streaming — returns full string at once.
    """
    x   = config.get("x_col")
    y   = config.get("y_col")
    ctype = config.get("chart_type", "chart")

    # Build a compact stats snippet for the relevant columns
    stats = _relevant_stats(df, x, y)

    prompt = f"""You are a data analyst. Write exactly 2-3 sentences of insight about this chart.

CHART: {config.get('title', ctype)}
TYPE: {ctype}
X-AXIS: {x}
Y-AXIS: {y}
RELEVANT STATS:
{stats}

RULES:
- Be specific — mention actual numbers, column names, trends
- Mention the most important pattern, outlier, or conclusion
- Keep it under 60 words total
- No bullet points, no headers — plain sentences only
- Start directly with the insight, no preamble like "This chart shows..."

Write the insight now:"""

    try:
        response = _client.chat(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            options={"temperature": 0.2, "num_predict": 150},
        )
        return response["message"]["content"].strip()
    except Exception as e:
        return f"Could not generate insight: {e}"


def suggest_charts(df: pd.DataFrame) -> list[dict]:
    """
    Return a list of smart chart suggestions based on the dataset profile.
    Each suggestion: {label, query, icon}
    """
    suggestions = []
    num_cols = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols = df.select_dtypes(include="object").columns.tolist()
    all_cols = df.columns.tolist()

    # Numeric distribution
    if num_cols:
        col = num_cols[0]
        suggestions.append({
            "icon": "📊",
            "label": f"Distribution of {col}",
            "query": f"Show histogram of {col}",
        })

    # Numeric vs numeric scatter
    if len(num_cols) >= 2:
        suggestions.append({
            "icon": "🔵",
            "label": f"{num_cols[0]} vs {num_cols[1]}",
            "query": f"Scatter plot of {num_cols[0]} and {num_cols[1]}",
        })

    # Category vs numeric bar
    if cat_cols and num_cols:
        suggestions.append({
            "icon": "📈",
            "label": f"{num_cols[0]} by {cat_cols[0]}",
            "query": f"Bar chart of {num_cols[0]} grouped by {cat_cols[0]}",
        })

    # Pie of first categorical
    if cat_cols:
        suggestions.append({
            "icon": "🥧",
            "label": f"Share of {cat_cols[0]}",
            "query": f"Pie chart of {cat_cols[0]}",
        })

    # Box plot of first numeric
    if num_cols:
        col = num_cols[0]
        suggestions.append({
            "icon": "📦",
            "label": f"Outliers in {col}",
            "query": f"Box plot of {col}",
        })

    # Correlation heatmap
    if len(num_cols) >= 3:
        suggestions.append({
            "icon": "🌡️",
            "label": "Correlation heatmap",
            "query": "Show correlation heatmap of all numeric columns",
        })

    # Line chart if there's a date-like or sequential column
    date_cols = [c for c in all_cols if any(
        kw in c.lower() for kw in ["date", "time", "year", "month", "day", "period"]
    )]
    if date_cols and num_cols:
        suggestions.append({
            "icon": "📉",
            "label": f"{num_cols[0]} over {date_cols[0]}",
            "query": f"Line chart of {num_cols[0]} over {date_cols[0]}",
        })

    return suggestions[:6]  # max 6 suggestions


# ══════════════════════════════════════════════════════════════════════════════
#  INTERNAL  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _build_col_meta(df: pd.DataFrame) -> str:
    """Build a compact column metadata string for the prompt."""
    lines = []
    for col in df.columns:
        s     = df[col]
        dtype = str(s.dtype)
        nuniq = s.nunique()
        sample = s.dropna().head(3).tolist()
        lines.append(f'  "{col}" ({dtype}, {nuniq} unique, sample: {sample})')
    return "\n".join(lines)


def _relevant_stats(df: pd.DataFrame, x_col, y_col) -> str:
    """Return compact stats for the x and y columns."""
    parts = []
    for col in [x_col, y_col]:
        if col and col in df.columns:
            s = df[col]
            if pd.api.types.is_numeric_dtype(s):
                parts.append(
                    f"{col}: min={s.min():.2f}, max={s.max():.2f}, "
                    f"mean={s.mean():.2f}, std={s.std():.2f}"
                )
            else:
                vc = s.value_counts().head(3)
                parts.append(f"{col}: top values = {dict(vc)}")
    return "\n".join(parts) if parts else "No stats available."


def _validate_columns(config: dict, df: pd.DataFrame) -> dict:
    """Replace any column name not in df.columns with closest match or null."""
    actual_cols = df.columns.tolist()
    actual_lower = {c.lower(): c for c in actual_cols}

    for field in ("x_col", "y_col", "color_col"):
        val = config.get(field)
        if val is None:
            continue
        if val in actual_cols:
            continue
        # Try case-insensitive match
        lower_match = actual_lower.get(val.lower())
        if lower_match:
            config[field] = lower_match
        else:
            # Try partial match
            matches = [c for c in actual_cols if val.lower() in c.lower()]
            config[field] = matches[0] if matches else None

    return config


def _error_config(msg: str) -> dict:
    return {
        "chart_type": None,
        "x_col":      None,
        "y_col":      None,
        "color_col":  None,
        "title":      "Error",
        "x_label":    "",
        "y_label":    "",
        "legend":     None,
        "agg":        "none",
        "top_n":      None,
        "error":      msg,
    }