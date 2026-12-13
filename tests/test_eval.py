"""Tests for the evaluation helpers (Gemini is faked)."""
from app import gemini
from eval import run_eval


def test_clamp_score():
    assert run_eval.clamp_score("7") == 5
    assert run_eval.clamp_score(0) == 1
    assert run_eval.clamp_score("bad") == 1


def test_same_species_counts_synonyms():
    assert run_eval.is_same_species("Dracaena trifasciata", "Sansevieria trifasciata")
    assert not run_eval.is_same_species("Aloe vera", "Ficus lyrata")
    assert run_eval.is_same_species("Quercus robur", "quercus robur L.")


def test_summarise_averages_per_method():
    rows = [{"method": "rag-llm", "accuracy": 5, "relevance": 5, "usefulness": 4, "invented_facts": False},
            {"method": "rag-llm", "accuracy": 4, "relevance": 5, "usefulness": 4, "invented_facts": True},
            {"method": "baseline-lookup", "accuracy": 5, "relevance": 2, "usefulness": 3, "invented_facts": False}]
    s = run_eval.summarise(rows)
    assert s["rag-llm"]["accuracy"] == 4.5 and s["rag-llm"]["invented_facts"] == 1
    assert s["baseline-lookup"]["relevance"] == 2


def test_full_advice_run_with_fake_gemini(monkeypatch, tmp_path):
    def fake(prompt, **kw):
        if "strict examiner" in prompt:
            return {"accuracy": 4, "relevance": 3, "usefulness": 4, "invented_facts": False, "comment": "ok"}
        return {"summary": "s", "watering": "w", "light": "l", "tips": ["t"], "warnings": "", "sources": []}

    monkeypatch.setattr(gemini, "generate_json", fake)
    monkeypatch.setattr(run_eval, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(run_eval, "OUT_DIR", tmp_path)
    rows = run_eval.run_advice(limit=2)
    assert len(rows) == 4  # 2 cases x (rag-llm + baseline)
    assert (tmp_path / "advice_scores.csv").exists()
