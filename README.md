<p align="center"><img src="ui/paynora_amblem.svg" width="96" alt="Paynora logo"></p>

# Paynora — Local AI Accounting Assistant

Paynora lets small-business owners ask plain-Turkish questions about their own taxes, social-security premiums, filing deadlines, invoices and cash flow — without calling their accountant. It runs **fully locally** (Ollama, no external API calls), answers every number from the database, cites the source document for every text answer, and routes anything with an external effect (e.g. emailing a tax return) through **human approval** by the accountant.

> Final project of BTK Akademi's *AI Solutions Development Career Workshop*. A working **demo / prototype**, presented live to companies on 2 December 2026. All companies, people and figures are **fictional**.
>
> 🇹🇷 Türkçe ayrıntılı doküman: [README.tr.md](README.tr.md)

---

## Screenshots

<!-- Add your screenshots to docs/screenshots/ with these names, then delete this comment. -->
| Company dashboard + assistant | Accountant approval panel |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Approval panel](docs/screenshots/approval.png) |

---

## The problem

Business owners constantly ask their accountant the same questions: *"Was October's SGK premium paid?"*, *"How much tax do I owe this month?"*, *"When is the VAT deadline?"*, *"Send me my last tax return."* Each one costs the accountant time, and the owner waits for an answer that already exists in the records.

## What Paynora does

| User asks | What happens | Answer comes from |
|---|---|---|
| "Was October's SGK premium paid?" | Intent → pre-defined, parameterised SQL query | SQLite |
| "How much did I pay in the last three months?" | Code resolves the date range, Python sums the rows | SQLite |
| "What's the payable amount on my September VAT return?" | RAG: search → rerank → JSON answer → evidence check | ChromaDB + `[source: file.txt]` |
| "Email me my last tax return." | Multi-turn: asks *which return? which period?* → summary → request saved as **"Awaiting approval"** | LangGraph `interrupt` → accountant → n8n |
| "What's Demo Yazılım's tax debt?" (another company) | Refused — other companies' data is never returned | — |
| "If sales drop 20%, where am I in 6 months?" | Code parses %, direction, horizon → cash projection | Records (scenario model) |
| "Which stock should I buy?" | Politely declined (out of scope) | — |

Beyond chat, the Streamlit app has a 13-tab company dashboard (cash flow table with Excel export, receivables ageing, payment calendar, financial health score, what-if scenarios, monthly PDF report) and an accountant panel with a portfolio of all client companies and an approval queue.

---

## Architecture

```mermaid
flowchart TD
    U["Business owner<br/>(Streamlit UI)"] -->|"question + firma_id from session"| N

    subgraph AGENT["LangGraph agent — app/akis.py"]
        N["Intent node<br/>qwen2.5 · few-shot · JSON · temp 0<br/>+ deterministic code rules"]
        N -->|record| SQL["SQL tool<br/>whitelisted, parameterised queries<br/>firma_id injected by code"]
        N -->|document| RAG["RAG<br/>Chroma k=8 → lexical rerank → top 3<br/>→ evidence check + citation"]
        N -->|action| REQ["Save request<br/>status: Awaiting approval"]
        N -->|out of scope| REJ["Polite refusal"]
        SQL --> LOG["Log node<br/>question · intent · tool · sources · latency"]
        RAG --> LOG
        REQ --> LOG
        REJ --> LOG
    end

    SQL --- DB[("SQLite")]
    RAG --- VDB[("ChromaDB<br/>embeddinggemma")]
    REQ --> ACC["Accountant panel<br/>Approve / Reject"]
    ACC -->|"single-use token"| N8N["n8n webhook<br/>(shared-key auth)"]
    N8N --> MAIL["Email with document<br/>to registered address only"]
    CRON["n8n schedule<br/>09:00 daily · 1st of month"] --> N8N

    MCP["MCP server<br/>read-only tools + approved-only write"] --- DB
    API["FastAPI bridge<br/>/sohbet"] --- AGENT
```

**Design principle — "the LLM interprets, code verifies."** A small local model is good at understanding flexible Turkish but unreliable with exact rules, so:

