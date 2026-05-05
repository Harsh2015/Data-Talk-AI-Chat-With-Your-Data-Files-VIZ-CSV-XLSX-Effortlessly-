# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                         viz_tab.py                                     ║
# ║   Visualization tab renderer.                                          ║
# ║   Flow: NLP input → LLM parses intent → Plotly chart → LLM insight    ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from backend.viz import parse_viz_request, generate_insight, suggest_charts


# ══════════════════════════════════════════════════════════════════════════════
#  PLOTLY  THEME  — clean white, blue accent
# ══════════════════════════════════════════════════════════════════════════════

_PLOTLY_LAYOUT = dict(
    paper_bgcolor = "#ffffff",
    plot_bgcolor  = "#f8faff",
    font          = dict(family="Inter, sans-serif", color="#0f172a", size=12),
    title_font    = dict(family="Inter, sans-serif", size=15, color="#0f172a"),
    legend        = dict(
        bgcolor     = "#ffffff",
        bordercolor = "#c5d3f0",
        borderwidth = 1,
        font        = dict(size=11),
    ),
    xaxis = dict(
        gridcolor    = "#e8eef9",
        linecolor    = "#c5d3f0",
        tickfont     = dict(size=11),
        title_font   = dict(size=12, color="#475569"),
    ),
    yaxis = dict(
        gridcolor    = "#e8eef9",
        linecolor    = "#c5d3f0",
        tickfont     = dict(size=11),
        title_font   = dict(size=12, color="#475569"),
    ),
    margin = dict(l=40, r=20, t=50, b=40),
    colorway = [
        "#1a56db", "#3b82f6", "#60a5fa", "#93c5fd",
        "#1d4ed8", "#2563eb", "#0ea5e9", "#38bdf8",
    ],
)

_HEATMAP_COLORSCALE = [
    [0.0,  "#fff1f2"],
    [0.25, "#fca5a5"],
    [0.5,  "#f8faff"],
    [0.75, "#93c5fd"],
    [1.0,  "#1a56db"],
]


# ══════════════════════════════════════════════════════════════════════════════
#  CHART  RENDERER
# ══════════════════════════════════════════════════════════════════════════════

def _apply_theme(fig) -> None:
    """Apply the standard white/blue theme to any Plotly figure."""
    fig.update_layout(**_PLOTLY_LAYOUT)


def _aggregate(df: pd.DataFrame, x_col: str, y_col: str, agg: str) -> pd.DataFrame:
    """Aggregate df by x_col using the specified method."""
    if agg == "none" or agg is None or y_col is None:
        return df
    agg_map = {
        "sum":    df.groupby(x_col)[y_col].sum(),
        "mean":   df.groupby(x_col)[y_col].mean(),
        "count":  df.groupby(x_col)[y_col].count(),
        "median": df.groupby(x_col)[y_col].median(),
    }
    if agg in agg_map:
        result = agg_map[agg].reset_index()
        result.columns = [x_col, y_col]
        return result
    return df


def _top_n(df: pd.DataFrame, x_col: str, y_col: str, n: int) -> pd.DataFrame:
    """Keep only top N rows by y_col value."""
    if y_col and y_col in df.columns:
        return df.nlargest(n, y_col)
    return df.head(n)


