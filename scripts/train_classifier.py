"""Run from the repository root: python -m scripts.train_classifier."""
from collections import Counter
from hashlib import sha256
import json
import random
from pathlib import Path
from time import perf_counter

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from news_analyzer import news_lead

LABELS = ["科技", "财经", "体育", "教育", "娱乐", "时政"]


def load_split(split, seen):
    texts, labels, lines = [], [], []
    counts = Counter()
    path = Path(f"data/raw/cnews/cnews.{split}.txt")
    with path.open(encoding="utf-8-sig") as source:
        for number, line in enumerate(source, 1):
            label, _, text = line.partition("\t")
            if label not in LABELS:
                continue
            counts["before"] += 1
            text = text.strip()
            if not text or "\ufffd" in text or "\0" in text:
                counts["invalid"] += 1
                continue
            key = sha256("".join(text.split()).encode()).digest()
            if key in seen:
                counts["duplicates"] += 1
                continue
            seen.add(key)
            texts.append(text)
            labels.append(label)
            lines.append(number)
    if set(labels) != set(LABELS):
        raise ValueError(f"{path} 清洗后缺少类别")
    return texts, labels, lines, {**counts, "after": len(texts), "classes": Counter(labels)}


def main():
    seen = set()
    train, y_train, _, a = load_split("train", seen)
    val, y_val, _, b = load_split("val", seen)
    test, y_test, lines, c = load_split("test", seen)
    result = {"splits": {"train": a, "val": b, "test": c}, "labels": LABELS}
    rng = random.Random(42)
    indices = []
    for label in LABELS:
        pool = [i for i, y in enumerate(y_train) if y == label]
        indices.extend(rng.sample(pool, min(1000, len(pool))))
    result["train_sample"] = Counter(y_train[i] for i in indices)
    tfidf = TfidfVectorizer(analyzer="char", preprocessor=news_lead,
                            ngram_range=(1, 2), min_df=3,
                            max_features=40000, sublinear_tf=True)
    x_train = tfidf.fit_transform(train[i] for i in indices)
    y_train = [y_train[i] for i in indices]
    del train
    x_val = tfidf.transform(val)
    candidates = {
        "NB": [MultinomialNB(alpha=a) for a in (0.1, 1.0)],
        "SVM": [LinearSVC(C=c, dual=True, random_state=42) for c in (0.5, 1.0)],
    }
    models = {}
    for name, options in candidates.items():
        trials = []
        for model in options:
            start = perf_counter()
            model.fit(x_train, y_train)
            elapsed = perf_counter() - start
            score = f1_score(y_val, model.predict(x_val), average="macro")
            trials.append({"model": str(model), "val_macro_f1": score, "fit_s": elapsed})
        best = max(range(len(options)), key=lambda i: trials[i]["val_macro_f1"])
        models[name] = options[best]
        result[name] = {"trials": trials, "best": trials[best]}

    winner = max(models, key=lambda name: result[name]["best"]["val_macro_f1"])
    result["selected"] = winner
    Path("outputs").mkdir(exist_ok=True)
    # Keep one shared vectorizer and both estimators for interactive evaluation.
    joblib.dump((tfidf, models, LABELS, [t[:500] for t in test], y_test),
                "outputs/eval_classification.joblib", compress=3)
    x_test = tfidf.transform(test)
    for name, model in models.items():
        start = perf_counter()
        pred = model.predict(x_test)
        result[name].update(
            predict_s=perf_counter() - start,
            report=classification_report(y_test, pred, output_dict=True, zero_division=0),
            confusion=confusion_matrix(y_test, pred, labels=LABELS).tolist(),
            errors=[{"line": n, "true": y, "pred": p}
                    for n, y, p in zip(lines, y_test, pred) if y != p][:10],
        )
        print(name, result[name]["report"]["macro avg"])
    joblib.dump(Pipeline([("tfidf", tfidf), ("classifier", models[winner])]),
                "outputs/classifier.joblib", compress=3)
    Path("experiments/classification.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