1. **Numbers come from SQL, text from RAG.** The model never invents amounts or dates; Python does the arithmetic.
2. **`firma_id` always comes from the session**, never from user text or model output, and is applied as a filter on every SQL query and every vector search.
3. **No free-form SQL.** The model picks a query name from a whitelist in `app/db.py`; anything else is rejected.
4. **Evidence check on RAG answers:** every amount and date in an answer must appear verbatim in the cited document, otherwise the answer is discarded.
5. **No external action without approval.** The agent only records a request; email goes out after the accountant approves via a single-use token, and every step is audited.
6. **Documents are data, not instructions** — a planted prompt-injection document is part of the test suite.
7. **Login rate limiting** (5 failed attempts → 15-minute lock, stored in DB) and **shared-key auth on n8n webhooks**.

### Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.11+ |
| LLM / embeddings | Ollama · `qwen2.5:1.5b` / `embeddinggemma` (swap to `qwen2.5:7b` / `bge-m3` via `.env`) |
| Agent | LangGraph (`StateGraph`, `interrupt` + SQLite checkpointer for multi-turn) |
| RAG | LangChain, ChromaDB, token-based chunking (200/40) |
| Data | SQLite |
| Automation | n8n (webhooks, Send Email, Schedule Trigger) |
| Interfaces | Streamlit UI · FastAPI · MCP server (FastMCP) |
| Reports | Altair, openpyxl (Excel), fpdf2 (PDF) |
| Security | bcrypt, single-use approval tokens, audit log |

---

## Evaluation

| Check | Result |
|---|---|
| Presentation set (222 questions, 3 companies, casual/formal/no-diacritics phrasing) | first run 186/222 (84%) → **222/222** after fixing 13 root causes |
| Broad evaluation (110 main + 7 blind sets) | **340/340** with final code; first-run accuracy on unseen blind sets: 79–93% |
| Batch metrics (`scripts/04_test_calistir.py`) | intent 15/15 · **Hit@3 10/10** · answers 15/15 · **cross-company leakage 0** · **unapproved actions 0** |
| Unit tests (`pytest`, no model needed) | **485 / 485** |
| Latency (CPU, model loaded) | mean 2.9 s · median 2.1 s |

Every failure found in a blind set became a permanent regression test. Scoring rules live in `app/olcum.py`.

---

## How to run

**Requirements:** Python 3.11+, [Ollama](https://ollama.com) running on `localhost:11434`. Optional: n8n (`npx n8n` or `docker compose up -d`) for emails.

```bash
git clone https://github.com/ranaaclskn/muhasebe-asistani.git
cd muhasebe-asistani

python3 -m venv .venv && source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env

ollama pull qwen2.5:1.5b
ollama pull embeddinggemma
```

Prepare the data (once — each script runs its own check at the end):

```bash
python scripts/01_veritabani_kur.py   # SQLite schema + CSV data + bcrypt hashes
python scripts/02_belge_uret.py       # 40 tax-return / guide documents
python scripts/03_indeksle.py         # chunk + embed + Chroma index
```

Start the app and open `http://localhost:8501`:

```bash
streamlit run ui/streamlit_app.py
```

Use the demo-account buttons on the login screen (password for all: `Demo2026!`): three company accounts and one accountant.

**Other entry points**

```bash
python -m pytest -q                          # unit tests
python scripts/04_test_calistir.py           # batch evaluation (needs Ollama)
uvicorn app.api:app --port 8000              # HTTP API → http://127.0.0.1:8000/docs
python -m app.mcp_istemci                    # MCP client that discovers and calls the tools
bash n8n/kur.sh && bash n8n/baslat.sh        # n8n email flows (see README.tr.md)
```

---

## Project structure

```
app/          agent (akis.py), intent (niyet.py), SQL (db.py, kayit.py), RAG (rag.py, dogrulama.py),
              approval (onay.py), n8n bridge (bildirim.py), analytics, reports, FastAPI, MCP server
ui/           Streamlit app, charts, tables, logo
scripts/      data setup, indexing, evaluation, reminders, monthly report, demo reset
tests/        pytest suite (runs on a temporary DB copy)
n8n/          exported workflows and setup scripts
data/         fictional CSV data and generated documents
```

## Limitations

- Small CPU model: unusual phrasings can still be misrouted; code rules cover known cases, not every possible one.
- First question takes ~30 s while the model loads.
- Tax documents are generated text, not real PDF returns. Health score and scenarios are rule-based demo metrics.
- A valid citation does not prove the answer is right — the evidence check verifies numbers and dates, not meaning.
- Built as a local demo: Streamlit binds to `127.0.0.1`, and the FastAPI/MCP endpoints have no authentication.