def render_chart(df: pd.DataFrame, config: dict):
    """
    Build and return a Plotly figure from the parsed config.
    Returns (fig, error_msg).  error_msg is None on success.
    """
    ctype     = config.get("chart_type")
    x_col     = config.get("x_col")
    y_col     = config.get("y_col")
    color_col = config.get("color_col")
    title     = config.get("title", "Chart")
    x_label   = config.get("x_label", x_col or "")
    y_label   = config.get("y_label", y_col or "")
    agg       = config.get("agg", "none")
    top_n     = config.get("top_n")

    try:
        # ── Prepare data ──────────────────────────────────────────────────────
        plot_df = df.copy()

        # Drop nulls in relevant columns
        cols_to_use = [c for c in [x_col, y_col, color_col] if c]
        if cols_to_use:
            plot_df = plot_df.dropna(subset=cols_to_use)

        # Aggregate if needed
        if agg and agg != "none" and x_col and y_col:
            plot_df = _aggregate(plot_df, x_col, y_col, agg)

        # Limit to top N
        if top_n and x_col and y_col:
            plot_df = _top_n(plot_df, x_col, y_col, top_n)

        # ── Build chart ───────────────────────────────────────────────────────

        if ctype == "bar":
            if not x_col or not y_col:
                return None, "Bar chart needs both X and Y columns."
            fig = px.bar(
                plot_df, x=x_col, y=y_col, color=color_col,
                title=title,
                labels={x_col: x_label, y_col: y_label},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
            )
            fig.update_traces(marker_line_width=0, opacity=0.9)

        elif ctype == "line":
            if not x_col or not y_col:
                return None, "Line chart needs both X and Y columns."
            fig = px.line(
                plot_df, x=x_col, y=y_col, color=color_col,
                title=title,
                labels={x_col: x_label, y_col: y_label},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
            )
            fig.update_traces(line_width=2.5)

        elif ctype == "scatter":
            if not x_col or not y_col:
                return None, "Scatter plot needs both X and Y columns."
            fig = px.scatter(
                plot_df, x=x_col, y=y_col, color=color_col,
                title=title,
                labels={x_col: x_label, y_col: y_label},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
                opacity=0.75,
            )
            # Add trendline if both numeric
            if (pd.api.types.is_numeric_dtype(plot_df[x_col]) and
                    pd.api.types.is_numeric_dtype(plot_df[y_col])):
                z = np.polyfit(plot_df[x_col].dropna(), plot_df[y_col].dropna(), 1)
                p = np.poly1d(z)
                x_range = [plot_df[x_col].min(), plot_df[x_col].max()]
                fig.add_traces(go.Scatter(
                    x=x_range, y=p(x_range),
                    mode="lines",
                    name="Trend",
                    line=dict(color="#dc2626", width=1.5, dash="dash"),
                ))

        elif ctype == "histogram":
            if not x_col:
                return None, "Histogram needs an X column."
            fig = px.histogram(
                plot_df, x=x_col, color=color_col,
                title=title,
                labels={x_col: x_label},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
                nbins=30,
                opacity=0.85,
            )
            fig.update_traces(marker_line_width=0.5, marker_line_color="#ffffff")

        elif ctype == "pie":
            if not x_col:
                return None, "Pie chart needs a category column."
            if y_col and y_col in plot_df.columns:
                pie_df = plot_df.groupby(x_col)[y_col].sum().reset_index()
            else:
                pie_df = plot_df[x_col].value_counts().reset_index()
                pie_df.columns = [x_col, "count"]
                y_col = "count"
            # Limit to top 10 slices
            pie_df = pie_df.nlargest(10, y_col)
            fig = px.pie(
                pie_df, names=x_col, values=y_col,
                title=title,
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
                hole=0.35,  # donut style
            )
            fig.update_traces(
                textposition="outside",
                textinfo="percent+label",
                pull=[0.03] * len(pie_df),
            )

        elif ctype == "box":
            if not x_col:
                # Single box
                cols = [c for c in [y_col, x_col] if c]
                if not cols:
                    return None, "Box plot needs at least one column."
                fig = px.box(
                    plot_df, y=cols[0],
                    title=title,
                    color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
                )
            else:
                fig = px.box(
                    plot_df, x=x_col, y=y_col, color=color_col,
                    title=title,
                    labels={x_col: x_label, y_col: y_label or x_col},
                    color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
                )

        elif ctype == "area":
            if not x_col or not y_col:
                return None, "Area chart needs both X and Y columns."
            fig = px.area(
                plot_df, x=x_col, y=y_col, color=color_col,
                title=title,
                labels={x_col: x_label, y_col: y_label},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
            )

        elif ctype == "violin":
            if not x_col:
                return None, "Violin plot needs at least one column."
            fig = px.violin(
                plot_df, x=x_col, y=y_col, color=color_col,
                title=title,
                box=True,
                labels={x_col: x_label, y_col: y_label or ""},
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
            )

        elif ctype == "heatmap":
            num_cols = plot_df.select_dtypes(include=np.number).columns.tolist()
            if len(num_cols) < 2:
                return None, "Heatmap needs at least 2 numeric columns."
            corr = plot_df[num_cols].corr()
            fig = px.imshow(
                corr,
                title=title or "Correlation Heatmap",
                color_continuous_scale=_HEATMAP_COLORSCALE,
                aspect="auto",
                text_auto=".2f",
            )
            fig.update_traces(textfont_size=10)

        elif ctype == "funnel":
            if not x_col or not y_col:
                return None, "Funnel chart needs both X and Y columns."
            fig = px.funnel(
                plot_df, x=y_col, y=x_col,
                title=title,
                color_discrete_sequence=_PLOTLY_LAYOUT["colorway"],
            )

        else:
            return None, f"Unsupported chart type: `{ctype}`"

        _apply_theme(fig)
        return fig, None

    except Exception as e:
        return None, f"Chart render error: {e}"


