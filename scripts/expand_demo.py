"""保留原 600 篇的顺序和内容，复现六类各 200 篇的 CNews 演示集。"""
import csv
import hashlib
from pathlib import Path
import random
import sys

from validate_demo import CATEGORIES, COLUMNS, MIN_CJK, MIN_SENTENCE_ENDS, PER_CATEGORY, SENTENCE_ENDS

ROOT = Path(__file__).resolve().parents[1]


def main(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != "50eca8f454908c842da883d34e5953df6203685dffe1f3fbfad1d22687d2aad3":
        raise ValueError("请使用 data/README.md 指定的 CNews 测试集")
    manifest = ROOT / "data/demo_manifest.csv"
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        initial = list(csv.DictReader(f))[:600]
    if len(initial) != 600:
        raise ValueError("缺少原始 600 篇的抽样清单")
    used = {int(row["SourceLine"]) for row in initial}
    pools = {category: [] for category in CATEGORIES}
    seen = set()
    with source.open(encoding="utf-8-sig") as f:
        for number, line in enumerate(f, 1):
            label, _, text = line.partition("\t")
            text = text.strip()
            if label not in pools or "\ufffd" in text or "\0" in text:
                continue
            key = "".join(text.split())
            if key in seen:
                continue
            seen.add(key)
            if number in used or sum("\u4e00" <= c <= "\u9fff" for c in text) < MIN_CJK:
                continue
            if sum(text.count(c) for c in SENTENCE_ENDS) >= MIN_SENTENCE_ENDS:
                pools[label].append((label, number, text))
    rng = random.Random(20261213)
    extra = []
    for category in CATEGORIES:
        old = sum(row["Category"] == category for row in initial)
        extra.extend(rng.sample(pools[category], PER_CATEGORY - old))
    rng.shuffle(extra)
    for i, (label, number, text) in enumerate(extra, 601):
        name = f"news_{i:04d}.txt"
        data = (text + "\n").encode("utf8")
        dest = ROOT / "data/demo" / name
        if dest.exists() and dest.read_bytes() != data:
            raise ValueError(f"{name} 已存在且正文不同")
        dest.write_bytes(data)
        initial.append(dict(FileName=name, Category=label, SourceSplit="test", SourceLine=number,
                            SHA256=hashlib.sha256(data).hexdigest()))
    with manifest.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(initial)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "data/raw/cnews/cnews.test.txt")
