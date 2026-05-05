# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                       ui_styles.py                                     ║
# ║   All visual design lives here — colours, typography, component CSS.   ║
# ║   Theme: Professional White & Blue                                     ║
# ║   Call inject_css() once at the top of app.py.                         ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import streamlit as st

# ── Design tokens (mirrors CSS :root variables) ───────────────────────────────
COLORS = {
    "bg":           "#f0f4ff",
    "surface":      "#ffffff",
    "surface2":     "#e8eef9",
    "border":       "#c5d3f0",
    "accent":       "#1a56db",    # ✅ fix: was #f0f4ff (wrong), now proper blue
    "accent2":      "#3b82f6",
    "accent_hover": "#1240b0",
    "text":         "#0f172a",
    "text_muted":   "#475569",
    "success":      "#16a34a",
    "warn":         "#d97706",
    "danger":       "#dc2626",
    "white":        "#ffffff",
}

# ── Main CSS string ───────────────────────────────────────────────────────────
_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

/* ── Design tokens ─────────────────────────────────────────────────────── */
:root {
    --bg:           #f0f4ff;
    --surface:      #ffffff;
    --surface2:     #e8eef9;
    --border:       #c5d3f0;
    --accent:       #1a56db;
    --accent2:      #3b82f6;
    --accent-hover: #1240b0;
    --text:         #0f172a;
    --text-muted:   #475569;
    --success:      #16a34a;
    --warn:         #d97706;
    --danger:       #dc2626;
    --white:        #ffffff;
    --radius:       10px;
    --shadow:       0 1px 4px rgba(26,86,219,0.08), 0 4px 16px rgba(26,86,219,0.06);
}

/* ── Base ──────────────────────────────────────────────────────────────── */
html, body, [class*="css"], .main {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 15px !important;
}

/* ── Sidebar ───────────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 2px solid var(--border) !important;
    box-shadow: 2px 0 12px rgba(26,86,219,0.07) !important;
}
[data-testid="stSidebar"] * {
    color: var(--text) !important;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: var(--accent) !important;
}

/* ── Typography ────────────────────────────────────────────────────────── */
h1 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 800 !important;
    color: var(--accent) !important;
    letter-spacing: -0.5px !important;
    font-size: 2rem !important;
}
h2 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    color: var(--text) !important;
    font-size: 1.4rem !important;
}
h3 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    color: var(--text) !important;
    font-size: 1.1rem !important;
}
h4, h5 {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    color: var(--text) !important;
}
p, li, span {
    color: var(--text) !important;
    font-weight: 400 !important;
}
strong, b {
    font-weight: 700 !important;
    color: var(--text) !important;
}
label {
    font-weight: 600 !important;
    color: var(--text) !important;
    font-size: .88rem !important;
}

/* ── Metric cards ──────────────────────────────────────────────────────── */
[data-testid="metric-container"] {
    background: var(--surface) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: var(--radius) !important;
    padding: 18px 20px !important;
    box-shadow: var(--shadow) !important;
}
[data-testid="stMetricLabel"] {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    font-size: .78rem !important;
    text-transform: uppercase !important;
    letter-spacing: .6px !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Inter', sans-serif !important;
    font-weight: 800 !important;
    color: var(--accent) !important;
    font-size: 1.6rem !important;
}
[data-testid="stMetricDelta"] {
    font-weight: 600 !important;
    font-size: .8rem !important;
}

/* ── Buttons ───────────────────────────────────────────────────────────── */
.stButton > button {
    background: #ffffff !important;
    color: #0f172a !important;
    font-weight: 700 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .88rem !important;
    border: 2px solid #1a56db !important;
    border-radius: var(--radius) !important;
    padding: 8px 18px !important;
    letter-spacing: .3px !important;
    box-shadow: none !important;
    transition: background .18s, box-shadow .18s, transform .1s !important;
}
.stButton > button:hover {
    background: #e8eef9 !important;
    border-color: #1240b0 !important;
    color: #1240b0 !important;
    transform: translateY(-1px) !important;
}
.stButton > button:active {
    transform: translateY(0) !important;
}

/* ── Download button ───────────────────────────────────────────────────── */
[data-testid="stDownloadButton"] > button {
    background: var(--white) !important;
    color: var(--white) !important;
    font-weight: 700 !important;
    border-radius: var(--radius) !important;
   
    border-color: #1240b0 !important;
    box-shadow: 0 2px 8px rgba(26,86,219,0.25) !important;
}
[data-testid="stDownloadButton"] > button:hover {
    background: #c5d3f0 !important;
    transform: translateY(-1px) !important;
}

