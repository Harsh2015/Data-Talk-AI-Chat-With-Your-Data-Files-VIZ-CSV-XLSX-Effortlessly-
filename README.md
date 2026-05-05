# 🧹 DataMind — AI Data Cleaning Assistant

> Chat with **qwen2.5:7b** locally to clean, analyse, and export your datasets.  
> Responses stream **word-by-word** in real time.

---

## 📁 Project Structure

```
datamind/
├── app.py              ← Entry point · thin orchestrator · run this
├── backend.py          ← LLM streaming · data logic · issue detection · auto-clean
├── ui_styles.py        ← CSS design tokens · inject_css() · HTML component builders
├── ui_components.py    ← Streamlit tab renderers (one function per tab)
├── config.py           ← All constants & settings (edit here to customise)
└── requirements.txt    ← Python dependencies
```

### Responsibility map

| File | What lives here |
|---|---|
| `app.py` | Page config, session state init, sidebar, KPI metrics, tab wiring |
| `backend.py` | `stream_llm`, `check_ollama`, `get_data_summary`, `build_analysis_prompt`, `detect_issues`, `auto_clean` |
| `ui_styles.py` | `inject_css()`, CSS string, `COLORS` dict, HTML builder helpers |
| `ui_components.py` | `render_chat_tab`, `render_issues_tab`, `render_preview_tab`, `render_column_stats_tab`, `render_export_tab`, `stream_into` |
| `config.py` | `MODEL_NAME`, `OLLAMA_HOST`, severity thresholds, quick prompts |

---

## 🚀 Setup & Run

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Pull the Gemma model (one-time)
ollama pull gemma3:4b

# 3. Ollama starts automatically on Windows.
#    On Linux/Mac run:  ollama serve

# 4. Launch the app
streamlit run app.py
```

Open **http://localhost:8501**

---

## 💬 Example NLP Prompts

- *"Summarise all data quality issues"*
- *"How should I handle missing values in the Age column?"*
- *"Write Python code to remove outliers from Salary"*
- *"Suggest which columns should be converted to datetime"*
- *"Find potential data entry errors"*

---

## 🔧 Customisation

All tuneable settings are in **`config.py`**:

| Setting | Default | Purpose |
|---|---|---|
| `MODEL_NAME` | `gemma3:4b` | Swap to any Ollama model |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Remote Ollama server |
| `NULL_HIGH_THRESHOLD` | `30.0` | % nulls → high severity |
| `NULL_MEDIUM_THRESHOLD` | `10.0` | % nulls → medium severity |
| `IQR_MULTIPLIER` | `1.5` | Tukey fence multiplier |
| `QUICK_PROMPTS` | list | Chip buttons in chat tab |
