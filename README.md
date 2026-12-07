# AI Chatbot

> Project #41 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A small Flask chat app with a vanilla JavaScript UI. It answers greetings,
help requests, arithmetic and time questions with a deterministic offline
engine, so it runs with no API key and no network. If `OPENAI_API_KEY` is set,
unknown messages are forwarded to any OpenAI-compatible chat completions API.

## Features

- `POST /api/chat` with `{"message": "..."}`
- Offline intents: greeting, help, math, time/date, thanks, goodbye
- Safe arithmetic evaluator (AST whitelist, no `eval` of names or calls)
- Optional LLM fallback through `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`
- Never fails when the API is missing or down: it falls back to the offline reply
- Tests use Flask's test client, so no server or network is needed

## Run it

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and start typing.

```bash
curl -X POST http://127.0.0.1:5000/api/chat \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"what is 12 * (3 + 1)?\"}"
```

```json
{"reply": "12 * (3 + 1) = 48", "intent": "math", "source": "offline"}
```

## API

| Method | Path | Body | Response |
|--------|------|------|----------|
| GET | `/` | - | Chat UI |
| POST | `/api/chat` | `{"message": "hi", "history": []}` | `{"reply", "intent", "source"}` |

`history` is optional and only used for the LLM fallback.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENAI_API_KEY` | unset | Enables the LLM fallback |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name |

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `app.py` | Flask routes, intents, math evaluator, optional LLM |
| `static/index.html` | Chat UI |
| `test_app.py` | Unit tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/ai-chatbot)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t ai-chatbot .
docker run -p 8000:8000 -e PORT=8000 ai-chatbot
```
