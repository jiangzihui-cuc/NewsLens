"""Compare extractive methods on fixed CNewSum dev/test samples."""
import json
from pathlib import Path
import random

import pyarrow.parquet as pq
from evaluation import score_summaries as evaluate
from news_analyzer import SUMMARY_METHODS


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


def main():
    seen = set()
    dev = sample("dev", 200, seen)
    trials = {w: evaluate(dev, SUMMARY_METHODS[2], w) for w in (0.25, 0.5, 0.75)}
    weight = max(trials, key=lambda w: trials[w]["rougeL"])
    validation = {m: evaluate(dev, m, weight) for m in SUMMARY_METHODS[:2]}
    validation[SUMMARY_METHODS[2]] = trials[weight]
    winner = max(validation, key=lambda m: validation[m]["rougeL"])
    test = sample("test", 1000, seen)
    save_samples(test)
    results = {m: evaluate(test, m, weight) for m in SUMMARY_METHODS}
    report = {"selected": winner, "weight": weight, "trials": trials,
              "dev": validation, "test": results, "example_reference": test[0]["summary"],
              "dev_ids": [r["id"] for r in dev], "test_ids": [r["id"] for r in test]}
    Path("experiments/summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(winner, weight, {k: v["rougeL"] for k, v in results.items()})


def save_samples(test):
    Path("outputs").mkdir(exist_ok=True)
    Path("outputs/eval_summary.json").write_text(json.dumps([
        {k: row[k] for k in ("id", "article", "summary")} for row in test
    ], ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
