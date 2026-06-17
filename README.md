# 📘 NotebookLM Lite (LangChain + Tavily + Gradio)

A lightweight imitation of NotebookLM focused on the information collection stage:
- 🌐 Search the web by topic
- 🧠 Let the agent collect and group sources
- 👤 Human-in-the-loop approval of sources
- 📝 Generate an initial synthesis summary

---

## ✨ What This Project Does

This app helps you research a topic in 3 simple steps:

1. 🔎 Enter a topic and run source discovery
2. ✅ Approve only the sources you trust
3. 🧾 Generate a first summary from approved sources

---

## 🧱 Tech Stack

- LangChain
- Anthropic (Claude)
- Tavily Search
- Gradio UI
- Python + Requests + python-dotenv

---

## 🗂️ Project Structure

- notebooklm/agent.py: Research orchestration, parsing, deduplication, Tavily/Wikipedia fallback logic
- notebooklm/app.py: Gradio UI + state management + HITL actions
- notebooklm/summarizer.py: LLM summary + local deterministic fallback summary
- notebooklm/tools.py: Tavily search tool builder
- notebooklm/prompts.py: Search and summary system prompts
- notebooklm/requirements.txt: Python dependencies
- notebooklm/.env.example: Environment variable template

---

## ⚙️ How It Works (End-to-End)

### 1) Research phase

The app tries source collection in this order:

1. 🤖 LangChain agent + Anthropic + Tavily tool
2. 📡 Direct Tavily API requests (multi-query strategy)
3. 📚 Wikipedia API fallback (if Tavily/network is blocked)

### 2) Human-in-the-loop phase

- The app shows all discovered sources in a selectable list
- You choose which sources are approved

### 3) Summary phase

The app tries summary in this order:

1. 🧠 Claude summary from approved sources
2. 🧾 Local fallback summary (if model/network fails)

---

## 🔐 Environment Variables

Create a local .env file in notebooklm/ with:

- ANTHROPIC_API_KEY
- TAVILY_API_KEY
- ANTHROPIC_MODEL (default: claude-3-5-haiku-20241022)
- TAVILY_INSECURE_SSL (true/false)

### Notes

- Use TAVILY_INSECURE_SSL=true only in restrictive networks/proxy environments where SSL inspection breaks normal verification.
- In normal environments, keep it false for best security.

---

## 🚀 Setup & Run

### 1) Install dependencies

Run from repo root or notebooklm folder:

python -m pip install -r notebooklm/requirements.txt

### 2) Create your local environment file

Copy notebooklm/.env.example to notebooklm/.env and fill your real keys.

### 3) Start app

python notebooklm/app.py

Then open:

http://127.0.0.1:7860

---

## 🧪 Example Topics to Try

- junior full stack developer roadmap
- practical RAG evaluation in production
- small modular reactors in 2026
- AI agents for customer support operations
- quantum-resistant cryptography migration strategy

---

## 💬 Example User Flow

### Input

Topic: junior full stack developer

### Output shape (sources)

- Title
- URL
- Snippet

### Next action

- Select approved sources
- Click Approve Selected + Summarize

### Final output

- Overall summary
- Key insights
- Source highlights

---

## 🛡️ Reliability and Fallback Behavior

This project is designed to remain useful when external services fail.

### If Tavily is blocked

- It automatically falls back to Wikipedia search API.

### If Anthropic is unavailable

- It automatically returns a deterministic local summary instead of crashing.

### If network/certificate issues occur

- UI shows clear error status messages instead of hard failure.

---

## 🧯 Troubleshooting

### Problem: Search failed

- Check ANTHROPIC_API_KEY and TAVILY_API_KEY
- Confirm internet access/proxy policy
- Try TAVILY_INSECURE_SSL=true in restrictive SSL-inspected environments

### Problem: No sources displayed

- Verify app logs in terminal
- Confirm topic is not empty
- Check if your network blocks Tavily and test fallback behavior

### Problem: Summary failed

- Verify Anthropic access
- If blocked, local fallback summary should still appear

---

## 🔒 Security Notes

- Never commit real API keys.
- Keep .env local only.
- Rotate keys immediately if they were ever exposed.

---

## 📌 Current Limitations

- No persistent DB storage (session state is in-memory)
- No source quality scoring/ranking UI
- No export buttons (PDF/MD/JSON)
- Tavily integration currently uses a deprecated community wrapper in tools.py (functional but future migration recommended)

---

## 🛠️ Suggested Next Improvements

- Add source ranking signals (freshness, domain trust, relevance)
- Add export options (Markdown, PDF, JSON)
- Add chat history persistence
- Add domain allowlist/denylist controls
- Migrate Tavily wrapper to newer package path

---

## 🙌 Why This Project Is Useful

- Great for fast topic orientation
- Keeps the human in control of source quality
- Remains operational even under difficult network conditions
- Clean base for extending into full NotebookLM-style workflows