# ══════════════════════════════════════════════════════════════════════════════
#  INSIGHT  BOX  HTML
# ══════════════════════════════════════════════════════════════════════════════

def _insight_box(text: str) -> str:
    return f"""
<div style='background:#f0f4ff;border:1.5px solid #c5d3f0;border-left:4px solid #1a56db;
            border-radius:10px;padding:12px 16px;margin-top:10px'>
  <div style='font-size:.72rem;font-weight:800;color:#1a56db;text-transform:uppercase;
              letter-spacing:.5px;margin-bottom:5px;font-family:Inter,sans-serif'>
    💡 AI Insight
  </div>
  <p style='font-size:.88rem;font-weight:500;color:#0f172a;margin:0;
            line-height:1.65;font-family:Inter,sans-serif'>{text}</p>
</div>"""


def _error_box(text: str) -> str:
    return f"""
<div style='background:#fff1f2;border:1.5px solid #fca5a5;border-left:4px solid #dc2626;
            border-radius:10px;padding:12px 16px;margin-top:8px'>
  <span style='font-size:.85rem;font-weight:700;color:#7f1d1d;
               font-family:Inter,sans-serif'>⚠️ {text}</span>
</div>"""


def _config_pills(config: dict) -> str:
    """Render chart config as small pills for transparency."""
    parts = []
    if config.get("chart_type"):
        parts.append(f"📊 {config['chart_type'].title()}")
    if config.get("x_col"):
        parts.append(f"X: {config['x_col']}")
    if config.get("y_col"):
        parts.append(f"Y: {config['y_col']}")
    if config.get("color_col"):
        parts.append(f"Color: {config['color_col']}")
    if config.get("agg") and config["agg"] != "none":
        parts.append(f"Agg: {config['agg']}")
    if config.get("top_n"):
        parts.append(f"Top {config['top_n']}")

    pills_html = "".join(
        f"<span style='background:#f0f4ff;border:1px solid #c5d3f0;border-radius:20px;"
        f"padding:2px 9px;font-size:.68rem;font-weight:700;color:#1a56db;"
        f"font-family:Inter,sans-serif;margin-right:4px'>{p}</span>"
        for p in parts
    )
    return f"<div style='margin:6px 0 10px'>{pills_html}</div>"


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN  TAB  RENDERER
# ══════════════════════════════════════════════════════════════════════════════

