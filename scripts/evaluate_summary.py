"""Compare extractive methods on fixed CNewSum dev/test samples."""
import json
from pathlib import Path
import random
from statistics import mean
from time import perf_counter

import pyarrow.parquet as pq
from rouge_score.rouge_scorer import RougeScorer

from news_analyzer import SUMMARY_METHODS, summarize_extractive


class Characters:
    def tokenize(self, text):
        return [char for char in text.lower() if char.isalnum()]


def sample(split, size, seen):
    source = pq.ParquetFile(f"data/raw/cnewsum/{split}.parquet")
    rows = []
    for batch in source.iter_batches(512):
        for row in batch.to_pylist():
            key = "".join((row["article"] or "").split())
            if key and key not in seen and (row["summary"] or "").strip():
                seen.add(key)
                rows.append(row)
    return random.Random(42).sample(rows, size)


def evaluate(rows, method, weight):
    scorer = RougeScorer(["rouge1", "rouge2", "rougeL"], tokenizer=Characters())
    start = perf_counter()
    predictions = [summarize_extractive(row["article"], 3, method, weight) for row in rows]
    elapsed = perf_counter() - start
    scores = [scorer.score(row["summary"], pred) for row, pred in zip(rows, predictions)]
    return {**{k: mean(s[k].fmeasure for s in scores) for k in scores[0]},
            "seconds": elapsed, "example": predictions[0]}


def main():
    seen = set()
    dev = sample("dev", 200, seen)
    trials = {w: evaluate(dev, SUMMARY_METHODS[2], w) for w in (0.25, 0.5, 0.75)}
    weight = max(trials, key=lambda w: trials[w]["rougeL"])
    validation = {m: evaluate(dev, m, weight) for m in SUMMARY_METHODS[:2]}
    validation[SUMMARY_METHODS[2]] = trials[weight]
    winner = max(validation, key=lambda m: validation[m]["rougeL"])
    test = sample("test", 1000, seen)
    results = {m: evaluate(test, m, weight) for m in SUMMARY_METHODS}
    report = {"selected": winner, "weight": weight, "trials": trials,
              "dev": validation, "test": results, "example_reference": test[0]["summary"],
              "dev_ids": [r["id"] for r in dev], "test_ids": [r["id"] for r in test]}
    Path("experiments/summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(winner, weight, {k: v["rougeL"] for k, v in results.items()})


if __name__ == "__main__":
    main()