/* ── Chat bubbles ──────────────────────────────────────────────────────── */
.user-msg {
    background: var(--surface2);
    border-left: 4px solid var(--accent2);
    border-radius: 8px;
    padding: 12px 16px;
    margin: 10px 0;
    font-size: .93rem;
    font-weight: 500;
    color: var(--text);
    box-shadow: 0 1px 4px rgba(26,86,219,0.07);
}
.bot-msg {
    background: var(--white);
    border-left: 4px solid var(--accent);
    border-radius: 8px;
    padding: 12px 16px;
    margin: 10px 0;
    font-size: .93rem;
    line-height: 1.7;
    color: var(--text);
    box-shadow: 0 1px 4px rgba(26,86,219,0.07);
    border: 1px solid var(--border);
}

/* ── DataFrames ────────────────────────────────────────────────────────── */
[data-testid="stDataFrame"] {
    border: 1.5px solid var(--border) !important;
    border-radius: var(--radius) !important;
    box-shadow: var(--shadow) !important;
    background: var(--surface) !important;
}

/* ── Form inputs ───────────────────────────────────────────────────────── */
.stSelectbox > div > div,
.stTextInput > div > div,
.stTextArea > div > div {
    background: var(--surface) !important;
    border: 1.5px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: var(--radius) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
}
.stSelectbox > div > div:focus-within,
.stTextInput > div > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(26,86,219,0.12) !important;
}
input, textarea, select {
    color: var(--text) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
}

/* ── Tabs ──────────────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: #ffffff !important;
    border-radius: 12px !important;
    padding: 6px !important;
    gap: 6px !important;
    border: 2px solid #c5d3f0 !important;
    box-shadow: 0 2px 8px rgba(26,86,219,0.08) !important;
}
.stTabs [role="tab"] {
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    color: #0f172a !important;
    font-size: .84rem !important;
    border-radius: 8px !important;
    padding: 8px 20px !important;
    border: 2px solid transparent !important;
    background: #ffffff !important;
    transition: all .18s ease !important;
    letter-spacing: .1px !important;
}
.stTabs [role="tab"]:hover {
    border: 2px solid #1a56db !important;
    color: #1a56db !important;
    background: #f0f4ff !important;
}
.stTabs [aria-selected="true"] {
    background: #ffffff !important;
    color: #1a56db !important;
    font-weight: 800 !important;
    box-shadow: 0 2px 8px rgba(26,86,219,0.15) !important;
}

/* ── Alerts ────────────────────────────────────────────────────────────── */
.stAlert {
    border-radius: var(--radius) !important;
    font-size: .88rem !important;
    font-weight: 500 !important;
    border-left-width: 4px !important;
}

/* ── Inline code ───────────────────────────────────────────────────────── */
code {
    background: var(--surface2) !important;
    color: var(--accent) !important;
    padding: 2px 7px !important;
    border-radius: 5px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: .85em !important;
    font-weight: 600 !important;
    border: 1px solid var(--border) !important;
}

/* ── Code blocks ───────────────────────────────────────────────────────── */
.stCodeBlock, pre {
    background: #f8faff !important;
    border: 1.5px solid var(--border) !important;
    border-radius: var(--radius) !important;
}

/* ── Dividers ──────────────────────────────────────────────────────────── */
hr {
    border: none !important;
    border-top: 1.5px solid var(--border) !important;
    margin: 18px 0 !important;
}

/* ── File uploader ─────────────────────────────────────────────────────── */
[data-testid="stFileUploader"] {
    background: var(--surface) !important;
    border: 2px dashed var(--border) !important;
    border-radius: var(--radius) !important;
    transition: border-color .2s !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--accent) !important;
}

/* ── Expanders ─────────────────────────────────────────────────────────── */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: var(--radius) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    color: var(--text) !important;
}
.streamlit-expanderContent {
    background: var(--surface) !important;
    border: 1.5px solid var(--border) !important;
    border-top: none !important;
    border-radius: 0 0 var(--radius) var(--radius) !important;
}

/* ── Slider ────────────────────────────────────────────────────────────── */
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background: var(--accent) !important;
    border-color: var(--accent) !important;
}

