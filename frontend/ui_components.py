# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                     ui_components.py                                   ║
# ║   Streamlit tab renderers — one function per tab.                      ║
# ║   Fixes:                                                               ║
# ║     • Input box + buttons hidden while LLM is streaming                ║
# ║     • Skeleton loader shown while waiting for first token              ║
# ║     • Chat history persists after streaming ends                       ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import re
import io
import streamlit as st
import pandas as pd
from datetime import datetime

from backend.backend import (
    stream_llm,
    build_analysis_prompt,
    build_report_prompt,
    detect_issues,
    get_data_summary,
)
from frontend.ui_styles import severity_badge, user_bubble, bot_bubble_header
from config.config import QUICK_PROMPTS


# ══════════════════════════════════════════════════════════════════════════════
#  SKELETON  LOADER  HTML
# ══════════════════════════════════════════════════════════════════════════════

_SKELETON_HTML = """
<div style='padding:16px 0'>
  <style>
    @keyframes shimmer {
      0%   { background-position: -800px 0 }
      100% { background-position:  800px 0 }
    }
    .skel {
      background: linear-gradient(90deg,
        #e8eef9 25%, #d0daf5 50%, #e8eef9 75%);
      background-size: 800px 100%;
      animation: shimmer 1.4s infinite linear;
      border-radius: 6px;
      height: 14px;
      margin-bottom: 10px;
    }
    .skel-label {
      font-size:.78rem;font-weight:600;color:#475569;
      text-transform:uppercase;letter-spacing:.5px;
      margin-bottom:10px;font-family:Inter,sans-serif;
      display:flex;align-items:center;gap:6px;
    }
    .dot-pulse {
      display:inline-flex;gap:4px;align-items:center;
    }
    .dot-pulse span {
      width:6px;height:6px;border-radius:50%;
      background:#1a56db;
      animation: blink 1.2s infinite;
    }
    .dot-pulse span:nth-child(2){animation-delay:.2s}
    .dot-pulse span:nth-child(3){animation-delay:.4s}
    @keyframes blink {
      0%,80%,100%{opacity:.15} 40%{opacity:1}
    }
  </style>

  <div class="skel-label">
    🤖&nbsp; Qwen is thinking
    <div class="dot-pulse">
      <span></span><span></span><span></span>
    </div>
  </div>

  <div class="skel" style="width:92%"></div>
  <div class="skel" style="width:78%"></div>
  <div class="skel" style="width:85%"></div>
  <div class="skel" style="width:60%"></div>
  <div class="skel" style="width:88%;margin-top:16px"></div>
  <div class="skel" style="width:72%"></div>
</div>
"""


# ══════════════════════════════════════════════════════════════════════════════
#  SHARED  STREAMING  HELPER
# ══════════════════════════════════════════════════════════════════════════════

def stream_into(placeholder, prompt: str, system: str = "") -> str:
    """
    1. Shows a skeleton loader until the first token arrives.
    2. Streams tokens into the placeholder word-by-word with ▌ cursor.
    3. Returns the fully assembled response string.
    """
    full_text = ""
    first_token = True

    for token in stream_llm(prompt, system):
        if first_token:
            # Replace skeleton with actual text on first real token
            first_token = False
        full_text += token
        placeholder.markdown(full_text + " ▌")

    placeholder.markdown(full_text)   # final render, cursor removed
    return full_text


def _stream_with_skeleton(prompt: str, system: str = "") -> str:
    """
    Show skeleton → stream tokens → return full reply.
    Uses two placeholders: one for skeleton (cleared on first token),
    one for the live text.
    """
    skeleton_ph = st.empty()
    stream_ph   = st.empty()

    skeleton_ph.markdown(_SKELETON_HTML, unsafe_allow_html=True)

    full_text   = ""
    first_token = True

    for token in stream_llm(prompt, system):
        if first_token:
            skeleton_ph.empty()   # hide skeleton as soon as text starts
            first_token = False
        full_text += token
        stream_ph.markdown(full_text + " ▌")

    stream_ph.markdown(full_text)
    return full_text


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 1  –  AI CHAT ASSISTANT
# ══════════════════════════════════════════════════════════════════════════════

