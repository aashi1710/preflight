---
title: Preflight
emoji: ⚡
colorFrom: gray
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Preflight

**Build, play, test, and safety-check LLM agents before you ship.**

Preflight is a free, local-first / BYOK workspace where you can create an agent workflow, play with it in real time, run quality + safety evaluations, and see the full flow (input → policy → model → output → checks → verdict) at a glance.

## Why
Most GenAI eval tools are either CLI-first or heavy platforms. Preflight focuses on a simple loop:

1. **Build** an agent workflow (prompt, model, rules)
2. **Play** with it in Studio (live chat)
3. **Test** quality + safety before shipping
4. **See the flow** and fix what’s missing/failing

## Key features
- **BYOK model providers**: OpenAI, Anthropic, Google Gemini, Groq, OpenRouter, Mistral, Ollama (local), and any OpenAI-compatible endpoint
- **Model dropdowns**: pick provider → paste key → fetch models → test connection
- **Studio**: live chat/playground for your agent workflow
- **Flow Map**: visual pipeline showing current state and scope of improvement
- **Evaluations**: rule-based test cases (MVP) with pass/fail results
- **Safety checks**: built-in prompt-injection / jailbreak / leak / unsafe-output pack
- **Free to run**: BYOK web app or local Docker/Ollama

## Run locally
### 1) Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2) Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

### 3) Optional: local model (free)
```bash
ollama pull llama3.1:8b
```
Then select **Ollama (Local)** in Settings.

## Deploy as a website (free)

### Hugging Face Spaces (recommended, full app)
This repo includes a `Dockerfile` that builds the frontend and serves it with the FastAPI backend.

1. Create a new Space on Hugging Face: **SDK = Docker**
2. Push this repo to the Space (or connect the GitHub repo)
3. The app will start on port `7860`

Because Preflight uses **BYOK**, users paste their own provider key in Settings (stored in their browser for the demo). No server-side LLM key is required.

### Docker (local / VPS)
```bash
docker build -t preflight .
docker run -p 7860:7860 preflight
```
Open http://localhost:7860

## BYOK notes
- Keys are entered in the UI and stored in browser localStorage for the demo.
- The app is free/self-hosted; model usage is billed to the key you provide (if the provider is paid).
- For fully free usage, use Ollama locally or a provider free tier.

## Project structure
```text
preflight/
  backend/      # FastAPI API + provider adapters
  frontend/     # React (Vite) UI
  Dockerfile    # single-service deploy (HF Spaces / Docker)
  docker-compose.yml
  preflight.yaml
```

## Roadmap
- [x] Project scaffold + GitHub repo
- [x] BYOK provider adapters + model fetch/test
- [x] Studio (live play) + Settings
- [x] Flow Map (visual pipeline/state)
- [x] Evaluations + Safety scan (MVP)
- [x] Docker/HF Spaces deploy config
- [ ] Tool-using agent builder + real tool traces
- [ ] Save chats as test cases + run comparison
- [ ] CI gate / exportable reports

## License
MIT
