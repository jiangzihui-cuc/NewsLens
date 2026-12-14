# 中文新闻文本分析系统

本项目面向本地中文新闻的批量阅读，计划实现目录导入、新闻分类、关键词提取、抽取式摘要、结果浏览与导出。先用 20 篇真实新闻跑通流程，再用约 600 篇留出样本验收批处理。

## 开工顺序

1. 按 [数据准备说明](data/README.md) 下载、核验并整理数据。
2. 查阅 [实验记录模板](experiments/实验记录模板.md)，固定样本、预处理和评测口径，完成分类与摘要的比较后选择系统默认方法。
3. 接入图形界面、关键词和导出，用 [系统测试模板](tests/系统测试模板.md) 记录联调与验收结果。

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
- 批处理结果预定保存在 `outputs/result_log.json`，顶层是数组，每篇新闻占一条。字段包括 `TimeStamp`、`FileName`、`Title`、`Document`、`Category`、`Keywords`、`Summary`。`Document` 保存原文，`Keywords` 使用字符串数组。无标题时留空。
- 摘要模块保留原文句子位置，供界面定位。提交前核对至少 500 条有效结果。
- 提交清单指定 `result_log.json`，附件详细说明另列 `.jsonl` 或 `.csv`。提交时以课程平台的最终要求为准。
