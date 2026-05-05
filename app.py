# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                          app.py                                        ║
# ║   Entry point — thin orchestrator only.                                ║
# ║   Run with:  streamlit run app.py                                      ║
# ║                                                                        ║
# ║   File structure:                                                      ║
# ║     app.py            ← you are here (orchestrator)                   ║
# ║     backend.py        ← LLM + data logic                              ║
# ║     ui_styles.py      ← CSS, design tokens, HTML helpers              ║
# ║     ui_components.py  ← Streamlit tab renderers                       ║
# ║     viz_backend.py    ← NLP → chart config via LLM                   ║
# ║     viz_tab.py        ← Visualize tab renderer (Plotly)               ║
# ║     config.py         ← constants & settings                          ║
# ║     auth_db.py        ← MySQL user table, register, verify            ║
# ║     auth_ui.py        ← Login / Signup page renderer                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import streamlit as st
import pandas as pd

# ── Project modules ───────────────────────────────────────────────────────────
from config.config          import APP_TITLE, APP_ICON, APP_SUBTITLE, SUPPORTED_FORMATS
from backend.backend        import check_ollama, get_data_summary, auto_clean
from frontend.ui_styles     import inject_css, feature_card, COLORS
from frontend.ui_components import (
    render_chat_tab,
    render_issues_tab,
    render_preview_tab,
    render_column_stats_tab,
    render_export_tab,
)
from frontend.viz_tab       import render_viz_tab
from db.auth_db             import init_db
from frontend.auth_ui       import render_auth_page


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE  CONFIG  +  CSS
#  Must be the very first Streamlit call.
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()


# ══════════════════════════════════════════════════════════════════════════════
#  DATABASE  INIT
#  Runs once per session — creates the `users` table if it doesn't exist.
# ══════════════════════════════════════════════════════════════════════════════
if "db_ready" not in st.session_state:
    db_ok, db_msg = init_db()
    st.session_state.db_ready = db_ok
    st.session_state.db_msg   = db_msg


# ══════════════════════════════════════════════════════════════════════════════
#  SESSION  STATE  INITIALISATION
#  ⚠️  CRITICAL: every key uses  `if key not in st.session_state`  guard.
#  Without this guard the value gets reset to default on EVERY rerun,
#  which causes chat messages and viz history to vanish.
# ══════════════════════════════════════════════════════════════════════════════
_DEFAULTS: dict = {
    # ── Auth ──────────────────────────────────────────────────────────────────
    "authenticated":       False,   # True after successful login
    "user_email":          "",      # logged-in user's email address
    # ── Data ──────────────────────────────────────────────────────────────────
    "df_raw":              None,    # original uploaded dataframe
    "df_clean":            None,    # working (cleaned) dataframe
    "chat":                [],      # list of {role, content} — NEVER reset except on new upload
    "auto_steps":          [],      # log of auto-clean steps
    "is_streaming":        False,   # True while LLM is generating — hides input
    "last_uploaded_name":  "",      # tracks filename to detect new uploads
    # ── Visualize ─────────────────────────────────────────────────────────────
    "viz_history":         [],      # list of {query, config, insight} dicts
}

for _key, _default in _DEFAULTS.items():
    if _key not in st.session_state:       # ← guard: only set if key is missing
        st.session_state[_key] = _default


# ══════════════════════════════════════════════════════════════════════════════
#  AUTH  GATE
#  If not logged in → show login/signup page and stop.
#  render_auth_page() calls st.stop() internally so nothing below executes.
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.authenticated:
    render_auth_page()


# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR  —  only reached when user is authenticated
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:

    # ── Sidebar CSS ───────────────────────────────────────────────────────────
    st.markdown("""
<style>
section[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #e5e7eb;
}

/* User card */
.user-card {
    background: linear-gradient(135deg, #f0f4ff, #ffffff);
    border: 1px solid #dbeafe;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 8px;
    transition: all 0.25s ease;
}
.user-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(37,99,235,0.15);
}
.user-label {
    font-size: 0.70rem;
    color: #64748b;
    font-weight: 600;
    text-transform: uppercase;
    margin-bottom: 3px;
}
.user-email {
    font-size: 0.95rem;
    color: #1a56db;
    font-weight: 800;
}

/* Section headers */
.sidebar-heading {
    font-size: 0.85rem;
    font-weight: 700;
    color: #0f172a;
    margin: 12px 0 6px;
}

/* File uploader */
.stFileUploader {
    border: 1px dashed #c7d2fe !important;
    border-radius: 10px !important;
    padding: 6px !important;
}

/* Button hover animation */
.stButton > button {
    transition: all 0.2s ease !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
.stButton > button:hover {
    transform: translateY(-2px) scale(1.02);
}
.stButton > button:active {
    transform: scale(0.97);
}

/* Status badge */
.status-badge {
    font-size: 0.80rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 8px;
    display: inline-block;
    margin-bottom: 8px;
}
</style>
""", unsafe_allow_html=True)

    # ── Logged-in user card ───────────────────────────────────────────────────
    st.markdown(f"""
<div class='user-card'>
    <div class='user-label'>Logged in as</div>
    <div class='user-email'>✉️ {st.session_state.user_email}</div>
</div>""", unsafe_allow_html=True)

    # ── Logout button ─────────────────────────────────────────────────────────
    if st.button("⏻ Log Out", key="logout_btn", use_container_width=True):
        for _k in list(st.session_state.keys()):
            del st.session_state[_k]
        st.rerun()

    st.markdown("<hr style='margin:10px 0;border-color:#e8eef9'>", unsafe_allow_html=True)

    # ── Ollama status badge ───────────────────────────────────────────────────
    online       = check_ollama()
    status_color = COLORS["success"] if online else COLORS["danger"]
    st.markdown(
        f"<div class='status-badge' style='background:{status_color}20;"
        f"color:{status_color};border:1px solid {status_color}40'>"
        f"{'🟢 Ollama Connected' if online else '🔴 Ollama Offline'}"
        f"</div>",
        unsafe_allow_html=True,
    )
   

    # ── File upload ───────────────────────────────────────────────────────────
    st.markdown(
        "<div class='sidebar-heading'>📂 Upload Dataset</div>",
        unsafe_allow_html=True,
    )
    uploaded = st.file_uploader(
        "CSV or Excel",
        type=SUPPORTED_FORMATS,
        label_visibility="collapsed",
    )

    if uploaded:
        try:
            is_new_file = (
                uploaded.name != st.session_state.last_uploaded_name
            )

            df = (
                pd.read_csv(uploaded)
                if uploaded.name.lower().endswith(".csv")
                else pd.read_excel(uploaded)
            )

            st.session_state.df_raw   = df
            st.session_state.df_clean = df.copy()

            if is_new_file:
                # Wipe chat, steps, and viz history only on a NEW file upload.
                # Re-uploading the same file keeps all history intact.
                st.session_state.chat               = []
                st.session_state.auto_steps         = []
                st.session_state.is_streaming       = False
                st.session_state.viz_history        = []
                st.session_state.last_uploaded_name = uploaded.name

            st.success(
                f"Loaded **{df.shape[0]}** rows × **{df.shape[1]}** cols"
            )
        except Exception as exc:
            st.error(f"Read error: {exc}")

    st.markdown("<hr style='margin:10px 0;border-color:#e8eef9'>", unsafe_allow_html=True)

    # ── Quick action buttons ──────────────────────────────────────────────────
    st.markdown(
        "<div class='sidebar-heading'>⚡ Quick Actions</div>",
        unsafe_allow_html=True,
    )

    if st.button("🤖 Auto-Clean Dataset", use_container_width=True):
        if st.session_state.df_clean is not None:
            cleaned, steps = auto_clean(st.session_state.df_clean)
            st.session_state.df_clean   = cleaned
            st.session_state.auto_steps = steps
            st.success(f"{len(steps)} cleaning step(s) applied!")
        else:
            st.warning("Upload a dataset first.")

    if st.button("🔄 Reset to Original", use_container_width=True):
        if st.session_state.df_raw is not None:
            st.session_state.df_clean   = st.session_state.df_raw.copy()
            st.session_state.auto_steps = []
            # ⚠️ Do NOT reset chat or viz history — user may want to keep them
            st.success("Data reset to original. Chat history preserved.")
        else:
            st.warning("No original data to reset to.")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN  HEADER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("# 🤖 Data-Talk-AI")
st.markdown(
    f"<p style='color:{COLORS['text_muted']};margin-top:-12px'>{APP_SUBTITLE}</p>",
    unsafe_allow_html=True,
)
st.markdown("---")


# ══════════════════════════════════════════════════════════════════════════════
#  LANDING  PAGE  (no dataset uploaded yet)
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.df_raw is None:
    cards = [
        ("📊", "Upload",
         "Drop any CSV or Excel file in the sidebar to get started."),
        ("🔎", "Ask",
         "Chat with Qwen — responses stream word by word in real time."),
        ("📈", "Visualize",
         "Type any chart request in plain English — Qwen renders it instantly."),
        ("⬇️", "Export",
         "Download your cleaned dataset as CSV with one click."),
    ]
    card_cols = st.columns(4)
    for col, (icon, title, desc) in zip(card_cols, cards):
        col.markdown(feature_card(icon, title, desc), unsafe_allow_html=True)

    st.markdown("---")
    st.info("👈 Upload a dataset from the sidebar to begin.")
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
#  DATASET  LOADED  —  KPI metrics + tabs
# ══════════════════════════════════════════════════════════════════════════════

# Always read from session state — guaranteed current on every rerun
df_raw   : pd.DataFrame = st.session_state.df_raw
df_clean : pd.DataFrame = st.session_state.df_clean

summary_raw   = get_data_summary(df_raw)
summary_clean = get_data_summary(df_clean)

# ── Top KPI metrics ───────────────────────────────────────────────────────────
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric(
    "Rows",
    summary_clean["rows"],
    delta=summary_clean["rows"] - summary_raw["rows"],
)
m2.metric("Columns", summary_clean["columns"])
m3.metric(
    "Missing Cells",
    summary_clean["null_cells"],
    delta=summary_clean["null_cells"] - summary_raw["null_cells"],
    delta_color="inverse",
)
m4.metric("Missing %", f"{summary_clean['null_pct']}%")
m5.metric(
    "Duplicates",
    summary_clean["duplicates"],
    delta=summary_clean["duplicates"] - summary_raw["duplicates"],
    delta_color="inverse",
)

st.markdown("")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "💬 AI Assistant",
    "📈 Visualize",
    "🔍 Issue Detector",
    "📋 Data Preview",
    "📊 Column Stats",
    "⬇️ Export",
])

with tab1:
    render_chat_tab(df_clean)

with tab2:
    render_viz_tab(df_clean)

with tab3:
    render_issues_tab(df_clean)

with tab4:
    render_preview_tab(df_raw, df_clean)

with tab5:
    render_column_stats_tab(df_clean, summary_clean)

with tab6:
    render_export_tab(df_clean, summary_raw, summary_clean)