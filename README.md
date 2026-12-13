# 🌿 Florant: AI plant identification and care assistant

Florant identifies an indoor plant from a photo and gives personalised care advice
(watering, light, tips, pet warnings) with sources.

**How it works**
1. **Identify:** the photo goes to the PlantNet API if a key is set, otherwise to Google Gemini (vision).
2. **Retrieve:** Florant looks the species up in our own hand-built care database (`data/care_db.json`).
3. **Generate (RAG):** Gemini writes personalised advice using **only** the retrieved facts, and lists the sources.
   If the AI call fails (for example the quota is used up), Florant shows the plain care sheet instead (our baseline).

> Status: **v1.0** (code freeze, 13 Dec 2026). Works end to end with 10 species in the care database,
> automatic backup Gemini models, 21 tests and an evaluation of the AI feature.

## Setup (clean machine)

You need Python 3.10+ and a free Gemini API key from <https://aistudio.google.com/apikey>.

```bash
git clone https://github.com/aruzhanserik/final-project-AI-course.git
cd final-project-AI-course
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# open .env and paste your key after GEMINI_API_KEY=
python -m app.main
```

Open <http://127.0.0.1:5000>, upload a plant photo and press **Identify & get advice**.

## Tests

```bash
python -m pytest
```

The tests replace the external APIs with fakes, so they need no API key.

## Evaluation of the AI feature

```bash
python check_gemini.py      # 1. check that the key and model work
python -m eval.run_eval     # 2. run the evaluation (about 30 Gemini requests, 3–5 min)
```

The evaluation compares **RAG + LLM advice** with the **baseline care sheet** (no LLM) on
10 fixed user situations (`eval/situations.json`). Each answer is scored 1–5 for accuracy,
relevance and usefulness, and checked for invented facts. Results: [eval/RESULTS.md](eval/RESULTS.md).
Details: [eval/README.md](eval/README.md).

## Project documents
[PLAN.md](PLAN.md) · [AGENTS.md](AGENTS.md) · [DECISIONS.md](DECISIONS.md) · [REFLECTION.md](REFLECTION.md) · [agent-logs/](agent-logs/)

## Project structure

```
app/
  main.py        Flask app and the /api/analyze endpoint
  identify.py    PlantNet / Gemini identification
  rag.py         retrieval from the care database, LLM advice, baseline lookup
  gemini.py      small Gemini REST client
  templates/, static/   the web page
data/care_db.json  care knowledge base (10 species now, about 30 planned)
tests/             pytest tests
eval/              evaluation script, test cases and results
agent-logs/        key sessions with the coding agent
```

## Data, APIs and libraries
- Google Gemini API (identification and advice generation): https://ai.google.dev
- Pl@ntNet identification API (optional): https://my.plantnet.org
- Care facts summarised from the University of Missouri Extension houseplant guides and the Royal Horticultural Society (RHS) growing guides.
- Libraries: Flask, requests, python-dotenv, pytest.

API keys are read from environment variables (`.env`, which git ignores). No personal user data is collected.
