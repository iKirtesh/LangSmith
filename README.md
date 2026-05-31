# 🔍 LangSmith Tracing & Evaluation Showcase

An interactive playground that demonstrates **LangSmith's** tracing, hierarchical agent chains, and automated dataset evaluations — all from a beautiful web UI powered by **FastAPI**.

> Run a multi-step AI research agent, inspect every nested span in LangSmith, and launch programmatic evaluations with custom scoring — no notebook required.

---

## ✨ Features

| Feature | Description |
|---|---|
| **🔗 Hierarchical Tracing** | A nested `Research & Summarize` agent chain creates a rich trace tree in LangSmith (Query Generator → Mock Web Search → Synthesize Findings). |
| **🧪 Programmatic Evaluation** | Create datasets, run predictions against them, and score results with custom evaluators (`minimum_length`, `keyword_overlap`) — all through the UI. |
| **⚙️ Live Configuration** | Update API keys, toggle tracing, and switch LangSmith projects at runtime from the Settings panel. Changes persist to `.env`. |
| **📊 Recent Runs Dashboard** | View your latest LangSmith runs with direct links to traces. Falls back to a local cache when LangSmith is not configured. |
| **🤖 Real or Simulated LLM** | Uses **Gemini 2.5 Flash** when a Google API key is provided; gracefully degrades to deterministic simulations otherwise. |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────┐
│          Browser (Frontend)         │
│   index.html · styles.css · app.js  │
└──────────────┬──────────────────────┘
               │  HTTP (REST)
┌──────────────▼──────────────────────┐
│         FastAPI  (main.py)          │
│  ┌──────────┐  ┌─────────────────┐  │
│  │  Routes  │  │   Static Files  │  │
│  │ /api/*   │  │   /  (HTML)     │  │
│  └────┬─────┘  └─────────────────┘  │
│       │                             │
│  ┌────▼─────────────────────────┐   │
│  │  Tracing & Evaluation Engine │   │
│  │  (app/tracing.py)            │   │
│  └────┬─────────────────────────┘   │
│       │  @traceable decorators      │
│  ┌────▼──────────┐ ┌────────────┐   │
│  │  LangSmith    │ │  Gemini /  │   │
│  │  Client SDK   │ │  Fallback  │   │
│  └───────────────┘ └────────────┘   │
└─────────────────────────────────────┘
```

---

## 📁 Project Structure

```
langsmith-showcase/
├── main.py                 # Application entry point (Uvicorn server)
├── requirements.txt        # Python dependencies
├── .env.example            # Template for environment variables
├── .gitignore
├── app/
│   ├── __init__.py
│   ├── config.py           # .env loading & runtime config updates
│   ├── routes.py           # FastAPI REST endpoints (/api/*)
│   └── tracing.py          # @traceable agent chain & evaluation logic
└── static/
    ├── index.html          # Single-page frontend
    ├── styles.css          # UI styles
    └── app.js              # Frontend logic & API calls
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- A **LangSmith** account and API key ([sign up here](https://smith.langchain.com/))
- *(Optional)* A **Google Gemini** API key for live LLM responses

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/langsmith-showcase.git
cd langsmith-showcase
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
LANGCHAIN_API_KEY=lsv2_pt_your_key_here
LANGCHAIN_PROJECT=langsmith-showcase

# At least one LLM provider (Gemini recommended)
GOOGLE_API_KEY=your_gemini_key_here

# Or OpenAI
OPENAI_API_KEY=your_openai_key_here
```

> **Note:** You can also set these from the **Settings** panel in the web UI at runtime.

### 5. Run the Application

```bash
python main.py
```

Open your browser at **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/config` | Retrieve current configuration (API keys are masked) |
| `POST` | `/api/config` | Update environment configuration and persist to `.env` |
| `POST` | `/api/run-agent` | Execute the Research & Summarize agent chain |
| `GET` | `/api/recent-runs` | Fetch recent runs from LangSmith (or local cache fallback) |
| `POST` | `/api/run-evaluation` | Create a dataset and run evaluation with custom scorers |

### Example: Run the Agent

```bash
curl -X POST http://127.0.0.1:8000/api/run-agent \
  -H "Content-Type: application/json" \
  -d '{"topic": "quantum computing"}'
```

### Example: Run an Evaluation

```bash
curl -X POST http://127.0.0.1:8000/api/run-evaluation \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_name": "my-qa-dataset",
    "test_cases": [
      {"input": "What is the capital of France?", "reference": "Paris"},
      {"input": "Name the fastest land animal.", "reference": "Cheetah"}
    ]
  }'
```

---

## 🔬 How It Works

### Traceable Agent Chain

The **Research & Summarize Agent** creates a hierarchical trace tree with three nested spans:

1. **Query Generator** (`run_type: llm`) — Breaks a broad topic into 3 targeted search queries using Gemini (or simulation).
2. **Mock Web Search** (`run_type: tool`) — Simulates fetching web results for each query.
3. **Synthesize Findings** (`run_type: llm`) — Produces a clean markdown summary from the collected search data.

Each step is decorated with `@traceable`, generating nested spans visible in the LangSmith dashboard.

### Evaluation Pipeline

The evaluation flow supports both **online** (LangSmith-connected) and **offline** (simulated) modes:

- **Online:** Creates/reuses a LangSmith dataset, runs predictions through an `@traceable` target function, and scores with custom evaluators.
- **Offline:** Runs entirely locally with simulated predictions and scoring — no LangSmith key required.

**Custom Evaluators:**

| Evaluator | Metric | Logic |
|-----------|--------|-------|
| `minimum_length` | Binary (0 or 1) | Passes if the output exceeds 50 characters |
| `keyword_overlap` | 0.0 – 1.0 | Fraction of reference keywords found in the prediction |

---

## 🛠️ Tech Stack

- **Backend:** [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/)
- **Tracing:** [LangSmith SDK](https://docs.smith.langchain.com/) (`@traceable` decorators)
- **LLM:** [Google Gemini 2.5 Flash](https://ai.google.dev/) via `langchain-google-genai`
- **Frontend:** Vanilla HTML / CSS / JavaScript (single-page app)
- **Config:** [python-dotenv](https://github.com/theskumar/python-dotenv) for `.env` management

---

## 📝 License

This project is for educational and demonstration purposes.

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