/* ── Radio ─────────────────────────────────────────────────────────────── */
[data-testid="stRadio"] label {
    font-weight: 600 !important;
    color: var(--text) !important;
}

/* ── Severity badges ───────────────────────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: .75rem;
    font-weight: 700;
    margin: 2px;
    font-family: 'Inter', sans-serif;
    letter-spacing: .4px;
    text-transform: uppercase;
}
.badge-green  { background: #dcfce7; color: #15803d; border: 1.5px solid #86efac; }
.badge-red    { background: #fee2e2; color: #b91c1c; border: 1.5px solid #fca5a5; }
.badge-yellow { background: #fef9c3; color: #a16207; border: 1.5px solid #fde047; }

/* ── Scrollbar ─────────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--surface2); border-radius: 4px; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent2); }
"""


def inject_css() -> None:
    """Inject the full CSS into the Streamlit page. Call once in app.py."""
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)


# ── Reusable HTML component builders ─────────────────────────────────────────

def feature_card(icon: str, title: str, description: str) -> str:
    """Return HTML for a landing-page feature card."""
    return f"""
<div style='background:{COLORS["surface"]};border:1.5px solid {COLORS["border"]};
            border-radius:12px;padding:28px;height:100%;
            box-shadow:0 2px 12px rgba(26,86,219,0.08)'>
    <div style='font-size:2.2rem;margin-bottom:10px'>{icon}</div>
    <h3 style='color:{COLORS["accent"]};font-family:Inter,sans-serif;
               font-weight:800;margin:0 0 8px;font-size:1.1rem'>{title}</h3>
    <p style='color:{COLORS["text_muted"]};font-size:.88rem;
              line-height:1.6;margin:0;font-weight:400'>{description}</p>
</div>"""


def cleaning_summary_card(rows_removed: int, null_removed: int,
                           final_rows: int, final_cols: int) -> str:
    """Return HTML for the export-tab cleaning summary card."""
    return f"""
<div style='background:{COLORS["surface"]};border:1.5px solid {COLORS["border"]};
            border-radius:12px;padding:24px;margin-bottom:20px;
            box-shadow:0 2px 12px rgba(26,86,219,0.08)'>
    <h4 style='color:{COLORS["accent"]};font-family:Inter,sans-serif;
               font-weight:800;margin:0 0 16px;font-size:1rem;
               letter-spacing:.3px;text-transform:uppercase'>
        📊 Cleaning Summary
    </h4>
    <p style='margin:6px 0;font-weight:500;color:{COLORS["text"]}'>
        Rows removed (duplicates):&nbsp;
        <b style='color:{COLORS["accent"]};font-weight:700'>{rows_removed}</b>
    </p>
    <p style='margin:6px 0;font-weight:500;color:{COLORS["text"]}'>
        Null cells fixed:&nbsp;
        <b style='color:{COLORS["accent"]};font-weight:700'>{null_removed}</b>
    </p>
    <p style='margin:6px 0;font-weight:500;color:{COLORS["text"]}'>
        Final shape:&nbsp;
        <b style='color:{COLORS["accent"]};font-weight:700'>{final_rows} × {final_cols}</b>
    </p>
</div>"""


def severity_badge(severity: str) -> str:
    """Return an HTML badge span for the given severity level."""
    cls_map = {"high": "badge-red", "medium": "badge-yellow", "low": "badge-green"}
    cls = cls_map.get(severity, "badge-green")
    return f"<span class='badge {cls}'>{severity.upper()}</span>"


def user_bubble(text: str) -> str:
    """Return HTML for a user chat bubble."""
    return f'<div class="user-msg">🧑&nbsp; {text}</div>'


def bot_bubble_header() -> str:
    """Return HTML for the bot chat bubble header (content streamed separately)."""
    return '<div class="bot-msg">🤖&nbsp;</div>'





def section_header(title: str, subtitle: str = "") -> str:
    """Return HTML for a bold section header with optional subtitle."""
    sub = (
        f"<p style='color:{COLORS['text_muted']};font-size:.85rem;"
        f"margin:4px 0 0;font-weight:400'>{subtitle}</p>"
    ) if subtitle else ""
    return f"""
<div style='margin-bottom:16px'>
    <h3 style='color:{COLORS["text"]};font-family:Inter,sans-serif;
               font-weight:700;margin:0;font-size:1.05rem'>{title}</h3>
    {sub}
</div>"""