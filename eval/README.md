# Evaluation

Run (needs `GEMINI_API_KEY` in `.env`, about 30 requests, 3–5 minutes):

```bash
python -m eval.run_eval            # full run
python -m eval.run_eval --limit 3  # quick try with 3 cases
```

## A. Care advice: RAG + LLM vs baseline (main evaluation)
- Test set: `situations.json`, 10 realistic user situations, one per species in the database.
  Each one has details the advice should react to (window direction, watering habit, pets, symptoms).
- For each case we produce two answers: **RAG + LLM** (our feature) and the **baseline** care sheet (no LLM).
- A judge model (Gemini) scores each answer 1–5 on **accuracy** (agrees with the database facts),
  **relevance** (reacts to the situation) and **usefulness**, and flags **invented facts**.
- A human then reads a sample and writes in `RESULTS.md` whether they agree with the judge.

## B. Identification (optional)
Put photos in `eval/photos/` and add rows to `labels.csv` (`photo,scientific_name`).
The script reports Top-1 accuracy. Synonyms count as correct (e.g. Sansevieria = Dracaena trifasciata).

Output: `eval/RESULTS.md` (summary table) and `eval/results/*.csv` (every case).
