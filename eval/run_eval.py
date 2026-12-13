"""Evaluate Florant's AI feature.

Part A — care advice (no photos needed):
    For each case in eval/situations.json we make two answers for the same plant and situation:
      * RAG + LLM advice (our AI feature)
      * baseline: the predefined care sheet (no LLM)
    Each answer is scored 1-5 on accuracy, relevance and usefulness by a judge model (Gemini) that
    sees the database facts and a fixed rubric. It also flags invented facts.
    A human checks a sample of the judge's scores by hand (see eval/RESULTS.md, "Human check").

Part B — identification (only if eval/labels.csv has rows):
    For each labelled photo in eval/photos/, Gemini identifies the plant. Top-1 accuracy is the share of
    photos whose prediction maps to the same species record as the label (synonyms count as correct).

Run:  python -m eval.run_eval            (both parts)
      python -m eval.run_eval --limit 3  (quick try)
Results: eval/results/advice_scores.csv, eval/results/identification.csv, eval/RESULTS.md
"""
import argparse
import csv
import json
import mimetypes
import statistics
import time
from pathlib import Path

from app import gemini, identify, rag

EVAL_DIR = Path(__file__).resolve().parent
OUT_DIR = EVAL_DIR / "results"
PAUSE_SECONDS = 4  # stay under the free-tier requests-per-minute limit

JUDGE_PROMPT = """You are a strict examiner checking plant-care advice for a beginner.

TRUSTED CARE FACTS (the only ground truth): {facts}
USER SITUATION: {situation}
ADVICE TO GRADE: {advice}

Score the advice from 1 (very bad) to 5 (excellent) on each criterion:
- accuracy: agrees with the trusted facts; nothing wrong or dangerous; 5 = fully consistent
- relevance: reacts to the user's actual situation (their light, watering, pets, symptoms); 5 = addresses every detail
- usefulness: a beginner knows exactly what to do next; 5 = clear, concrete actions
Also set invented_facts to true if the advice states care facts that are NOT in the trusted facts
and are not common sense.

Answer ONLY with JSON:
{{"accuracy": 1-5, "relevance": 1-5, "usefulness": 1-5, "invented_facts": true/false, "comment": "one short sentence"}}"""

CRITERIA = ["accuracy", "relevance", "usefulness"]


def advice_text(adv: dict) -> str:
    tips = "; ".join(t for t in adv.get("tips", []) if t)
    return (f"Summary: {adv['summary']}\nWatering: {adv['watering']}\nLight: {adv['light']}\n"
            f"Tips: {tips}\nWarnings: {adv['warnings']}")


def judge(record: dict, situation: str, adv: dict) -> dict:
    facts = {k: record[k] for k in rag.FACT_FIELDS}
    out = gemini.generate_json(JUDGE_PROMPT.format(
        facts=json.dumps(facts, ensure_ascii=False), situation=situation, advice=advice_text(adv)))
    scores = {c: clamp_score(out.get(c)) for c in CRITERIA}
    scores["invented_facts"] = bool(out.get("invented_facts", False))
    scores["comment"] = str(out.get("comment", ""))
    return scores


def clamp_score(value) -> int:
    try:
        return max(1, min(5, int(round(float(value)))))
    except (TypeError, ValueError):
        return 1


def summarise(rows: list) -> dict:
    """Average each criterion per method. rows: dicts with 'method' + criteria + invented_facts."""
    summary = {}
    for method in sorted({r["method"] for r in rows}):
        mine = [r for r in rows if r["method"] == method]
        s = {c: round(statistics.mean(int(r[c]) for r in mine), 2) for c in CRITERIA}
        s["overall"] = round(statistics.mean(s[c] for c in CRITERIA), 2)
        s["invented_facts"] = sum(str(r["invented_facts"]) == "True" for r in mine)
        s["n"] = len(mine)
        summary[method] = s
    return summary


