"""Utilities for discovering topics and extracting simple news entities.

The topic workflow uses character n-gram TF-IDF with K-means and NMF.
Entity extraction uses Jieba's part-of-speech tags and is a lightweight
baseline intended for exploration, not a trained named-entity recognizer.
"""

from collections import Counter
from functools import lru_cache
import re

import networkx as nx
import jieba.posseg as posseg
from sklearn.cluster import KMeans
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer


def news_lead(text):
    """Keep the same input budget for classifier training and prediction."""
    return text[:500].lower()


def build_tfidf(documents, max_features=12000):
    """Build a sparse TF-IDF matrix for Chinese news documents.

    Character n-grams avoid dependency on a particular Chinese tokenizer.
    Returns the fitted vectorizer and document-term matrix.
    """
    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 4),
        min_df=1 if len(documents) < 20 else 2,
        max_features=max_features,
        sublinear_tf=True,
    )
    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError:
        vectorizer.set_params(min_df=1, ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(documents)
    return vectorizer, matrix


def cluster_news(documents, cluster_count=6, random_state=42, features=None):
    """Cluster documents and return labels and top terms for each cluster."""
    if len(documents) < 2:
        raise ValueError("至少需要两篇非空新闻才能进行聚类。")
    actual_count = min(max(2, cluster_count), len(documents))
    vectorizer, matrix = features or build_tfidf(documents)
    model = KMeans(n_clusters=actual_count, random_state=random_state, n_init=10)
    labels = model.fit_predict(matrix)
    terms = vectorizer.get_feature_names_out()
    summaries = {}
    for cluster_id, center in enumerate(model.cluster_centers_):
        top_indices = center.argsort()[::-1][:8]
        summaries[cluster_id] = [terms[index] for index in top_indices if center[index] > 0]
    return labels.tolist(), summaries


def discover_topics(documents, topic_count=6, random_state=42, features=None):
    """Fit an NMF topic model and return dominant topics and topic keywords."""
    if len(documents) < 2:
        raise ValueError("至少需要两篇非空新闻才能发现话题。")
    actual_count = min(max(2, topic_count), len(documents))
    vectorizer, matrix = features or build_tfidf(documents)
    actual_count = min(actual_count, matrix.shape[1])
    model = NMF(n_components=actual_count, init="nndsvda", random_state=random_state,
                max_iter=300)
    weights = model.fit_transform(matrix)
    terms = vectorizer.get_feature_names_out()
    topic_terms = {}
    for topic_id, component in enumerate(model.components_):
        top_indices = component.argsort()[::-1][:8]
        topic_terms[topic_id] = [terms[index] for index in top_indices if component[index] > 0]
    labels = weights.argmax(axis=1).tolist()
    return labels, topic_terms


STOP_TERMS = set("记者 报道 编辑 时候 消息 事情 问题 时间 方面 部分 情况 目前 昨天 今天 今年 去年 工作 这里 过程 大家 个人 可能 表示 认为 相关 现在 来源 采访 新浪 搜狐 网站 进行 参加 人员 结果 原因 东西 地方 关系 朋友 感觉 人们 方式 现场 中国 国内 人士 世界".split())


@lru_cache(maxsize=256)
def word_features(text):
    """Keep compact counts only, so keyword and entity extraction share one POS pass."""
    nouns, entities = Counter(), Counter()
    names = {"nr": "人物", "nrfg": "人物", "nrt": "人物", "ns": "地点", "nt": "机构"}
    for raw, tag in posseg.cut(text):
        token = raw.strip()
        if len(token) < 2 or token in STOP_TERMS or token.isdigit():
            continue
        if tag.startswith("n") or tag in ("eng", "vn"):
            nouns[token] += 1
        if tag in names and re.fullmatch(r"[\u3400-\u9fff·A-Za-z]+", token):
            entities[(names[tag], token)] += 1
    return nouns, entities


def extract_entities(text, limit=20):
    """Extract person, location, and organization candidates with Jieba POS.

    Jieba tags include nr (person), ns (place), and nt (organization). The
    result preserves tag labels and occurrence counts for transparent review.
    """
    _, found = word_features(text)
    return [
        {"type": entity_type, "text": entity, "count": count}
        for (entity_type, entity), count in found.most_common(limit)
    ]


def extract_keywords(text, limit=8):
    """Return frequent Jieba nouns and proper nouns as document keywords."""
    candidates, _ = word_features(text)
    return [word for word, _ in candidates.most_common(limit)]


SUMMARY_METHODS = ("Lead-3", "TextRank", "位置加权 TextRank")


def summary_spans(text, sentence_count=3, method="Lead-3", position_weight=0.5):
    """Return ordered [start, end) offsets into the original document."""
    if method not in SUMMARY_METHODS:
        raise ValueError(f"未知摘要方法：{method}")
    spans = []
    for match in re.finditer(r'[^。！？!?\r\n]+[。！？!?]*[”’」』]*', text):
        part = match.group().strip()
        if part:
            start = match.start() + len(match.group()) - len(match.group().lstrip())
            spans.append((start, start + len(part)))
    if sentence_count <= 0:
        return []
    if method == "Lead-3" or len(spans) <= sentence_count:
        return spans[:sentence_count]

    # Bound the sentence graph for unusually long input files.
    spans = spans[:200]
    vectors = TfidfVectorizer(analyzer="char", ngram_range=(1, 2)).fit_transform(
        text[a:b] for a, b in spans)
    matrix = (vectors @ vectors.T).tocsr()
    matrix.setdiag(0)
    matrix.eliminate_zeros()
    scores = nx.pagerank(nx.from_scipy_sparse_array(matrix), alpha=0.85)
    if method == "位置加权 TextRank":
        peak = max(scores.values())
        scores = {i: (1 - position_weight) * s / peak + position_weight / (i + 1)
                  for i, s in scores.items()}
    best = sorted(scores, key=scores.get, reverse=True)[:sentence_count]
    return [spans[i] for i in sorted(best)]


def summarize_extractive(text, sentence_count=3, method="Lead-3", position_weight=0.5):
    spans = summary_spans(text, sentence_count, method, position_weight)
    return "".join(text[a:b] for a, b in spans)
