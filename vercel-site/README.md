# 📊 CareerLens — AI-Powered Job Market Intelligence

**CIS-433 Agentic AI Application · Project 1**
Simon Business School · University of Rochester · Spring B

---

## What Is This?

CareerLens is an **agentic AI application** that gives anyone personalized, data-backed career
intelligence — for free. Unlike LinkedIn or Glassdoor (which just show you data), CareerLens
uses an AI agent that **reasons** over real labor market data and tells you exactly what to do
with it based on your specific situation.

### The Core Agentic Loop
```
User Question
     ↓
Agent PARSES intent & identifies relevant roles/skills
     ↓
Agent DECIDES which tools to call (BLS API, Salary DB, Google Trends)
     ↓
Agent FETCHES real data autonomously (multi-step tool use)
     ↓
Agent SYNTHESIZES a personalized, data-grounded answer
     ↓
Personalized Career Intelligence Report
```

### Data Sources
| Source | What It Provides | Type |
|--------|-----------------|------|
| **BLS OES API** | Live unemployment rate, monthly jobs report | Live API |
| **BLS OOH 2024–34** | Salary, growth projections, education requirements | Embedded |
| **Google Trends** (pytrends) | Real-time skill search demand by keyword | Live API |
| **O*NET** | Skills, tasks, abilities by occupation | Embedded |

---

## App Pages

| Page | Description |
|------|-------------|
| 🏠 **Home** | Market overview — live unemployment rate, top growing roles, navigation |
| 🔍 **Role Explorer** | Deep-dive into any occupation: salary ranges, growth, skills, Google Trends |
| 🤖 **AI Career Agent** | Multi-turn agentic chat — ask career questions, get data-backed answers |
| ⚖️ **Role Comparison** | Side-by-side comparison of two career paths with AI verdict |

---

## Setup Instructions

### Prerequisites
- Python 3.10 or higher
- A virtual environment (you already have one set up)
- VS Code
- An Anthropic API key (free tier works for demos)

---

### Step 1 — Clone / Copy the Project

Place the project folder at:
```
C:\Users\Jonathan\OneDrive\Simon Business School\SPRING B\CIS-433- AI and Deep Learning\Project_1
```

---

### Step 2 — Activate Your Virtual Environment

In VS Code, open the terminal (`Ctrl + ~`) and run:

```bash
# Navigate to the project folder
cd "C:\Users\Jonathan\OneDrive\Simon Business School\SPRING B\CIS-433- AI and Deep Learning\Project_1"

# Activate your existing virtual environment
# (adjust the path if your venv folder has a different name)
venv\Scripts\activate
```

You should see `(venv)` appear at the start of your terminal prompt.

---

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

This installs: `streamlit`, `anthropic`, `pytrends`, `plotly`, `pandas`, `python-dotenv`, and `requests`.

---

### Step 4 — Add Your Anthropic API Key

1. Copy the example env file:
```bash
copy .env.example .env
```

2. Open `.env` in VS Code and replace `your_api_key_here` with your real key:
```
ANTHROPIC_API_KEY=sk-ant-...your-key-here...
```

3. Get your key at: https://console.anthropic.com/

> ⚠️ **Never commit `.env` to Git.** It's already in `.gitignore`.

---

### Step 5 — Load Environment Variables

Add this to your terminal session (or it loads automatically via `python-dotenv`):

The app automatically loads `.env` via `python-dotenv`. No extra steps needed.

---

### Step 6 — Run the App Locally

```bash
streamlit run app.py
```

The app will open at: **http://localhost:8501**

---

### Step 7 — Deploying to the Professor's Website (ai.simonbb.com)

The professor's platform likely uses one of these deployment methods:

#### Option A — Streamlit Community Cloud (most likely)
1. Push your project to a **GitHub repository** (make sure `.env` is in `.gitignore`)
2. Go to https://share.streamlit.io
3. Connect your GitHub repo
4. Set your `ANTHROPIC_API_KEY` in the **Secrets** section of Streamlit Cloud:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
5. Share the deployed URL with your professor

#### Option B — If the professor provides a server
1. Upload your project files (excluding `.env` and `venv/`)
2. Set the API key as an environment variable on the server:
   ```bash
   export ANTHROPIC_API_KEY=sk-ant-...
   ```
3. Run: `streamlit run app.py --server.port 8501 --server.headless true`

---

## Project Structure

