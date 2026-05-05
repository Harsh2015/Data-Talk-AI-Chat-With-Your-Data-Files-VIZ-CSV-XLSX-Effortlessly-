# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                         auth_ui.py                                     ║
# ║   Login & Signup — no logo, big bold title, zero wasted space.         ║
# ║   All content at top of page, no scrolling needed.                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import streamlit as st
from db.auth_db import register_user, verify_user


# ══════════════════════════════════════════════════════════════════════════════
#  CSS
# ══════════════════════════════════════════════════════════════════════════════

_AUTH_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

/* ── Strip all Streamlit chrome ────────────────────────────────────────── */
[data-testid="stAppViewContainer"] { background: #ffffff !important; }
[data-testid="stSidebar"]          { display: none !important; }
[data-testid="stHeader"]           { display: none !important; }
[data-testid="stToolbar"]          { display: none !important; }
[data-testid="stDecoration"]       { display: none !important; }
[data-testid="stStatusWidget"]     { display: none !important; }
footer    { display: none !important; }
#MainMenu { display: none !important; }

/* ── Remove ALL default block padding so content starts at very top ─────── */
html, body {
    margin: 0 !important;
    padding: 0 !important;
    background: #ffffff !important;
    font-family: 'Inter', sans-serif !important;
}
.main > div:first-child {
    padding-top: 0 !important;
}
.main .block-container {
    padding-top: 0px !important;
    padding-bottom: 0px !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    max-width: 100% !important;
}
section[data-testid="stMain"] > div {
    padding-top: 0 !important;
    padding-bottom: 0 !important;
}
[class*="css"] {
    background: #ffffff !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Collapse Streamlit element gaps ───────────────────────────────────── */
.element-container          { margin-bottom: 3px !important; margin-top: 0 !important; }
.stTextInput                { margin-bottom: 0 !important; }
div[data-testid="stVerticalBlock"] > div { gap: 0px !important; }
div[data-testid="column"]   { gap: 0 !important; }

/* ── Subtle blobs ───────────────────────────────────────────────────────── */
.blob-1 {
    position: fixed; top: -80px; right: -60px;
    width: 280px; height: 280px; border-radius: 50%;
    background: radial-gradient(circle, rgba(26,86,219,0.07) 0%, transparent 70%);
    pointer-events: none; z-index: 0;
}
.blob-2 {
    position: fixed; bottom: -60px; left: -40px;
    width: 220px; height: 220px; border-radius: 50%;
    background: radial-gradient(circle, rgba(59,130,246,0.05) 0%, transparent 70%);
    pointer-events: none; z-index: 0;
}

/* ── Brand title block ──────────────────────────────────────────────────── */
.auth-brand {
    text-align: center;
    padding: 18px 0 10px;
    margin: 0;
}
.auth-brand h1 {
    font-size: 2.0rem !important;
    font-weight: 900 !important;
    color: #0a0f1e !important;
    margin: 0 0 4px !important;
    letter-spacing: -1px !important;
    line-height: 1.1 !important;
    font-family: 'Inter', sans-serif !important;
}
.auth-brand h1 .blue { color: #1a56db !important; }
.auth-brand .tagline {
    color: #475569 !important;
    font-size: .84rem !important;
    margin: 0 !important;
    font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Thin divider below brand ───────────────────────────────────────────── */
.auth-divider-line {
    border: none;
    border-top: 1.5px solid #e8eef9;
    margin: 10px 0 10px;
}

/* ── Tab underline ──────────────────────────────────────────────────────── */
.tab-underline {
    display: flex;
    gap: 6px;
    margin: 1px 0 10px;
}
.tab-underline-seg {
    flex: 1;
    height: 2.5px;
    border-radius: 3px;
    transition: background .2s ease;
}

/* ── Tab buttons — compact ──────────────────────────────────────────────── */
div[data-testid="column"] .stButton > button {
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    font-size: .78rem !important;
    border-radius: 7px !important;
    padding: 5px 0 !important;
    margin: 0 !important;
    transition: all .13s !important;
    box-shadow: none !important;
    letter-spacing: .2px !important;
    border: 1.5px solid #c5d3f0 !important;
    background: #ffffff !important;
    color: #334155 !important;
    line-height: 1.2 !important;
}
div[data-testid="column"] .stButton > button:hover {
    border-color: #1a56db !important;
    color: #1a56db !important;
    background: #f0f4ff !important;
}

/* ── Form heading ───────────────────────────────────────────────────────── */
.form-heading {
    font-size: .82rem;
    font-weight: 800;
    color: #0a0f1e;
    margin: 0 0 8px;
    font-family: 'Inter', sans-serif;
    display: flex;
    align-items: baseline;
    gap: 6px;
}
.form-sub {
    font-size: .70rem;
    font-weight: 400;
    color: #94a3b8;
}

/* ── Field labels ───────────────────────────────────────────────────────── */
.field-label {
    font-size: .68rem;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 2px;
    display: block;
    letter-spacing: .5px;
    text-transform: uppercase;
    font-family: 'Inter', sans-serif;
}

/* ── Inputs ─────────────────────────────────────────────────────────────── */
.stTextInput > div > div {
    background: #f8faff !important;
    border: 1.5px solid #dde6f8 !important;
    border-radius: 8px !important;
    transition: border-color .14s, box-shadow .14s !important;
    box-shadow: none !important;
}
.stTextInput > div > div:focus-within {
    border-color: #1a56db !important;
    box-shadow: 0 0 0 3px rgba(26,86,219,0.09) !important;
    background: #ffffff !important;
}
.stTextInput > div > div > input {
    color: #0a0f1e !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .88rem !important;
    font-weight: 600 !important;
    padding: 7px 12px !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
.stTextInput > div > div > input::placeholder {
    color: #a0aec0 !important;
    font-weight: 400 !important;
}

/* ── Password strength bar ──────────────────────────────────────────────── */
.strength-wrap { margin: 2px 0 6px; }
.strength-track {
    height: 4px;
    background: #e8eef9;
    border-radius: 4px;
    overflow: hidden;
    margin-bottom: 3px;
}
.strength-fill {
    height: 100%;
    border-radius: 4px;
    transition: width .3s ease, background .3s ease;
}
.strength-text {
    font-size: .66rem;
    font-weight: 800;
    letter-spacing: .5px;
    text-transform: uppercase;
    font-family: 'Inter', sans-serif;
}

/* ── Match indicator ────────────────────────────────────────────────────── */
.match-ok {
    font-size: .70rem; font-weight: 700; color: #15803d;
    margin: 2px 0 4px; font-family: 'Inter', sans-serif;
}
.match-bad {
    font-size: .70rem; font-weight: 700; color: #b91c1c;
    margin: 2px 0 4px; font-family: 'Inter', sans-serif;
}

/* ── Submit button ──────────────────────────────────────────────────────── */
.auth-submit .stButton > button {
    width: 100% !important;
    background: #1a56db !important;
    color: #ffffff !important;
    font-weight: 800 !important;
    font-size: .86rem !important;
    border-radius: 9px !important;
    padding: 10px 0 !important;
    border: none !important;
    letter-spacing: .4px !important;
    box-shadow: 0 3px 10px rgba(26,86,219,0.26) !important;
    transition: background .14s, box-shadow .14s, transform .10s !important;
    margin-top: 4px !important;
    font-family: 'Inter', sans-serif !important;
    text-transform: uppercase !important;
}
.auth-submit .stButton > button:hover {
    background: #1240b0 !important;
    box-shadow: 0 5px 16px rgba(26,86,219,0.34) !important;
    transform: translateY(-1px) !important;
}
.auth-submit .stButton > button:active {
    transform: translateY(0) !important;
}

/* ── Message banners ────────────────────────────────────────────────────── */
.auth-msg-success {
    background: #f0fdf4;
    border: 1.5px solid #4ade80;
    border-left: 4px solid #16a34a;
    border-radius: 8px;
    padding: 8px 12px;
    color: #14532d;
    font-size: .80rem;
    font-weight: 700;
    margin-bottom: 8px;
    font-family: 'Inter', sans-serif;
    animation: msgIn .20s ease;
}
.auth-msg-error {
    background: #fff1f2;
    border: 1.5px solid #fca5a5;
    border-left: 4px solid #dc2626;
    border-radius: 8px;
    padding: 8px 12px;
    color: #7f1d1d;
    font-size: .80rem;
    font-weight: 700;
    margin-bottom: 8px;
    font-family: 'Inter', sans-serif;
    animation: msgIn .20s ease;
}
.auth-msg-warn {
    background: #fffbeb;
    border: 1.5px solid #fcd34d;
    border-left: 4px solid #d97706;
    border-radius: 8px;
    padding: 8px 12px;
    color: #78350f;
    font-size: .80rem;
    font-weight: 700;
    margin-bottom: 8px;
    font-family: 'Inter', sans-serif;
    animation: msgIn .20s ease;
}
@keyframes msgIn {
    from { opacity: 0; transform: translateY(-4px); }
    to   { opacity: 1; transform: translateY(0);    }
}

/* ── Trust row ──────────────────────────────────────────────────────────── */
.trust-row {
    display: flex;
    justify-content: center;
    gap: 14px;
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1.5px solid #edf0f7;
}
.trust-item {
    font-size: .67rem;
    color: #475569;
    font-weight: 600;
    font-family: 'Inter', sans-serif;
}

/* ── Footer ─────────────────────────────────────────────────────────────── */
.auth-footer {
    text-align: center;
    margin-top: 8px;
    font-size: .72rem;
    color: #64748b;
    font-family: 'Inter', sans-serif;
    font-weight: 500;
}
.auth-footer span {
    color: #1a56db !important;
    font-weight: 700 !important;
}
</style>
"""


# ── HTML helpers ──────────────────────────────────────────────────────────────

def _msg_success(text: str) -> str:
    return f"<div class='auth-msg-success'>✅ &nbsp;{text}</div>"

def _msg_error(text: str) -> str:
    return f"<div class='auth-msg-error'>⚠️ &nbsp;{text}</div>"

def _msg_warn(text: str) -> str:
    return f"<div class='auth-msg-warn'>⚠️ &nbsp;{text}</div>"

def _strength_html(password: str) -> str:
    n = len(password)
    if   n < 6:  sev, color, w = "Weak",   "#ef4444", "28%"
    elif n < 10: sev, color, w = "Fair",   "#f59e0b", "60%"
    elif n < 14: sev, color, w = "Good",   "#3b82f6", "82%"
    else:        sev, color, w = "Strong", "#22c55e", "100%"
    return f"""
<div class='strength-wrap'>
  <div class='strength-track'>
    <div class='strength-fill' style='width:{w};background:{color}'></div>
  </div>
  <span class='strength-text' style='color:{color}'>{sev} password</span>
</div>"""


# ══════════════════════════════════════════════════════════════════════════════
#  PUBLIC  ENTRY  POINT
# ══════════════════════════════════════════════════════════════════════════════

def render_auth_page() -> None:
    """
    Render Login or Signup page.
    No logo — just big bold title at top, fields immediately below.
    Sets st.session_state.authenticated + user_email on success.
    Calls st.stop() so main app never renders.
    """
    st.markdown(_AUTH_CSS, unsafe_allow_html=True)
    st.markdown(
        "<div class='blob-1'></div><div class='blob-2'></div>",
        unsafe_allow_html=True,
    )

    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "login"

    # ── Narrow centred column ─────────────────────────────────────────────────
    _, center, _ = st.columns([1, 1.4, 1])

    with center:

        # ── Big bold title — no logo ──────────────────────────────────────────
        st.markdown("""
<div class='auth-brand'>
  <h1>Data-Talk-<span class='blue'>AI</span></h1>
  <p class='tagline'>AI-powered data cleaning &amp; analysis platform</p>
</div>
<hr class='auth-divider-line'>""", unsafe_allow_html=True)

        # ── Tab switcher ──────────────────────────────────────────────────────
        tc1, tc2 = st.columns(2)
        if tc1.button("🔑 Log In",  key="tab_login",  use_container_width=True):
            st.session_state.auth_mode = "login"
            st.rerun()
        if tc2.button("✨ Sign Up", key="tab_signup", use_container_width=True):
            st.session_state.auth_mode = "signup"
            st.rerun()

        # Active underline bar
        is_login = st.session_state.auth_mode == "login"
        st.markdown(f"""
<div class='tab-underline'>
  <div class='tab-underline-seg'
       style='background:{"#1a56db" if is_login else "#e2e8f0"}'></div>
  <div class='tab-underline-seg'
       style='background:{"#e2e8f0" if is_login else "#1a56db"}'></div>
</div>""", unsafe_allow_html=True)

        # ── Message banner placeholder ─────────────────────────────────────────
        msg_ph = st.empty()

        # ══════════════════════════════════════════════════════════════════════
        #  LOGIN  FORM
        # ══════════════════════════════════════════════════════════════════════
        if st.session_state.auth_mode == "login":

            st.markdown(
                "<div class='form-heading'>Welcome back "
                "<span class='form-sub'>· sign in to continue</span></div>",
                unsafe_allow_html=True,
            )

           
            login_email = st.text_input(
                "Email", key="login_email",
                placeholder="you@example.com",
                label_visibility="collapsed",
            )

           
            login_password = st.text_input(
                "Password", key="login_password",
                placeholder="Enter your password",
                type="password",
                label_visibility="collapsed",
            )

            with st.container():
                st.markdown("<div class='auth-submit'>", unsafe_allow_html=True)
                login_btn = st.button(
                    "Log In →", key="login_btn", use_container_width=True
                )
                st.markdown("</div>", unsafe_allow_html=True)

            if login_btn:
                if not login_email.strip() or not login_password.strip():
                    msg_ph.markdown(
                        _msg_error("Please fill in both fields."),
                        unsafe_allow_html=True,
                    )
                else:
                    with st.spinner("Verifying…"):
                        ok, message = verify_user(login_email, login_password)
                    if ok:
                        msg_ph.markdown(
                            _msg_success("Login successful! Loading workspace…"),
                            unsafe_allow_html=True,
                        )
                        st.session_state.authenticated = True
                        st.session_state.user_email    = login_email.strip().lower()
                        st.rerun()
                    else:
                        msg_ph.markdown(
                            _msg_error(message), unsafe_allow_html=True
                        )

            st.markdown("""

""", unsafe_allow_html=True)

        # ══════════════════════════════════════════════════════════════════════
        #  SIGNUP  FORM
        # ══════════════════════════════════════════════════════════════════════
        else:

            st.markdown(
                "<div class='form-heading'>Create account "
                "<span class='form-sub'>· free, no card needed</span></div>",
                unsafe_allow_html=True,
            )

            
            signup_email = st.text_input(
                "Email", key="signup_email",
                placeholder="you@example.com",
                label_visibility="collapsed",
            )

           
            signup_password = st.text_input(
                "Password", key="signup_password",
                placeholder="Password (Minimum 6 characters)",
                type="password",
                label_visibility="collapsed",
            )

            if signup_password:
                st.markdown(_strength_html(signup_password), unsafe_allow_html=True)

            
            signup_confirm = st.text_input(
                "Confirm Password", key="signup_confirm",
                placeholder="Confirm your password",
                type="password",
                label_visibility="collapsed",
            )

            if signup_confirm:
                if signup_password == signup_confirm:
                    st.markdown("<p class='match-ok'>✅ Passwords match</p>",
                                unsafe_allow_html=True)
                else:
                    st.markdown("<p class='match-bad'>❌ Passwords do not match</p>",
                                unsafe_allow_html=True)

            with st.container():
                st.markdown("<div class='auth-submit'>", unsafe_allow_html=True)
                signup_btn = st.button(
                    "Create Account →", key="signup_btn", use_container_width=True
                )
                st.markdown("</div>", unsafe_allow_html=True)

            if signup_btn:
                if not signup_email.strip() or not signup_password or not signup_confirm:
                    msg_ph.markdown(
                        _msg_error("Please fill in all fields."),
                        unsafe_allow_html=True,
                    )
                elif signup_password != signup_confirm:
                    msg_ph.markdown(
                        _msg_error("Passwords do not match."),
                        unsafe_allow_html=True,
                    )
                elif len(signup_password) < 6:
                    msg_ph.markdown(
                        _msg_error("Password must be at least 6 characters."),
                        unsafe_allow_html=True,
                    )
                else:
                    with st.spinner("Creating account…"):
                        ok, message = register_user(signup_email, signup_password)
                    if ok:
                        msg_ph.markdown(
                            _msg_success("Account created! Please log in."),
                            unsafe_allow_html=True,
                        )
                        st.session_state.auth_mode = "login"
                        st.rerun()
                    else:
                        msg_ph.markdown(
                            _msg_error(message), unsafe_allow_html=True
                        )

            st.markdown("""
""", unsafe_allow_html=True)

    st.stop()