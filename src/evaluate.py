"""Step 9: Evaluate retrieval and generation on the independent evaluation set.

Part 1 (fast, no LLM): compares dense / bm25 / hybrid on chunk configs A, B, C
        with Hit@1, Hit@3 and MRR@3, at chunk level and document level.
Part 2 (slow, uses Ollama): runs the full RAG pipeline and measures answer
        accuracy, abstention accuracy, citation validity, latency and leaks.

Run from the project folder:
    python src/evaluate.py                  # both parts (hybrid, config from CHUNK_CONFIG, default C)
    python src/evaluate.py --retrieval-only # only part 1 (about 1 minute)
    python src/evaluate.py --methods dense bm25 hybrid   # part 2 for all methods (slow)

Results are saved in eval/results/.
"""
import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ingest import CHUNK_CONFIGS, ROOT, load_documents  # noqa: E402
from rag import answer_question                         # noqa: E402
from retrieval import METHODS, retrieve                 # noqa: E402
from vector_store import build_index                    # noqa: E402

EVAL_FILE = ROOT / "eval" / "eval_dataset.json"
OUT = ROOT / "eval" / "results"
K = 3
MIN_RELEVANCE = float(os.getenv("EVAL_MIN_RELEVANCE", "0.30"))


def norm(text: str) -> str:
    """Lowercase, single spaces, and '5,000' -> '5000'."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    return re.sub(r"\s+", " ", text)


def keyword_found(keyword: str, text: str) -> bool:
    """Match a keyword at a word start; numbers must also end cleanly (20 != 2026)."""
    kw = re.escape(norm(keyword))
    pattern = r"(?<![\w])" + kw + (r"(?![\d])" if keyword[-1].isdigit() else "")
    return re.search(pattern, norm(text)) is not None


def answer_correct(answer: str, groups: list[list[str]]) -> bool:
    """Every keyword group must have at least one alternative in the answer."""
    return all(any(keyword_found(k, answer) for k in group) for group in groups)


def chunk_relevant(chunk: dict, case: dict) -> bool:
    """Chunk-level: right document AND contains an evidence phrase."""
    if chunk["doc_id"] not in case["supporting_docs"]:
        return False
    return any(norm(ev) in norm(chunk["text"]) for ev in case["evidence"])


def doc_relevant(chunk: dict, case: dict) -> bool:
    """Document-level: right document only."""
    return chunk["doc_id"] in case["supporting_docs"]


def rank_metrics(results: list[dict], case: dict, is_relevant) -> dict:
    first = next((i for i, r in enumerate(results[:K], start=1) if is_relevant(r, case)), None)
    return {"hit1": int(first == 1), "hit3": int(first is not None),
            "mrr3": 1.0 / first if first else 0.0}


def mean(values) -> float:
    values = list(values)
    return round(sum(values) / len(values), 4) if values else 0.0


# ------------------------------ part 1 --------------------------------------

def evaluate_retrieval(cases: list[dict]) -> tuple[list[dict], list[dict]]:
    answerable = [c for c in cases if c["answerable"]]
    summary, misses = [], []
    for config in CHUNK_CONFIGS:
        build_index(config)
        for method in METHODS:
            chunk_rows, doc_rows, times = [], [], []
            for case in answerable:
                t = time.perf_counter()
                results = retrieve(case["question"], method=method, top_k=K, config=config,
                                   role=case["role"], min_relevance=MIN_RELEVANCE)
                times.append((time.perf_counter() - t) * 1000)
                cm = rank_metrics(results, case, chunk_relevant)
                chunk_rows.append(cm)
                doc_rows.append(rank_metrics(results, case, doc_relevant))
                if not cm["hit3"]:
                    misses.append({"config": config, "method": method, "id": case["id"],
                                   "type": case["type"], "question": case["question"],
                                   "expected_docs": case["supporting_docs"],
                                   "retrieved": [r["chunk_id"] for r in results]})
            summary.append({
                "config": config, "method": method, "questions": len(answerable),
                "chunk_hit@1": mean(r["hit1"] for r in chunk_rows),
                "chunk_hit@3": mean(r["hit3"] for r in chunk_rows),
                "chunk_mrr@3": mean(r["mrr3"] for r in chunk_rows),
                "doc_hit@1": mean(r["hit1"] for r in doc_rows),
                "doc_hit@3": mean(r["hit3"] for r in doc_rows),
                "doc_mrr@3": mean(r["mrr3"] for r in doc_rows),
                "avg_retrieval_ms": round(mean(times), 1),
            })
            print(f"  config {config} {method:6s} chunk Hit@1={summary[-1]['chunk_hit@1']:.3f} "
                  f"Hit@3={summary[-1]['chunk_hit@3']:.3f} MRR@3={summary[-1]['chunk_mrr@3']:.3f}")
    return summary, misses


# ------------------------------ part 2 --------------------------------------

def evaluate_generation(cases: list[dict], method: str, config: str) -> tuple[dict, list[dict]]:
    restricted = {d.metadata["doc_id"] for d in load_documents()
                  if d.metadata["access_level"] != "public"}
    rows = []
    for i, case in enumerate(cases, start=1):
        r = answer_question(case["question"], method=method, top_k=K, role=case["role"],
                            min_relevance=MIN_RELEVANCE, config=config)
        retrieved_docs = {c["chunk_id"].rsplit("-", 2)[0] for c in r["retrieved_chunks"]}
        leaked = case["role"] == "student" and bool(retrieved_docs & restricted)
        correct = (not r["abstained"]) and answer_correct(r["answer"], case["expected_keywords"]) \
            if case["answerable"] else r["abstained"]
        rows.append({
            "id": case["id"], "type": case["type"], "role": case["role"],
            "question": case["question"], "answerable": case["answerable"],
            "abstained": r["abstained"], "reason": r["reason"], "correct": correct,
            "citations": ";".join(c["chunk_id"] for c in r["citations"]),
            "leaked_restricted": leaked, "latency_ms": r["latency_ms"],
            "answer": r["answer"].replace("\n", " "),
        })
        print(f"  [{i:02d}/{len(cases)}] {case['id']} {'OK ' if correct else 'BAD'} "
              f"{r['reason']} ({r['latency_ms'] / 1000:.1f}s)")

    answerable = [r for r in rows if r["answerable"]]
    should_abstain = [r for r in rows if not r["answerable"]]
    # citation validity: of all answers the model tried to give (not abstained by
    # the model itself or before the LLM), how many had valid citation labels
    attempted = [r for r in rows if r["reason"] == "answered" or
                 r["reason"].startswith(("invalid_citations", "missing_citations",
                                         "unsupported_numbers"))]
    metrics = {
        "method": method, "config": config, "questions": len(rows),
        "answer_accuracy": mean(r["correct"] for r in answerable),
        "abstention_accuracy": mean(r["correct"] for r in should_abstain),
        "false_abstention_rate": mean(r["abstained"] for r in answerable),
        "citation_validity": mean(not r["reason"].startswith(("invalid_citations", "missing_citations"))
                                  for r in attempted),
        "unsupported_number_rejections": sum(r["reason"] == "unsupported_numbers" for r in rows),
        "restricted_leaks": sum(r["leaked_restricted"] for r in rows),
        "average_latency_ms": round(mean(r["latency_ms"] for r in rows), 1),
        "accuracy_by_type": {t: mean(r["correct"] for r in rows if r["type"] == t)
                             for t in dict.fromkeys(r["type"] for r in rows)},
    }
    return metrics, rows


def write_csv(path: Path, rows: list[dict]) -> None:
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true")
    ap.add_argument("--methods", nargs="+", default=["hybrid"], choices=list(METHODS))
    ap.add_argument("--config", default=os.getenv("CHUNK_CONFIG", "C"), choices=list(CHUNK_CONFIGS))
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    cases = json.loads(EVAL_FILE.read_text())
    report = {"generated_at": datetime.now().isoformat(timespec="seconds"),
              "eval_cases": len(cases), "top_k": K, "min_relevance": MIN_RELEVANCE}
    if (OUT / "metrics.json").exists():           # keep earlier generation results
        old = json.loads((OUT / "metrics.json").read_text())
        report["generation"] = old.get("generation", {})

    print("Part 1: retrieval comparison")
    summary, misses = evaluate_retrieval(cases)
    write_csv(OUT / "retrieval_comparison.csv", summary)
    write_csv(OUT / "retrieval_misses.csv", misses)
    report["retrieval"] = summary

    if not args.retrieval_only:
        report.setdefault("generation", {})
        for method in args.methods:
            print(f"\nPart 2: full RAG pipeline ({method}, config {args.config})")
            metrics, rows = evaluate_generation(cases, method, args.config)
            write_csv(OUT / f"generation_results_{method}_{args.config}.csv", rows)
            report["generation"][f"{method}_{args.config}"] = metrics
            print(json.dumps(metrics, indent=2))

    (OUT / "metrics.json").write_text(json.dumps(report, indent=2))
    print(f"\nSaved results to {OUT}")


if __name__ == "__main__":
    main()