```
Project_1/
│
├── app.py                      # Main entry point — page routing & sidebar
│
├── pages/
│   ├── __init__.py
│   ├── home.py                 # Home dashboard — market overview
│   ├── explorer.py             # Role Explorer — deep dive into one occupation
│   ├── agent.py                # AI Career Agent — agentic chat interface
│   └── compare.py              # Role Comparison — side-by-side analysis
│
├── components/
│   ├── __init__.py
│   ├── theme.py                # Global CSS dark theme injector
│   └── kpi_card.py             # Reusable KPI card & section header components
│
├── utils/
│   ├── __init__.py
│   ├── bls_api.py              # BLS API calls + occupation data catalog
│   ├── trends.py               # Google Trends fetcher (pytrends)
│   ├── charts.py               # All Plotly chart factories
│   └── agent.py                # Agentic AI reasoning loop (Claude tool_use)
│
├── .streamlit/
│   └── config.toml             # Streamlit dark theme + server config
│
├── requirements.txt            # Python dependencies
├── .env.example                # Template for environment variables
├── .env                        # Your real API key (NOT committed to Git)
├── .gitignore                  # Excludes .env, venv, __pycache__
└── README.md                   # This file
```

---

## Demo Script (2 Minutes)

Here's how to structure your live demo:

### 0:00 – 0:20 · The Problem
> *"Every student in this room will be on the job market at some point.
> LinkedIn shows you jobs. Glassdoor shows you salaries.
> But nobody tells you — given your specific background — exactly what to learn,
> where to focus, and what the market will look like in 5 years. That's what CareerLens does."*

### 0:20 – 0:50 · Home Page
- Show the live BLS unemployment rate (pulled live from the BLS API right now)
- Point to the fastest growing roles bar chart
- *"All of this is real government data, fetched live."*

### 0:50 – 1:20 · Role Explorer
- Select **Data Analyst**
- Show the KPI cards (median salary, growth rate, total jobs)
- Show the Google Trends chart — *"This is real search demand for skills, live from Google"*

### 1:20 – 1:50 · AI Career Agent ← the main event
- Type: *"I'm a business student with Excel and SQL skills. What career should I target?"*
- Let it run — show the agent fetching data in real time
- Read the personalized response out loud
- *"The agent didn't just answer from memory — it called real data tools and reasoned over the results."*

### 1:50 – 2:00 · Close
> *"This is Project 1. In future projects I'll add resume skill-gap analysis,
> live job posting integration, and a personalized career roadmap generator."*

---

## Q&A Prep

**Q: How is this different from just asking ChatGPT?**
> ChatGPT answers from training data (which has a knowledge cutoff). CareerLens fetches
> live BLS data every time — the unemployment rate you see was pulled from the BLS API
> seconds ago. The agent grounds every claim in real, citable government data.

**Q: What makes it "agentic"?**
> The AI doesn't just generate text. It decides which tools to call, executes those
> tool calls (BLS salary lookup, Google Trends fetch, role comparison), reads the results,
> and reasons over them before answering. That's the agentic loop — action, observation, synthesis.

**Q: How would you monetize this?**
> Free tier for students. Premium tier ($15–30/month) for personalized career roadmaps,
> resume gap analysis, and job market alerts. B2B: license to universities and career centers.

**Q: What are the limitations?**
> The occupation catalog is currently 12 roles. The BLS API has a rate limit of 25 calls/day
> without an API key. These both scale easily in future projects.

---

## Future Roadmap (Projects 2–4)

| Project | Feature |
|---------|---------|
| **Project 2** | Resume upload → skill gap analysis → personalized learning plan |
| **Project 3** | Live job posting scraper (Indeed/LinkedIn) → real demand signals |
| **Project 4** | Multi-agent system: one agent researches, one validates, one presents |
| **Final** | Full career coaching agent with memory, follow-up emails, and action plans |

---

## Grading Rubric Alignment

| Criterion | How CareerLens Addresses It |
|-----------|---------------------------|
| ✅ **Launch (10 pts)** | Standard Streamlit app, simple `streamlit run app.py`, no complex infra |
| ✅ **Functionality (5 pts)** | 4 pages, live BLS API, Google Trends, multi-turn agentic chat |
| ✅ **Value proposition (5 pts)** | Personalized career advice backed by real data — gap not filled by free tools |
| ✅ **Presentation (5 pts)** | Clear 2-min demo script above; live agent call is the wow moment |
| ✅ **Peer evaluation (3 pts)** | Every student can type their own career question and see a personalized answer |
| ✅ **Appearance (2 pts)** | Dark dashboard theme matching professor's example; KPI cards, Plotly charts |

---

*Built for CIS-433 Agentic AI Application · Simon Business School · University of Rochester*
