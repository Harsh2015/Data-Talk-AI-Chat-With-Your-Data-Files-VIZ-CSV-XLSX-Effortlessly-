# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                        backend.py                                       ║
# ║   Pure Python logic — no Streamlit imports here.                        ║
# ║   Responsibilities:                                                     ║
# ║     • Ollama / Qwen streaming helpers                                 ║
# ║     • Dataset summarisation                                             ║
# ║     • Prompt building                                                   ║
# ║     • Issue detection                                                   ║
# ║     • Auto-clean pipeline                                               ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import json
import pandas as pd
import numpy as np
import ollama

from config.config import (
    OLLAMA_HOST,
    MODEL_NAME,
    NULL_HIGH_THRESHOLD,
    NULL_MEDIUM_THRESHOLD,
    IQR_MULTIPLIER,
)

# ── Ollama client (singleton) ─────────────────────────────────────────────────
_client = ollama.Client(host=OLLAMA_HOST)


# ══════════════════════════════════════════════════════════════════════════════
#  LLM  –  STREAMING
# ══════════════════════════════════════════════════════════════════════════════

def stream_llm(prompt: str, system: str = ""):
    """
    Generator — yields text tokens from qwen2.5:7b-instruct-q4_K_M  one by one.

    Parameters
    ----------
    prompt : str   The user / task prompt.
    system : str   Optional system-role instruction.

    Yields
    ------
    str   One token at a time.  On error, yields a formatted error message.
    """
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
       stream = _client.chat(
          model=MODEL_NAME,
          messages=messages,
          stream=True,
          options={
              "num_ctx":        4096,   # full context = better understanding
              "temperature":    0.1,    # very low = focused, deterministic answers
              "top_p":          0.9,    # high = considers more good tokens
              "top_k":          40,     # standard — filters unlikely tokens
              "repeat_penalty": 1.2,    # avoids repetitive filler text
              "num_predict":    400,   # max tokens in response
    }
)
       
       for chunk in stream:
            token = chunk["message"]["content"]
            if token:
                yield token

    except ollama.ResponseError as e:
        yield (
            f"\n\n⚠️ **Ollama model error:** {e.error}\n\n"
            f"Fix: `ollama pull {MODEL_NAME}`"
        )
    except Exception as e:
        err = str(e)
        if "Connection refused" in err or "ConnectError" in err:
            yield (
                "\n\n⚠️ **Cannot connect to Ollama.**\n"
                "1. Run `ollama serve` in a terminal\n"
                f"2. Run `ollama pull {MODEL_NAME}`\n"
                "3. Refresh this page"
            )
        else:
            yield f"\n\n⚠️ **LLM error:** {err}"


def check_ollama() -> bool:
    """Return True if Ollama server is reachable."""
    try:
        _client.list()
        return True
    except Exception:
        return False


# ══════════════════════════════════════════════════════════════════════════════
#  DATA  –  SUMMARY
# ══════════════════════════════════════════════════════════════════════════════