def render_chat_tab(df_clean: pd.DataFrame) -> None:
    """
    Render the AI Chat tab.

    Key behaviour:
    • Input box + Send/Clear buttons are HIDDEN while LLM is streaming
      (using st.session_state.is_streaming flag).
    • Skeleton loader shown until first token arrives.
    • Chat history persists: reply saved to state before st.rerun().
    """

    # ── Streaming flag init ───────────────────────────────────────────────────
    if "is_streaming" not in st.session_state:
        st.session_state.is_streaming = False

    st.markdown("### 💬 Chat with Qwen")
    st.markdown(
        "<p style='color:#475569;font-size:.85rem'>"
        "Responses stream token-by-token — watch Qwen think in real time.</p>",
        unsafe_allow_html=True,
    )

    # ── Quick-prompt chips (hidden while streaming) ───────────────────────────
    if not st.session_state.is_streaming:
        st.markdown("**Quick prompts:**")
        chip_cols = st.columns(3)
        for i, chip in enumerate(QUICK_PROMPTS):
            if chip_cols[i % 3].button(chip, key=f"chip_{i}"):
                # Mark streaming started → hides input on next render
                st.session_state.is_streaming = True
                st.session_state.chat.append({"role": "user", "content": chip})

                # Render user bubble
                st.markdown(user_bubble(chip), unsafe_allow_html=True)
                st.markdown(bot_bubble_header(), unsafe_allow_html=True)

                # Stream with skeleton loader
                reply = _stream_with_skeleton(
                    build_analysis_prompt(df_clean, chip)
                )

                # Save reply + clear streaming flag BEFORE rerun
                st.session_state.chat.append({"role": "assistant", "content": reply})
                st.session_state.is_streaming = False
                st.rerun()

    st.markdown("---")

    # ── Render persistent chat history ───────────────────────────────────────
    for msg in st.session_state.chat:
        if msg["role"] == "user":
            st.markdown(user_bubble(msg["content"]), unsafe_allow_html=True)
        else:
            st.markdown(bot_bubble_header(), unsafe_allow_html=True)
            _render_assistant_message(msg["content"])

    # ── Input + buttons — HIDDEN during streaming ─────────────────────────────
    if not st.session_state.is_streaming:
        st.markdown("")   # spacing

        user_input = st.text_input(
            "Ask DataMind…",
            placeholder="e.g. 'How do I fix the missing Age column?'",
            key="chat_input",
            label_visibility="collapsed",
        )

        btn_c1, btn_c2, _ = st.columns([2, 2, 8])
        send_clicked  = btn_c1.button("Send →",   key="send_btn")
        clear_clicked = btn_c2.button("🗑 Clear", key="clear_btn")

        if clear_clicked:
            st.session_state.chat = []
            st.rerun()

        if send_clicked and user_input.strip():
            st.session_state.is_streaming = True
            st.session_state.chat.append({"role": "user", "content": user_input})

            # Show user bubble immediately
            st.markdown(user_bubble(user_input), unsafe_allow_html=True)
            st.markdown(bot_bubble_header(), unsafe_allow_html=True)

            # Stream with skeleton
            full_reply = _stream_with_skeleton(
                build_analysis_prompt(df_clean, user_input)
            )

            # Save + clear flag before rerun
            st.session_state.chat.append({"role": "assistant", "content": full_reply})
            st.session_state.is_streaming = False
            st.rerun()

    else:
        # ── Streaming in progress — show a "please wait" notice ───────────────
        st.markdown(
            "<div style='background:#e8eef9;border:1.5px solid #c5d3f0;"
            "border-radius:10px;padding:12px 16px;margin-top:12px;"
            "font-size:.85rem;color:#1a56db;font-weight:600'>"
            "⏳ Generating response — input disabled until complete…"
            "</div>",
            unsafe_allow_html=True,
        )