def render_viz_tab(df: pd.DataFrame) -> None:
    """
    Render the full Visualize tab.
    NLP input → LLM config → Plotly chart → LLM insight.
    """

    # ── Session state init ────────────────────────────────────────────────────
    if "viz_history" not in st.session_state:
        st.session_state.viz_history = []   # list of {query, config, insight}

    st.markdown(
        "<p style='color:#475569;font-size:.85rem;margin-bottom:14px'>"
        "Type what you want to visualize in plain English — Qwen will parse it and render the chart instantly.</p>",
        unsafe_allow_html=True,
    )

    # ── Smart suggestions ─────────────────────────────────────────────────────
    suggestions = suggest_charts(df)
    if suggestions:
        st.markdown(
            "<div style='font-size:.72rem;font-weight:800;color:#94a3b8;"
            "text-transform:uppercase;letter-spacing:.6px;margin-bottom:6px'>"
            "Quick suggestions</div>",
            unsafe_allow_html=True,
        )
        sug_cols = st.columns(min(len(suggestions), 3))
        for i, sug in enumerate(suggestions):
            if sug_cols[i % 3].button(
                f"{sug['icon']} {sug['label']}",
                key=f"sug_{i}",
                use_container_width=True,
            ):
                _run_viz(df, sug["query"])
                st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ── NLP input ─────────────────────────────────────────────────────────────
    col_input, col_btn = st.columns([8, 1])
    viz_query = col_input.text_input(
        "Visualize",
        placeholder="e.g. 'Bar chart of Balance by CustomerType' or 'Scatter Age vs Salary'",
        key="viz_input",
        label_visibility="collapsed",
    )
    gen_clicked = col_btn.button("→", key="viz_gen_btn", use_container_width=True)

    if gen_clicked and viz_query.strip():
        _run_viz(df, viz_query.strip())
        st.rerun()

    st.markdown("---")

    # ── Render viz history ────────────────────────────────────────────────────
    if not st.session_state.viz_history:
        st.markdown(
            "<div style='text-align:center;padding:40px 0;color:#94a3b8;"
            "font-size:.9rem;font-weight:500;font-family:Inter,sans-serif'>"
            "📊 No charts yet — type a request above or click a suggestion"
            "</div>",
            unsafe_allow_html=True,
        )
        return

    # Show most recent chart first
    for i, entry in enumerate(reversed(st.session_state.viz_history)):
        query   = entry["query"]
        config  = entry["config"]
        insight = entry["insight"]

        # Header row
        hcol1, hcol2 = st.columns([9, 1])
        hcol1.markdown(
            f"<div style='font-size:.82rem;font-weight:700;color:#0f172a;"
            f"font-family:Inter,sans-serif;padding:4px 0'>"
            f"🧑 {query}</div>",
            unsafe_allow_html=True,
        )
        if hcol2.button("🗑", key=f"del_viz_{i}", help="Remove this chart"):
            idx = len(st.session_state.viz_history) - 1 - i
            st.session_state.viz_history.pop(idx)
            st.rerun()

        # Error state
        if config.get("error"):
            st.markdown(_error_box(config["error"]), unsafe_allow_html=True)
            st.markdown("---")
            continue

        # Config pills
        st.markdown(_config_pills(config), unsafe_allow_html=True)

        # Chart
        fig, err = render_chart(df, config)
        if err:
            st.markdown(_error_box(err), unsafe_allow_html=True)
        else:
            st.plotly_chart(
                fig,
                use_container_width=True,
                key=f"plotly_chart_{i}_{len(st.session_state.viz_history)}",
                config={
                    "displayModeBar": True,
                    "modeBarButtonsToRemove": ["sendDataToCloud"],
                    "displaylogo": False,
                },
            )

        # Insight
        if insight:
            st.markdown(_insight_box(insight), unsafe_allow_html=True)

        st.markdown(
            "<div style='height:1px;background:#e8eef9;margin:14px 0'></div>",
            unsafe_allow_html=True,
        )

    # Clear all button
    if st.session_state.viz_history:
        if st.button("🗑 Clear all charts", key="clear_viz"):
            st.session_state.viz_history = []
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  INTERNAL  RUNNER
# ══════════════════════════════════════════════════════════════════════════════

def _run_viz(df: pd.DataFrame, query: str) -> None:
    """Parse query, generate chart config, generate insight, save to history."""
    with st.spinner("Qwen is parsing your request…"):
        config = parse_viz_request(query, df)

    insight = ""
    if not config.get("error"):
        with st.spinner("Generating insight…"):
            insight = generate_insight(query, df, config)

    st.session_state.viz_history.append({
        "query":   query,
        "config":  config,
        "insight": insight,
    })