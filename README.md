# 中文新闻文本分析系统

本项目面向本地中文新闻批量阅读。桌面原型支持读取 TXT 文稿、六类新闻分类、关键词提取、三种抽取式摘要、K-means 文本聚类、NMF 话题发现、Jieba 词性标注实体候选提取、结果浏览和 JSON 导出。

## 复现实验

完成下方环境准备后，在仓库根目录运行：

```powershell
.\.venv\Scripts\python.exe scripts/validate_demo.py
.\.venv\Scripts\python.exe scripts/download_data.py
.\.venv\Scripts\python.exe -m scripts.train_classifier
.\.venv\Scripts\python.exe -m scripts.evaluate_summary
```

下载脚本从 Hugging Face 获取并校验五个文件。原始数据与本地训练的 `outputs/classifier.joblib` 不纳入 Git。新克隆需先训练才能显示分类；缺少模型时分类字段为 `null`。摘要默认方法和位置权重读取 `experiments/summary.json`。详见[实验记录](experiments/实验记录.md)。

## 启动原型

```powershell
.\.venv\Scripts\python.exe app.py
```

选择 `data/demo/` 可分析准备好的新闻文本。分析后可按列表浏览关键词、摘要、K-means 聚类编号、NMF 话题编号与关键词、人物地点机构候选及原文，并导出 JSON。聚类编号和话题编号是模型标签，需查看对应关键词理解其含义。

实体抽取调用 Jieba 的词性标注，将 `nr`、`ns`、`nt` 分别作为人物、地点和机构候选。其表现受分词词典影响，可能漏标或错标。报告中应称为基于词性规则的实体候选抽取，并通过人工抽查评价效果。

## 环境准备

课程附件首选高于 Python 3.12 的版本。建议使用 Python 3.13，先用 `python --version` 确认当前终端选中了预期的解释器，再在本目录执行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m tkinter
```

最后一条命令可打开 Tkinter 的测试窗口。Tkinter 由带有 Tcl/Tk 的 Python 安装提供。跑完实验后补充实际使用的 Python 和依赖版本。

## 数据与输出约定

- `data/raw/` 放公开数据，`data/demo/` 放界面导入用的独立 UTF-8 文本。
- 修改 `data/demo/` 或其清单后，运行 `python scripts/validate_demo.py` 复核文件编号、编码、SHA-256、类别分布和重复情况。
- 批处理结果预定保存在 `outputs/result_log.json`，顶层是数组，每篇新闻占一条。字段包括 `TimeStamp`、`FileName`、`Title`、`Document`、`Category`、`Keywords`、`Summary`。`Document` 保存原文，`Keywords` 使用字符串数组。无标题时留空。
- 摘要模块保留原文句子位置，供界面定位。提交前核对至少 500 条有效结果。
- 提交清单指定 `result_log.json`，附件详细说明另列 `.jsonl` 或 `.csv`。提交时以课程平台的最终要求为准。