def _render_assistant_message(content: str) -> None:
    """Split assistant message on code fences and render each part correctly."""
    # Normalise ~~~ fences → ``` so st.code() handles them correctly
    content = re.sub(r"~~~(\w*)", r"```\1", content)
    content = re.sub(r"~~~", "```", content)

    parts = re.split(r"(```[\s\S]*?```)", content)
    for part in parts:
        if part.startswith("```"):
            lang_m = re.match(r"```(\w*)\n?", part)
            lang   = lang_m.group(1) if lang_m else "python"
            code   = re.sub(r"```\w*\n?", "", part).replace("```", "").strip()
            st.code(code, language=lang or "python")
        elif part.strip():
            st.markdown(part)




# ══════════════════════════════════════════════════════════════════════════════
#  TAB 2  –  ISSUE DETECTOR
# ══════════════════════════════════════════════════════════════════════════════

def render_issues_tab(df_clean: pd.DataFrame) -> None:
    """Render the Automated Issue Detection tab."""
    st.markdown("### 🔍 Automated Issue Detection")
    issues = detect_issues(df_clean)

    if not issues:
        st.success("🎉 No major data quality issues detected!")
    else:
        for issue in issues:
            sev  = issue["severity"]
            icon = "🔴" if sev == "high" else "🟡" if sev == "medium" else "🟢"

            with st.expander(f"{icon} {issue['type']}"):
                st.markdown(severity_badge(sev), unsafe_allow_html=True)
                st.markdown(f"**Detail:** {issue['detail']}")
                st.markdown("**Suggested fix:**")
                st.code(issue["fix"], language="python")

                if st.button(
                    "🤖 Explain with AI",
                    key=f"explain_{issue['type']}",
                ):
                    st.markdown(
                        _SKELETON_HTML, unsafe_allow_html=True
                    )   # show skeleton
                    exp_ph = st.empty()
                    stream_into(
                        exp_ph,
                        build_analysis_prompt(
                            df_clean,
                            f"Explain this issue and how to fix it: "
                            f"{issue['type']} — {issue['detail']}",
                        ),
                    )

    st.markdown("---")
    st.markdown("### 🔬 AI Deep Analysis")
    if st.button("🧠 Run Full AI Analysis"):
        deep_ph = st.empty()
        full = _stream_with_skeleton(
            build_analysis_prompt(
                df_clean,
                "Perform a comprehensive data quality analysis. "
                "List ALL issues found, their severity, and provide a "
                "prioritised cleaning plan with Python code for each step.",
            )
        )
        deep_ph.markdown(full)

    if st.session_state.get("auto_steps"):
        st.markdown("---")
        st.markdown("### ✅ Auto-Clean Log")
        for step in st.session_state.auto_steps:
            st.markdown(step)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 3  –  DATA PREVIEW
# ══════════════════════════════════════════════════════════════════════════════

