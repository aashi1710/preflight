# Preflight

**Build, play, test, and safety-check LLM agents before you ship.**

Preflight is a free, self-hostable playground where you can create an agent workflow, chat with it in real time, and run automated quality + safety evaluations on the exact same workflow.

## Why
Most LLM eval tools are either CLI-first or heavy platforms. Preflight focuses on a simple loop:

1. **Build** an agent workflow (prompt, model, tools, rules)
2. **Play** with it in a live sandbox (see tool calls and traces)
3. **Test** quality + safety before shipping
4. **Gate** regressions with a CI-friendly config

## Key features (MVP)
- **BYOK model providers**: OpenAI, Anthropic, Google Gemini, Groq, OpenRouter, Mistral, Ollama (local), and any OpenAI-compatible endpoint
- **Model dropdowns**: pick a provider, paste a key, fetch available models, and run
- **Playground**: chat with your agent and inspect step-by-step traces (tool calls, args, results)
- **Workflow builder**: define system prompt, model, tools, and safety rules
- **Eval & safety checks**: deterministic scorers + LLM-judge scorers + prompt-injection/PII test pack
- **Regression compare**: compare two runs and catch failures before shipping
- **100% free to run**: self-host with Docker + Ollama, or use your own free-tier API keys

## Project structure
```text
preflight/
  backend/    # FastAPI API, provider adapters, runner, eval engine
  frontend/   # React (Vite) playground UI
  preflight.yaml
  docker-compose.yml
```

## Quick start (local)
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

## BYOK (Bring Your Own Key)
- Select a provider in **Settings**
- Paste your API key (stored locally in your browser for the web demo)
- Fetch models and pick one from the dropdown
- Test connection and start playing

> The Preflight app is free/self-hosted. API usage is billed to the key you provide (if the provider is paid).

## Roadmap
- [x] Project scaffold
- [ ] Provider adapters + model fetch/test
- [ ] Workflow builder + play sandbox
- [ ] Eval engine + safety pack
- [ ] Run comparison + CI gate
- [ ] Docker one-command setup

## License
MIT
