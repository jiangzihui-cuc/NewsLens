"""Run user-selected methods on identical, labelled local test samples."""
import csv
import hashlib
import json
from pathlib import Path
import random
from statistics import mean
from time import perf_counter
from typing import Literal

from fastapi import HTTPException
import joblib
from pydantic import BaseModel, Field
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

from news_analyzer import SUMMARY_METHODS, summarize_extractive

OUTPUT = Path(__file__).resolve().parent / "outputs"


class Evaluation(BaseModel):
    task: Literal["classification", "summary"]
    methods: list[str] = Field(min_length=1, max_length=3)
    size: int = Field(ge=1, le=5976)
    seed: int = Field(default=42, ge=0, le=999999)
    weight: float = Field(default=0.75, ge=0, le=1)
    sentences: int = Field(default=3, ge=1, le=5)
    source: Literal["test", "demo", "selected"] = "test"
    files: list[str] = Field(default_factory=list, max_length=1200)


def demo_samples(options):
    root = OUTPUT.parent / "data"
    with (root / "demo_manifest.csv").open(encoding="utf-8-sig") as source:
        manifest = {r["FileName"]: r for r in csv.DictReader(source)}
    files = list(manifest) if options.source == "demo" else options.files
    if not files or len(files) != len(set(files)) or not set(files) <= manifest.keys():
        raise HTTPException(400, "请选择有效且不重复的内置新闻")
    texts, labels = [], []
    for name in files:
        text = (root / "demo" / name).read_text(encoding="utf-8")
        if hashlib.sha256(text.encode()).hexdigest() != manifest[name]["SHA256"]:
            raise HTTPException(400, f"{name} 与标注清单不一致，无法评估")
        texts.append(text.strip())
        labels.append(manifest[name]["Category"])
    return files, texts, labels


class Characters:
    def tokenize(self, text):
        return [char for char in text.lower() if char.isalnum()]


def score_summaries(rows, method, weight, sentences=3):
    from rouge_score.rouge_scorer import RougeScorer
    scorer = RougeScorer(["rouge1", "rouge2", "rougeL"], tokenizer=Characters())
    start = perf_counter()
    predictions = [summarize_extractive(row["article"], sentences, method, weight) for row in rows]
    elapsed = perf_counter() - start
    scores = [scorer.score(row["summary"], pred) for row, pred in zip(rows, predictions)]
    return {**{k: mean(s[k].fmeasure for s in scores) for k in scores[0]},
            "seconds": elapsed, "example": predictions[0]}


def evaluate(options):
    classification = options.task == "classification"
    allowed = {"NB", "SVM"} if classification else set(SUMMARY_METHODS)
    if not set(options.methods) <= allowed or len(set(options.methods)) != len(options.methods):
        raise HTTPException(400, "请选择与任务匹配且不重复的算法")
    path = OUTPUT / ("eval_classification.joblib" if classification else "eval_summary.json")
    if not path.exists():
        raise HTTPException(400, "未找到评估资源，请使用完整便携包或重新运行对应实验脚本。")
    rng = random.Random(options.seed)
    if not classification:
        if options.source != "test":
            raise HTTPException(400, "摘要评估需要 CNewSum 人工参考摘要")
        if "Lead-3" in options.methods and options.sentences != 3:
            raise HTTPException(400, "比较 Lead-3 时请将摘要句数设为 3")
        pool = json.loads(path.read_text(encoding="utf-8"))
        if options.size > len(pool):
            raise HTTPException(400, f"可用摘要样本为 {len(pool)} 篇")
        rows = rng.sample(pool, options.size)
        return {"size": len(rows), "reference": rows[0]["summary"], "input": rows[0]["article"],
                "scores": {m: score_summaries(rows, m, options.weight, options.sentences)
                           for m in options.methods}}

    tfidf, models, labels, texts, truth = joblib.load(path)
    files = []
    if options.source == "test":
        if not len(labels) <= options.size <= len(texts):
            raise HTTPException(400, f"分类样本数应在 {len(labels)} 到 {len(texts)} 之间")
        groups = [[i for i, y in enumerate(truth) if y == label] for label in labels]
        for group in groups:
            rng.shuffle(group)
        rng.shuffle(groups)
        indices = []
        while len(indices) < options.size:
            indices.extend(group.pop() for group in groups if group)
        indices = indices[:options.size]
    else:
        files, texts, truth = demo_samples(options)
        indices = list(range(len(files)))
    y = [truth[i] for i in indices]
    x = tfidf.transform(texts[i] for i in indices)
    scores = {}
    for name in options.methods:
        start = perf_counter()
        pred = models[name].predict(x)
        elapsed = perf_counter() - start
        scores[name] = {"accuracy": accuracy_score(y, pred),
                        "macro": f1_score(y, pred, average="macro"),
                        "matrix": confusion_matrix(y, pred, labels=labels).tolist(),
                        "seconds": elapsed, "example": str(pred[0]),
                        "predictions": pred.tolist() if files else []}
    return {"size": len(indices), "labels": labels, "scores": scores,
            "input": texts[indices[0]], "reference": y[0], "files": files, "truth": y if files else []}