def render_preview_tab(df_raw: pd.DataFrame, df_clean: pd.DataFrame) -> None:
    """Render the Data Preview tab with original / cleaned / diff views."""
    st.markdown("### 📋 Data Preview")

    view_mode = st.radio(
        "View",
        ["Cleaned Data", "Original Data", "Side-by-side Diff"],
        horizontal=True,
    )
    n_rows = st.slider("Rows to show", 5, min(200, len(df_clean)), 20)

    if view_mode == "Cleaned Data":
        st.dataframe(df_clean.head(n_rows), use_container_width=True)
    elif view_mode == "Original Data":
        st.dataframe(df_raw.head(n_rows), use_container_width=True)
    else:
        left, right = st.columns(2)
        with left:
            st.markdown("**Original**")
            st.dataframe(df_raw.head(n_rows), use_container_width=True)
        with right:
            st.markdown("**Cleaned**")
            st.dataframe(df_clean.head(n_rows), use_container_width=True)

    st.markdown(
        f"<p style='color:#475569;font-size:.8rem'>"
        f"Showing {n_rows} of {len(df_clean)} rows</p>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 4  –  COLUMN STATISTICS
# ══════════════════════════════════════════════════════════════════════════════

def render_column_stats_tab(df_clean: pd.DataFrame, summary_clean: dict) -> None:
    """Render the per-column statistics tab."""
    st.markdown("### 📊 Column-level Statistics")
    selected_col = st.selectbox("Select column", df_clean.columns)

    s    = df_clean[selected_col]
    info = summary_clean["col_info"][selected_col]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Data Type", info["dtype"])
    c2.metric("Nulls",     info["nulls"])
    c3.metric("Null %",    f"{info['null_pct']}%")
    c4.metric("Unique",    info["unique"])

    if pd.api.types.is_numeric_dtype(s):
        not_all_null = not s.isnull().all()
        c5, c6, c7, c8 = st.columns(4)
        c5.metric("Mean", round(float(s.mean()), 4) if not_all_null else "N/A")
        c6.metric("Std",  round(float(s.std()),  4) if not_all_null else "N/A")
        c7.metric("Min",  round(float(s.min()),  4) if not_all_null else "N/A")
        c8.metric("Max",  round(float(s.max()),  4) if not_all_null else "N/A")

        st.markdown("**Value distribution:**")
        hist = (
            s.dropna()
            .value_counts()
            .head(20)
            .sort_index()
            .reset_index()
        )
        hist.columns = [selected_col, "count"]
        st.bar_chart(hist.set_index(selected_col))
    else:
        st.markdown("**Top 10 most common values:**")
        vc = s.value_counts().head(10).reset_index()
        vc.columns = [selected_col, "count"]
        st.dataframe(vc, use_container_width=True)

    if st.button(f"🤖 AI analysis of `{selected_col}`"):
        col_ph = st.empty()
        full = _stream_with_skeleton(
            build_analysis_prompt(
                df_clean,
                f"Analyse column '{selected_col}' in detail. "
                "Identify data quality issues and suggest specific cleaning steps with code.",
            )
        )
        col_ph.markdown(full)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 5  –  EXPORT
# ══════════════════════════════════════════════════════════════════════════════

def render_export_tab(
    df_clean: pd.DataFrame,
    summary_raw: dict,
    summary_clean: dict,
) -> None:
    """Render the Export tab with CSV download and AI report generator."""
    from frontend.ui_styles import cleaning_summary_card

    st.markdown("### ⬇️ Export Cleaned Dataset")

    rows_removed = summary_raw["rows"]       - summary_clean["rows"]
    null_removed = summary_raw["null_cells"] - summary_clean["null_cells"]

    st.markdown(
        cleaning_summary_card(
            rows_removed, null_removed,
            df_clean.shape[0], df_clean.shape[1],
        ),
        unsafe_allow_html=True,
    )

    csv_buf = io.StringIO()
    df_clean.to_csv(csv_buf, index=False)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    st.download_button(
        label="⬇️ Download Cleaned CSV",
        data=csv_buf.getvalue().encode("utf-8"),
        file_name=f"cleaned_data_{timestamp}.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.markdown("### 📝 Generate AI Cleaning Report")
    if st.button("🤖 Generate Report"):
        full_report = _stream_with_skeleton(
            build_report_prompt(
                summary_raw,
                summary_clean,
                list(df_clean.columns),
            ),
            system="You are a professional data analyst writing a formal cleaning report with current timestamp.",
        )
        st.download_button(
            "⬇️ Download Report (.txt)",
            full_report.encode("utf-8"),
            file_name=f"cleaning_report_{timestamp}.txt",
            mime="text/plain",
        )