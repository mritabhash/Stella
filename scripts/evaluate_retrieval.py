"""Compare concept matching with multilingual embeddings on the retrieval questions.

    .venv/Scripts/python.exe scripts/evaluate_retrieval.py              concept matching only
    .ai-venv/Scripts/python.exe scripts/evaluate_retrieval.py --embed   also embeddings, on the CPU

The embedding threshold is chosen on the development questions. --held-out adds the held-out
questions. Once they have been used to choose a change they are development questions too.
"""
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HF_HUB_OFFLINE", "1")

from backend.panjika_glossary import CALCULATION, EXPLANATION, LIBRARY, glossary_reply  # noqa: E402

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def concept(question):
    reply = glossary_reply(question, "en", "stella")
    return [p.id.split(":")[1] for p in reply[1]] if reply else []


def score(cases, answer):
    """Counts over questions. A wrong passage is any returned passage that was not expected."""
    times, misses = [], []
    total = dict(exact=0, found=0, wrong=0, false_answers=0)
    for question, expected in cases:
        start = time.perf_counter()
        got = answer(question)
        times.append((time.perf_counter() - start) * 1000)
        total["exact"] += set(got) == set(expected)
        total["found"] += bool(expected) and set(expected) <= set(got)
        total["wrong"] += bool(set(got) - set(expected))
        total["false_answers"] += bool(got) and not expected
        if set(got) != set(expected):
            misses.append({"question": question, "expected": expected, "got": got})
    answerable = sum(bool(e) for _, e in cases)
    return total | dict(questions=len(cases), answerable=answerable, median_ms=round(statistics.median(times), 2),
                        max_ms=round(max(times), 2), misses=misses)


def embedding_ranker():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL, device="cpu")
    passages = [p for p in LIBRARY.passages.values() if "stella" in p.characters]
    owners, texts = zip(*[(p.id.split(":")[1], text) for p in passages for text in (p.en, p.bn, *p.aliases)])
    vectors = model.encode(list(texts), normalize_embeddings=True)

    def rank(question):
        best = {}
        for owner, value in zip(owners, vectors @ model.encode(question, normalize_embeddings=True)):
            best[owner] = max(best.get(owner, -1), float(value))
        return sorted(best.items(), key=lambda item: -item[1])
    rank("warm up")
    return rank


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--embed", action="store_true")
    parser.add_argument("--held-out", action="store_true")
    options = parser.parse_args()
    data = json.loads((ROOT / "docs/development/evaluation/retrieval_cases.json").read_text(encoding="utf-8"))
    sets = ["development"] + ["held_out"] * options.held_out
    methods, report = {"concept": concept}, {"collections": LIBRARY.versions, "passages": len(LIBRARY.passages)}

    if options.embed:
        rank = embedding_ranker()

        def semantic(threshold):
            # The same intent gate as chat, so only the search differs.
            def answer(question):
                if not EXPLANATION.search(question) or CALCULATION.search(question):
                    return []
                return [name for name, value in rank(question)[:1] if value >= threshold]
            return answer

        def hybrid(threshold):
            return lambda question: concept(question) or semantic(threshold)(question)

        for name, build in (("embedding", semantic), ("hybrid", hybrid)):
            # Ties go to the higher, more cautious threshold.
            best = max((t / 100 for t in range(40, 100, 5)),
                       key=lambda t: (score(data["development"], build(t))["exact"], t))
            report[f"{name}_threshold"] = best
            methods[name] = build(best)
        report["embedding_ranking"] = {}
        for name in sets:
            single = [(q, e[0]) for q, e in data[name] if len(e) == 1]
            ranks = [[n for n, _ in rank(q)].index(e) for q, e in single]
            report["embedding_ranking"][name] = dict(
                questions=len(single), top1=sum(r < 1 for r in ranks), top3=sum(r < 3 for r in ranks))

    report["results"] = {name: {method: score(data[name], answer) for method, answer in methods.items()} for name in sets}
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