def get_data_summary(df: pd.DataFrame) -> dict:
    """
    Compute a rich summary of a DataFrame used for metrics and prompt-building.

    Returns
    -------
    dict  with keys: rows, columns, total_cells, null_cells, null_pct,
                     duplicates, dtypes, col_info
    """
    total = len(df) * len(df.columns)
    nulls = int(df.isnull().sum().sum())
    dupes = int(df.duplicated().sum())

    col_info: dict = {}
    for col in df.columns:
        s = df[col]
        entry: dict = {
            "dtype":    str(s.dtype),
            "nulls":    int(s.isnull().sum()),
            "null_pct": round(float(s.isnull().mean()) * 100, 1),
            "unique":   int(s.nunique()),
            "sample":   s.dropna().head(3).tolist(),
        }
        if pd.api.types.is_numeric_dtype(s) and not s.isnull().all():
            entry.update({
                "mean": round(float(s.mean()), 4),
                "std":  round(float(s.std()),  4),
                "min":  float(s.min()),
                "max":  float(s.max()),
            })
        col_info[col] = entry

    return {
        "rows":        len(df),
        "columns":     len(df.columns),
        "total_cells": total,
        "null_cells":  nulls,
        "null_pct":    round(nulls / total * 100, 1) if total else 0,
        "duplicates":  dupes,
        "dtypes":      {col: str(df[col].dtype) for col in df.columns},
        "col_info":    col_info,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  PROMPT  BUILDER
# ══════════════════════════════════════════════════════════════════════════════

def build_analysis_prompt(df: pd.DataFrame, user_question: str) -> str:
    s = get_data_summary(df)
    col_json = json.dumps(s["col_info"], indent=2, default=str)

    # Random compliment picked per call so it feels natural
    import random
    compliments = [
        "Great question!",
        "Good thinking!",
        "Smart ask!",
        "Nice one!",
        "Interesting question!",
        "Good catch!",
        "Sharp observation!",
        "That's a useful thing to check!",
    ]
    compliment = random.choice(compliments)

    return f"""You are DataMind, an expert senior data scientist. Be concise and direct.

DATASET:
- Shape  : {s['rows']} rows x {s['columns']} cols
- Missing: {s['null_cells']} cells ({s['null_pct']}%)
- Dupes  : {s['duplicates']}

COLUMNS:
{col_json}

QUESTION: {user_question}

STRICT REPLY RULES:
- Start ALWAYS with exactly this compliment: "{compliment}"
- Then give the answer/solution FIRST — before any explanation
- If code is needed, put it in ~~~python ... ~~~ blocks
- If no code is needed (e.g. explanation, analysis, suggestion), just write clear prose
- If it's a comparison or list question, use a short markdown table

- No filler, no repetition, no "it is important to note that..."
- End with one "💡 Tip:" line if there's a useful follow-up the user might not know

ADAPTIVE FORMAT (pick whichever fits the question):

For fixing/cleaning questions:
{compliment} [one sentence answer]
~~~python
# fix code here
~~~
Why: [one sentence]
💡 Tip: [optional follow-up]

For analysis/explanation questions:
{compliment} [direct answer in 2-3 sentences max]
💡 Tip: [optional follow-up]

For comparison/options questions:
{compliment}
| Option | Pros | When to use |
|--------|------|-------------|
...
💡 Tip: [optional follow-up]"""



def build_report_prompt(
    summary_raw: dict,
    summary_clean: dict,
    columns: list,
) -> str:
    """Build the prompt for the AI cleaning report generator."""

    rows_fixed  = summary_raw["rows"]       - summary_clean["rows"]
    nulls_fixed = summary_raw["null_cells"] - summary_clean["null_cells"]
    dupes_fixed = summary_raw["duplicates"] - summary_clean["duplicates"]

    # Simple quality score formula
    null_pct  = summary_clean["null_pct"]
    dupe_pct  = round(summary_clean["duplicates"] / max(summary_clean["rows"], 1) * 100, 1)
    score_est = max(0, round(100 - (null_pct * 1.5) - (dupe_pct * 2)))

    return f"""You are a professional data analyst. Write a clean, concise data quality report.

DATASET STATS:
Before : {summary_raw['rows']} rows | {summary_raw['null_cells']} nulls ({summary_raw['null_pct']}%) | {summary_raw['duplicates']} duplicates
After  : {summary_clean['rows']} rows | {summary_clean['null_cells']} nulls ({summary_clean['null_pct']}%) | {summary_clean['duplicates']} duplicates
Fixed  : {rows_fixed} duplicate rows removed | {nulls_fixed} nulls imputed | {dupes_fixed} dupes dropped
Columns: {columns}
Estimated quality score: {score_est}/100

STRICT RULES:
- Total report must be under 200 words
- No long paragraphs — use short punchy sentences
- Use real numbers from the stats above, not vague language
- Do NOT say "it is important to note" or similar filler phrases
- Sections must appear in this exact order with these exact headers

REPORT FORMAT (follow exactly):

## 📋 Executive Summary
[2 sentences: what the dataset is, overall quality before and after cleaning]

## 🔍 Issues Found
- [issue 1 with specific number]
- [issue 2 with specific number]
- [issue 3 if applicable]

## ✅ Actions Taken
- [action 1 with count]
- [action 2 with count]
- [action 3 if applicable]

## 🎯 Data Quality Score
**{score_est} / 100** — [one sentence verdict: Poor / Fair / Good / Excellent and why]

## 💡 Recommendations
- [recommendation 1 — specific and actionable]
- [recommendation 2 — specific and actionable]

Write the report now:"""


# ══════════════════════════════════════════════════════════════════════════════
#  ISSUE  DETECTION
# ══════════════════════════════════════════════════════════════════════════════

def detect_issues(df: pd.DataFrame) -> list[dict]:
    """
    Scan the DataFrame and return a list of detected data-quality issues.

    Each issue dict has keys:
        type      (str)   Human-readable issue name
        severity  (str)   'high' | 'medium' | 'low'
        detail    (str)   One-line description
        fix       (str)   Suggested pandas fix code
    """
    issues: list[dict] = []
    s = get_data_summary(df)

    # ── Duplicate rows ────────────────────────────────────────────────────────
    if s["duplicates"] > 0:
        issues.append({
            "type":     "Duplicate Rows",
            "severity": "high",
            "detail":   f"{s['duplicates']} duplicate row(s) found.",
            "fix":      "df = df.drop_duplicates()",
        })

    # ── Per-column checks ─────────────────────────────────────────────────────
    for col, info in s["col_info"].items():

        # Missing values
        if info["null_pct"] > 0:
            if info["null_pct"] > NULL_HIGH_THRESHOLD:
                sev = "high"
            elif info["null_pct"] > NULL_MEDIUM_THRESHOLD:
                sev = "medium"
            else:
                sev = "low"

            is_num = "int" in info["dtype"] or "float" in info["dtype"]
            fill   = "median()" if is_num else "mode()[0]"
            issues.append({
                "type":     f"Missing Values – `{col}`",
                "severity": sev,
                "detail":   f"{info['nulls']} nulls ({info['null_pct']}%)",
                "fix":      f"df['{col}'] = df['{col}'].fillna(df['{col}'].{fill})",
            })

        # Outliers (numeric columns only)
        if pd.api.types.is_numeric_dtype(df[col]) and not df[col].isnull().all():
            q1, q3 = df[col].quantile([0.25, 0.75])
            iqr    = q3 - q1
            fence_lo = round(q1 - IQR_MULTIPLIER * iqr, 2)
            fence_hi = round(q3 + IQR_MULTIPLIER * iqr, 2)
            out_n = int(((df[col] < fence_lo) | (df[col] > fence_hi)).sum())
            if out_n > 0:
                issues.append({
                    "type":     f"Outliers – `{col}`",
                    "severity": "medium",
                    "detail":   f"{out_n} potential outlier(s) (IQR method)",
                    "fix":      (
                        f"# Cap outliers to IQR fences\n"
                        f"df['{col}'] = df['{col}'].clip("
                        f"lower={fence_lo}, upper={fence_hi})"
                    ),
                })

        # String-column checks
        if df[col].dtype == object:
            # Mixed numeric/string types
            has_mixed = df[col].dropna().apply(
                lambda x: isinstance(x, (int, float))
            ).any()
            if has_mixed:
                issues.append({
                    "type":     f"Mixed Types – `{col}`",
                    "severity": "medium",
                    "detail":   "Column contains mixed numeric and string values.",
                    "fix":      f"df['{col}'] = df['{col}'].astype(str)",
                })

            # Leading / trailing whitespace
            ws_count = int(
                df[col].dropna()
                .apply(lambda x: str(x) != str(x).strip())
                .sum()
            )
            if ws_count > 0:
                issues.append({
                    "type":     f"Whitespace – `{col}`",
                    "severity": "low",
                    "detail":   f"{ws_count} value(s) have leading/trailing whitespace.",
                    "fix":      f"df['{col}'] = df['{col}'].str.strip()",
                })

    return issues


# ══════════════════════════════════════════════════════════════════════════════
#  AUTO-CLEAN  PIPELINE
# ══════════════════════════════════════════════════════════════════════════════

def auto_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """
    Comprehensive auto-clean pipeline.

    Steps performed (in order):
        1.  Drop fully empty rows and columns
        2.  Drop duplicate rows
        3.  Strip leading/trailing whitespace from string columns
        4.  Normalise common null-sentinel strings → NaN
            (e.g. 'not available','nan', 'n/a', 'not_available', 'none', 'null', '--', 'xyz', etc.)
        5.  Coerce disguised-numeric columns to float
            (e.g. a column that *looks* like numbers but is stored as object)
        6.  Fill numeric nulls with median (robust to outliers)
        7.  Fill categorical nulls with mode
        8.  Standardise string columns: lowercase + collapse internal spaces
        9.  Cap extreme outliers via IQR fences (Tukey 1.5×IQR)
        10. Normalise inconsistent boolean-like text → 0 / 1
        11. Parse obvious date columns to datetime (best-effort)

    Returns
    -------
    (cleaned_df, steps_log)
        cleaned_df : pd.DataFrame  — cleaned copy of the input
        steps_log  : list[str]     — human-readable log of every change made
    """
    import re
    import numpy as np
    import pandas as pd

    steps: list[str] = []
    df = df.copy()

    # ── helpers ───────────────────────────────────────────────────────────────
    def log(msg: str) -> None:
        steps.append(msg)

    # Strings that should be treated as NaN in any column
    NULL_SENTINELS = {
        "n/a", "na", "n.a", "n.a.", "not available", "not_available",
        "notavailable", "none", "null", "nil", "nan", "missing",
        "--", "---", "-", "?", "unknown", "unk", "undefined",
        "#n/a", "#null!", "#value!", "empty", "void",
    }

    # Text → boolean mapping
    TRUE_VALS  = {"yes", "y", "true",  "t", "1", "on",  "positive"}
    FALSE_VALS = {"no",  "n", "false", "f", "0", "off", "negative"}

    # Regex for common date patterns
    DATE_PATTERN = re.compile(
        r"^\d{1,4}[-/\.]\d{1,2}[-/\.]\d{1,4}$|"   # 2024-01-15 / 15/01/2024
        r"^\d{1,2}\s+\w+\s+\d{4}$|"                # 15 Jan 2024
        r"^\w+\s+\d{1,2},?\s+\d{4}$"               # January 15, 2024
    )

    # ── STEP 1 · Drop fully-empty rows / columns ──────────────────────────────
    empty_rows = int(df.isnull().all(axis=1).sum())
    empty_cols = [c for c in df.columns if df[c].isnull().all()]
    if empty_rows:
        df = df.dropna(how="all")
        log(f"✅ Dropped **{empty_rows}** fully-empty row(s)")
    if empty_cols:
        df = df.drop(columns=empty_cols)
        log(f"✅ Dropped **{len(empty_cols)}** fully-empty column(s): "
            f"`{'`, `'.join(empty_cols)}`")

    # ── STEP 2 · Duplicate rows ───────────────────────────────────────────────
    before = int(df.duplicated().sum())
    df = df.drop_duplicates()
    if before:
        log(f"✅ Removed **{before}** duplicate row(s)")

    # ── STEP 3 · Strip whitespace from every string column ────────────────────
    for col in df.select_dtypes(include="object").columns:
        ws = int(df[col].dropna().apply(lambda x: str(x) != str(x).strip()).sum())
        if ws:
            df[col] = df[col].str.strip()
            log(f"✅ Stripped whitespace in `{col}` ({ws} value(s) fixed)")

    # ── STEP 4 · Normalise null-sentinel strings → NaN ────────────────────────
    for col in df.select_dtypes(include="object").columns:
        mask = df[col].apply(
            lambda x: str(x).strip().lower() in NULL_SENTINELS
            if pd.notna(x) else False
        )
        sentinel_count = int(mask.sum())
        if sentinel_count:
            df.loc[mask, col] = np.nan
            log(f"✅ Replaced **{sentinel_count}** null-sentinel string(s) "
                f"with NaN in `{col}` "
                f"(e.g. 'n/a', 'not_available', 'none', 'unknown' …)")

    # ── STEP 5 · Coerce disguised-numeric columns ─────────────────────────────
    for col in df.select_dtypes(include="object").columns:
        # Try converting to numeric; keep only if >60 % of non-null values succeed
        converted = pd.to_numeric(df[col], errors="coerce")
        non_null  = df[col].notna().sum()
        if non_null == 0:
            continue
        success_rate = converted.notna().sum() / non_null
        if success_rate >= 0.60:
            df[col] = converted
            log(f"✅ Converted `{col}` from text → numeric "
                f"({success_rate*100:.0f}% of values were valid numbers)")

    # ── STEP 6 · Fill numeric nulls with median ───────────────────────────────
    for col in df.select_dtypes(include=[np.number]).columns:
        null_count = int(df[col].isnull().sum())
        if null_count:
            med = df[col].median()
            df[col] = df[col].fillna(med)
            log(f"✅ Filled **{null_count}** numeric null(s) in `{col}` "
                f"with median `{med:.4g}`")

    # ── STEP 7 · Fill categorical nulls with mode ─────────────────────────────
    for col in df.select_dtypes(include="object").columns:
        null_count = int(df[col].isnull().sum())
        if null_count:
            mode_vals = df[col].mode()
            if not mode_vals.empty:
                df[col] = df[col].fillna(mode_vals[0])
                log(f"✅ Filled **{null_count}** categorical null(s) in `{col}` "
                    f"with mode `'{mode_vals[0]}'`")

    # ── STEP 8 · Standardise string columns ──────────────────────────────────
    for col in df.select_dtypes(include="object").columns:
        # Skip columns that look like IDs or codes (all unique)
        if df[col].nunique() == len(df[col].dropna()):
            continue
        original = df[col].copy()
        df[col] = (
            df[col]
            .str.lower()                          # lowercase
            .str.replace(r"\s+", " ", regex=True) # collapse spaces
            .str.strip()
        )
        changed = int((df[col] != original).sum())
        if changed:
            log(f"✅ Standardised text in `{col}`: "
                f"lowercase + collapsed spaces ({changed} value(s) changed)")

    # ── STEP 9 · Cap extreme outliers via IQR fences ─────────────────────────
    for col in df.select_dtypes(include=[np.number]).columns:
        q1  = df[col].quantile(0.25)
        q3  = df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lo  = q1 - 1.5 * iqr
        hi  = q3 + 1.5 * iqr
        out = int(((df[col] < lo) | (df[col] > hi)).sum())
        if out:
            df[col] = df[col].clip(lower=lo, upper=hi)
            log(f"✅ Capped **{out}** outlier(s) in `{col}` "
                f"to IQR fences [{lo:.4g}, {hi:.4g}]")

    # ── STEP 10 · Normalise boolean-like text columns → 0 / 1 ────────────────
    for col in df.select_dtypes(include="object").columns:
        vals = set(df[col].dropna().str.lower().unique())
        if vals and vals.issubset(TRUE_VALS | FALSE_VALS):
            df[col] = df[col].str.lower().map(
                lambda x: 1 if x in TRUE_VALS else (0 if x in FALSE_VALS else np.nan)
            )
            log(f"✅ Converted boolean-like column `{col}` → 0/1 integer")

    # ── STEP 11 · Parse obvious date columns → datetime ──────────────────────
    for col in df.select_dtypes(include="object").columns:
        sample = df[col].dropna().head(30)
        if sample.empty:
            continue
        date_like = sample.apply(
            lambda x: bool(DATE_PATTERN.match(str(x).strip()))
        ).mean()
        if date_like >= 0.80:
            try:
                converted = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True)
                success   = converted.notna().sum()
                if success / max(df[col].notna().sum(), 1) >= 0.80:
                    df[col] = converted
                    log(f"✅ Parsed `{col}` as datetime "
                        f"({success} value(s) converted)")
            except Exception:
                pass  # silently skip unparseable columns

    # ── Final ─────────────────────────────────────────────────────────────────
    if not steps:
        steps.append("✅ Dataset is already clean — no changes needed.")

    return df, steps