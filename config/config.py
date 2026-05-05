# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                        config.py                                        ║
# ║           Central configuration — edit this file to customise           ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# ── Ollama / LLM settings ─────────────────────────────────────────────────────
OLLAMA_HOST  : str = "http://127.0.0.1:11434"
MODEL_NAME   : str = "qwen2.5:7b-instruct-q4_K_M"

# ── App metadata ──────────────────────────────────────────────────────────────
APP_TITLE    : str = "Data-Talk-AI"
APP_ICON     : str = "🤖"
APP_SUBTITLE : str = "AI-powered data cleaning assistant by Qwen"

# ── MySQL database settings ───────────────────────────────────────────────────
DB_HOST     : str = "localhost"   # change if remote
DB_PORT     : int = 3306
DB_NAME     : str = "autograph_ai_user"    # create this DB in MySQL first
DB_USER     : str = "root"        # your MySQL username
DB_PASSWORD : str = ""  # your MySQL password

# ── Supported upload formats ──────────────────────────────────────────────────
SUPPORTED_FORMATS : list = ["csv", "xlsx", "xls"]

# ── Data-issue severity thresholds (% of null values per column) ──────────────
NULL_HIGH_THRESHOLD   : float = 30.0   # >30 % → high severity
NULL_MEDIUM_THRESHOLD : float = 10.0   # >10 % → medium severity
                                        # ≤10 % → low severity

# ── Outlier detection ─────────────────────────────────────────────────────────
IQR_MULTIPLIER : float = 1.5           # standard Tukey fence

# ── UI — Quick-prompt chips shown in the chat tab ─────────────────────────────
QUICK_PROMPTS : list = [
    "Summarise all data quality issues",
    "How to handle missing values in this dataset?",
    "Show me how to remove outliers",
    "Suggest column type conversions",
    "Write code to standardise text columns",
    "Identify potential data entry errors",
]
