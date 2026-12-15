"""校验 data/demo 与 data/demo_manifest.csv 是否一致。

只使用标准库，可在仓库根目录运行：

    python scripts/validate_demo.py

检查项包括：清单字段、文件编号、UTF-8 编码、行尾换行、正文空白、
类别分布、重复正文、最少汉字数、句末标点，以及每个 TXT 的 SHA-256。
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR = os.path.join(ROOT, "data", "demo")
MANIFEST = os.path.join(ROOT, "data", "demo_manifest.csv")

COLUMNS = ["FileName", "Category", "SourceSplit", "SourceLine", "SHA256"]
CATEGORIES = ("科技", "财经", "体育", "教育", "娱乐", "时政")
PER_CATEGORY = 200
EXPECTED_FILES = len(CATEGORIES) * PER_CATEGORY
MIN_CJK = 150
MIN_SENTENCE_ENDS = 3
SENTENCE_ENDS = "。！？"


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not os.path.isfile(MANIFEST):
        print(f"错误：找不到清单 {MANIFEST}")
        return 1
    if not os.path.isdir(DEMO_DIR):
        print(f"错误：找不到样本目录 {DEMO_DIR}")
        return 1

    with open(MANIFEST, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        actual_columns = reader.fieldnames or []
        if actual_columns != COLUMNS:
            errors.append(f"清单字段应为 {COLUMNS}，实际为 {actual_columns}")
        rows = list(reader)

    if len(rows) != EXPECTED_FILES:
        errors.append(f"清单应有 {EXPECTED_FILES} 条记录，实际为 {len(rows)} 条")

    expected_names = [f"news_{i:04d}.txt" for i in range(1, EXPECTED_FILES + 1)]
    actual_names = [row.get("FileName", "") for row in rows]
    if actual_names != expected_names:
        errors.append(f"清单中的 FileName 未按 news_0001.txt 至 {expected_names[-1]} 连续排列")

    extra = sorted(set(os.listdir(DEMO_DIR)) - set(actual_names))
    if extra:
        errors.append(f"样本目录存在清单之外的文件：{extra[:5]}")

    category_counts: Counter[str] = Counter()
    seen_texts: dict[str, str] = {}
    seen_lines: dict[str, str] = {}
    question_files: list[str] = []

    for row in rows:
        name = row.get("FileName", "")
        path = os.path.join(DEMO_DIR, name)
        if not name or os.path.basename(name) != name:
            errors.append(f"非法文件名：{name!r}")
            continue
        if not os.path.isfile(path):
            errors.append(f"缺少文件：{name}")
            continue

        category = row.get("Category", "")
        if category not in CATEGORIES:
            errors.append(f"{name}：类别 {category!r} 不在约定的六类中")
        category_counts[category] += 1

        if row.get("SourceSplit") != "test":
            errors.append(f"{name}：SourceSplit 应为 test，实际为 {row.get('SourceSplit')!r}")

        line = row.get("SourceLine", "")
        if not line.isdigit() or not 1 <= int(line) <= 10000:
            errors.append(f"{name}：SourceLine 非法：{line!r}")
        elif line in seen_lines:
            errors.append(f"{name}：SourceLine 与 {seen_lines[line]} 重复")
        else:
            seen_lines[line] = name

        expected_hash = row.get("SHA256", "")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            errors.append(f"{name}：SHA256 格式不正确")

        data = open(path, "rb").read()
        if hashlib.sha256(data).hexdigest() != expected_hash:
            errors.append(f"{name}：SHA-256 与清单不一致（是否被换行转换或手工编辑过？）")

        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{name}：不是合法的 UTF-8：{exc}")
            continue

        if "\ufffd" in text:
            errors.append(f"{name}：包含 U+FFFD 替换符")
        if "\x00" in text:
            errors.append(f"{name}：包含空字符")
        if "\r" in text:
            errors.append(f"{name}：包含 CR，应为 LF 换行")
        if not text.endswith("\n"):
            errors.append(f"{name}：文件末尾缺少换行符")
            body = text
        else:
            body = text[:-1]
        if body != body.strip():
            errors.append(f"{name}：正文两端存在多余空白")

        cjk = sum(1 for ch in body if "\u4e00" <= ch <= "\u9fff")
        if cjk < MIN_CJK:
            errors.append(f"{name}：汉字数 {cjk} 少于 {MIN_CJK}")
        ends = sum(body.count(ch) for ch in SENTENCE_ENDS)
        if ends < MIN_SENTENCE_ENDS:
            errors.append(f"{name}：句末标点数 {ends} 少于 {MIN_SENTENCE_ENDS}")

        normalized = re.sub(r"\s+", "", body)
        if normalized in seen_texts:
            errors.append(f"{name}：正文与 {seen_texts[normalized]} 重复")
        else:
            seen_texts[normalized] = name

        if "?" in body:
            question_files.append(name)

    for category in CATEGORIES:
        if category_counts[category] != PER_CATEGORY:
            errors.append(
                f"类别 {category} 应有 {PER_CATEGORY} 篇，实际为 {category_counts[category]} 篇"
            )

    if question_files:
        warnings.append(
            f"{len(question_files)} 篇正文含 '?'（源语料缺字或网址），未计为错误："
            f"{', '.join(question_files[:5])}{' ...' if len(question_files) > 5 else ''}"
        )

    print(f"清单记录：{len(rows)} 条")
    print("类别分布：" + "，".join(f"{c}={category_counts[c]}" for c in CATEGORIES))
    if warnings:
        for warning in warnings:
            print(f"提示：{warning}")

    if errors:
        print(f"\n发现 {len(errors)} 个问题：")
        for error in errors[:50]:
            print(f"  - {error}")
        if len(errors) > 50:
            print(f"  ... 另有 {len(errors) - 50} 个问题未显示")
        return 1

    print("\n校验通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