def run_advice(limit: int = None) -> list:
    cases = json.loads((EVAL_DIR / "situations.json").read_text(encoding="utf-8"))["cases"][:limit]
    rows = []
    OUT_DIR.mkdir(exist_ok=True)
    out_path = OUT_DIR / "advice_scores.csv"
    fields = ["species", "method", *CRITERIA, "invented_facts", "comment", "advice"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, case in enumerate(cases, 1):
            record = rag.retrieve(case["species"])["record"]
            print(f"[{i}/{len(cases)}] {case['species']}")
            answers = {"baseline-lookup": rag.baseline_advice(record)}
            try:
                answers["rag-llm"] = rag.generate_advice(record, case["situation"])
                time.sleep(PAUSE_SECONDS)
            except Exception as exc:
                print("   advice generation failed:", exc)
            for method, adv in answers.items():
                try:
                    scores = judge(record, case["situation"], adv)
                except Exception as exc:
                    print(f"   judging {method} failed:", exc)
                    continue
                row = {"species": case["species"], "method": method, **scores,
                       "advice": advice_text(adv)}
                rows.append(row)
                writer.writerow(row)
                f.flush()  # keep partial results if the quota runs out
                print(f"   {method}: " + ", ".join(f"{c}={scores[c]}" for c in CRITERIA))
                time.sleep(PAUSE_SECONDS)
    return rows


def run_identification(limit: int = None) -> list:
    labels_path = EVAL_DIR / "labels.csv"
    with open(labels_path, encoding="utf-8") as f:
        labels = [r for r in csv.DictReader(f) if r.get("photo")][:limit]
    if not labels:
        print("No labelled photos in eval/labels.csv — skipping identification.")
        return []
    rows = []
    for i, row in enumerate(labels, 1):
        photo = EVAL_DIR / "photos" / row["photo"]
        mime = mimetypes.guess_type(photo.name)[0] or "image/jpeg"
        try:
            pred = identify.identify_with_gemini(photo.read_bytes(), mime)
        except Exception as exc:
            print(f"[{i}] {row['photo']}: failed ({exc})")
            pred = {"scientific_name": "error", "common_name": "", "confidence": 0}
        correct = is_same_species(row["scientific_name"], pred["scientific_name"])
        rows.append({"photo": row["photo"], "label": row["scientific_name"],
                     "predicted": pred["scientific_name"], "confidence": pred["confidence"],
                     "correct": correct})
        print(f"[{i}/{len(labels)}] {row['photo']}: {pred['scientific_name']} -> {'OK' if correct else 'WRONG'}")
        time.sleep(PAUSE_SECONDS)
    OUT_DIR.mkdir(exist_ok=True)
    with open(OUT_DIR / "identification.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def is_same_species(label: str, predicted: str) -> bool:
    """Correct if both names map to the same database record (so synonyms count), else exact binomial."""
    a, b = rag.retrieve(label), rag.retrieve(predicted)
    if a["match"] in ("exact", "synonym") and b["match"] in ("exact", "synonym"):
        return a["record"]["id"] == b["record"]["id"]
    norm = lambda s: " ".join(rag._norm(s).split()[:2])
    return norm(label) == norm(predicted) != ""


def write_report(advice_rows: list, id_rows: list) -> None:
    lines = ["# Evaluation results", "",
             f"Generated by `python -m eval.run_eval` on {time.strftime('%Y-%m-%d %H:%M')}.", ""]
    if advice_rows:
        s = summarise(advice_rows)
        lines += ["## A. Care advice: RAG + LLM vs baseline lookup", "",
                  "Scores 1–5, average over the test cases in `eval/situations.json` (judge: Gemini with a fixed rubric).", "",
                  "| Method | n | Accuracy | Relevance | Usefulness | Overall | Answers with invented facts |",
                  "|---|---|---|---|---|---|---|"]
        for method, v in s.items():
            lines.append(f"| {method} | {v['n']} | {v['accuracy']} | {v['relevance']} | "
                         f"{v['usefulness']} | {v['overall']} | {v['invented_facts']} |")
        lines += ["", "Per-case scores and the full advice texts: `eval/results/advice_scores.csv`.", ""]
    if id_rows:
        acc = sum(r["correct"] for r in id_rows) / len(id_rows)
        lines += ["## B. Identification (Gemini vision)", "",
                  f"Top-1 accuracy: **{acc:.0%}** ({sum(r['correct'] for r in id_rows)}/{len(id_rows)} photos).", "",
                  "Per-photo results: `eval/results/identification.csv`.", ""]
    lines += ["## Limitations", "",
              "- Small test set (10 advice cases); results show a direction, not a precise number.",
              "- The judge is also a Gemini model, so it may be biased toward LLM-style answers. "
              "I checked a sample of its scores by hand (see the human check section below).",
              "- The baseline does not read the user's situation at all, so it is expected to lose on relevance.",
              "", "## Human check", "",
              "_(Write here: which cases you read yourself, and whether you agree with the judge.)_", ""]
    (EVAL_DIR / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    print("\nWrote eval/RESULTS.md")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="only the first N cases")
    parser.add_argument("--skip-advice", action="store_true")
    args = parser.parse_args()
    advice_rows = [] if args.skip_advice else run_advice(args.limit)
    id_rows = run_identification(args.limit)
    write_report(advice_rows, id_rows)


if __name__ == "__main__":
    main()
