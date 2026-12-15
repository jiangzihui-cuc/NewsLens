"""Shared batch pipeline for the desktop and local browser interfaces."""
from collections import Counter
from math import log
import re
import time

from news_analyzer import (build_tfidf, cluster_news, discover_topics, extract_entities,
                           extract_keywords, summary_spans, word_features)


DEFAULT_TASKS = {"Category", "Keywords", "Summary", "Entities", "Cluster", "Topic"}


def analyze(articles, classifier, method, weight, count, tasks=DEFAULT_TASKS, progress=None):
    records = []
    notices = []
    nouns = []
    for name, text in articles:
        row = {"TimeStamp": time.strftime("%Y-%m-%d %H:%M:%S"),
               "FileName": name, "Title": "", "Document": text}
        if "Keywords" in tasks:
            row["Keywords"] = extract_keywords(text)
        if "Entities" in tasks:
            row["Entities"] = extract_entities(text)
        if "Summary" in tasks:
            spans = summary_spans(text, method=method, position_weight=weight)
            row.update(Summary="".join(text[a:b] for a, b in spans),
                       SummaryMethod=method, SummarySpans=spans)
        if "Sentiment" in tasks:
            row["Sentiment"] = sentiment(text)
        if tasks & {"Topic", "Cluster"}:
            nouns.append(word_features(text)[0])
        records.append(row)
        if progress:
            progress(len(records), "逐篇提取")
    documents = [row["Document"] for row in records]
    if "Category" in tasks and records:
        if classifier is None:
            notices.append("未分类，请先运行 python -m scripts.train_classifier")
        labels = classifier.predict(documents) if classifier is not None else [None]*len(records)
        for row, label in zip(records, labels):
            row["Category"] = str(label) if label is not None else None
    if len(records) >= 2 and tasks & {"Topic", "Cluster", "Related"}:
        if progress:
            progress(len(records), "计算语料向量与分组")
        features = build_tfidf(documents)
        if "Related" in tasks:
            matrix = features[1]
            scores = (matrix @ matrix.T).toarray()
            for i, row in enumerate(records):
                row["Related"] = [
                    {"file": records[j]["FileName"], "score": round(float(scores[i,j]), 5)}
                    for j in (-scores[i]).argsort()[:4] if j != i and scores[i,j] > 0
                ][:3]
        for key, fit in (("Cluster", cluster_news), ("Topic", discover_topics)):
            if key not in tasks:
                continue
            try:
                labels, _ = fit(documents, count, features=features)
                profiles = group_profiles(records, nouns, labels)
                for row, label in zip(records, labels):
                    row[key] = profiles[label]
            except ValueError as error:
                notices.append(f"{key} 分析失败，请增加有共同词项的新闻或减少分组数：{error}")
    return records, notices


DOMAINS = {
    "消费电子": "数码 相机 电脑 手机 屏幕 显示器 像素 镜头 英寸 笔记本 耳机 苹果 索尼".split(),
    "互联网与通信": "通信 运营商 互联网 网络 软件 电信 数据 用户 平台 移动 服务器 搜索".split(),
    "证券与投资": "股票 基金 证券 投资者 市场 股价 股市 指数 交易 资本 股东 上市公司".split(),
    "银行与经济": "银行 贷款 货币 经济 利率 通胀 存款 金融 央行 增长 信贷".split(),
    "体育赛事": "球员 球队 冠军 比赛 主教练 联赛 赛季 进球 篮球 足球 决赛 选手".split(),
    "教育与招生": "学校 高考 招生 大学 教育 学生 考试 高校 教师 考生 留学 政策 校园".split(),
    "影视与演艺": "影片 导演 演员 电影 角色 电视剧 音乐 剧组 演出 歌曲 明星 票房".split(),
    "公共事务": "政府 部门 领导 会议 发展 人民 社会 建设 国家 管理 改革 书记".split(),
}


def group_name(bags, terms):
    # Count coverage per document so a long article cannot dominate the whole group.
    scores = {name: sum(min(3, sum(word in bag for word in cues)) for bag in bags)
              for name, cues in DOMAINS.items()}
    best = max(scores, key=scores.get)
    if scores[best] >= max(2, len(bags)) and list(scores.values()).count(scores[best]) == 1:
        return f"{best}｜{'、'.join(terms[:2])}"
    return " · ".join(terms[:3])


def group_profiles(records, nouns, labels):
    """Name groups by discriminative nouns; keep each extract traceable to a file."""
    global_df = Counter(word for bag in nouns for word in bag)
    profiles = {}
    for label in sorted(set(labels)):
        members = [i for i, v in enumerate(labels) if v == label]
        df = Counter(word for i in members for word in nouns[i])
        freq = sum_counts(nouns, members)
        def importance(word):
            idf = 1 + log((len(records)+1)/(global_df[word]+1))
            return df[word] * idf * (1 + log(freq[word]/df[word]))
        terms = sorted(df, key=importance, reverse=True)[:8]
        def match(text):
            return sum(8-j for j, word in enumerate(terms) if word in text)
        extracts = []
        for i in sorted(members, key=lambda i: match(nouns[i]), reverse=True)[:6]:
            row = records[i]
            text = row["Document"]
            candidates = [text[a:b] for a,b in summary_spans(text, 3, "TextRank")]
            if not candidates:
                continue
            sentence = max(candidates, key=match)[:150]
            if any(x["text"] == sentence for x in extracts):
                continue
            extracts.append({"file": row["FileName"], "text": sentence})
            if len(extracts) == 2:
                break
        title = group_name([nouns[i] for i in members], terms)
        profiles[label] = {"id": label, "name": title or f"分组 {label}",
                           "keywords": terms, "extracts": extracts, "size": len(members)}
    return profiles


def sum_counts(nouns, members):
    freq = Counter()
    for i in members:
        freq.update(nouns[i])
    return freq


# Small, inspectable baseline for the web demo, not a trained sentiment model.
POSITIVE = set("成功 突破 创新高 增长 回升 改善 获奖 夺冠 胜利 领先 优秀 支持 好评 提升 盈利 利好 喜爱 满意 荣获 赞扬 受益 看好 进步 复苏".split())
NEGATIVE = set("失败 亏损 下跌 下降 损失 批评 受伤 事故 风险 危机 死亡 质疑 反对 失望 不满 违法 灾害 冲突 恶化 丑闻 暴跌 落败 遇难 受损".split())
TERMS = re.compile(r"(没有|未能|并未|并不|不再|未|无|不)?(" + "|".join(sorted(POSITIVE | NEGATIVE)) + ")")


def sentiment(text):
    hits = Counter()
    score = 0
    for match in TERMS.finditer(text):
        negate, word = match.groups()
        hits[match.group()] += 1
        score += (1 if word in POSITIVE else -1) * (-1 if negate else 1)
    return {"label": "正面" if score > 0 else "负面" if score < 0 else "中性",
            "score": score, "terms": dict(hits)}
