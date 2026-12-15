# 中文新闻文本分析系统

本项目面向本地中文新闻批量阅读。桌面原型支持读取 TXT 文稿、六类新闻分类、关键词提取、三种抽取式摘要、K-means 文本聚类、NMF 话题发现、Jieba 词性标注实体候选提取、结果浏览和 JSON 导出。

## 本地网页版

**课堂展示**：完整解压 `NewsLens-Web-Windows.zip`，双击其中的 `双击启动闻析.cmd`。适用于 Windows 10/11 x64，无须安装 Python、Node.js 或数据库。保留命令窗口，浏览器没有自动打开时复制窗口中的 `http://127.0.0.1:端口`。关闭该窗口结束服务。便携包单独生成在仓库同级目录，不属于课程限大小的源码包。

- **数据总览**：启动只加载原文与基础数量。首页可一键选择前 10 篇、前 100 篇或全部新闻，也可在设置中指定篇数、勾选项或筛选结果。点击统计卡进入对应列表，点击平均篇幅按长度降序浏览。分析后点击篇幅柱形、分类扇区、词云、情感或实体节点可查看匹配新闻，点「返回分析图表」继续探索。导出 JSON 或 JSONL 保存最近一次分析的整批数据。
- **新闻管理**：导入目录及子目录中的 UTF-8 TXT，按文件名、正文或分析状态筛选。可跨页勾选或勾选全部匹配项；勾选会自动切换到“已勾选”范围。分析后点击摘要句可定位原文。相似新闻按本批字符 TF-IDF 余弦相似度推荐最多三篇其他文章。单篇最多 5 万字符，每批最多 1,200 篇、12 MB、300 万字符。
- **文本分析**：粘贴或加载示例，单独选择分词、分类、摘要等任务。单篇分析不改动批量结果。
- **话题探索**：至少两篇，选择 NMF 或 K-means。分组后按组内名词覆盖篇数、词频和全局逆文档频率选代表词，用领域词典或关键词组合命名。从代表文章的 TextRank 候选句中按关键词匹配程度抽取最多两条不同摘录，每条最多 150 字，附来源。默认按篇数降序，可改升序或编号顺序。分组数是上限，可能有空组。
- **模型评估**：分类支持 CNews 测试集（5,976 篇，按类别轮流随机抽样）、全部内置新闻（1,200 篇）或在新闻管理勾选的内置新闻。后两者校验正文哈希并逐篇展示真实标签与预测结果。小样本 Macro-F1 取真实或预测中出现的类别的平均值。摘要使用原实验的 1,000 篇 CNewSum 参考摘要样本，无放回随机抽取。可调整位置权重及句数，比较 Lead-3 时统一取三句。用户自行导入的无标签新闻不参与评估。

右上角「动效」可切换鼠标跟随光效、插画视差、卡片倾斜、按钮波纹和页面转场。浏览器启用「减少动态效果」时自动关闭。刷新或恢复内置数据会清空工作区结果，建议提前导出。

网页采用 Vue 3、TypeScript、Element Plus、ECharts 和 FastAPI，资源全部本地加载。与 `app.py` 共用 `analysis_core.py`。词典情感估计按正负词命中次数之差，反转部分紧邻否定词的极性；不理解反讽和复杂语境，未命中或持平标为中性。样本没有可靠的发布日期，首页按正文篇幅统计，不将处理时间作为发布时间。

**从源码启动**：使用带有 Tk 的 Python 3.11 x64 创建虚拟环境。Git 克隆版先按下方说明安装实验依赖并复现分类和摘要实验，生成 `outputs/classifier.joblib`、`outputs/eval_classification.joblib` 和 `outputs/eval_summary.json`，再用 Node.js 22+ 构建网页。源码压缩包已包含这些资源及编译好的网页，可跳过实验和 npm 步骤：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
npm.cmd --prefix web ci
npm.cmd --prefix web run build
.\.venv\Scripts\python.exe webapp.py
```

若需制作便携包，在 Windows 上安装 uv，用 Python 3.11 x64 环境执行 `.\.venv\Scripts\python.exe scripts/portable.py`，首次制作需联网下载 Python 嵌入版和依赖。便携包包含已训练模型和原文，不带预分析结果。勿将运行环境提交至 Git。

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

启动时自动加载项目自带的 `data/demo/`，左侧列出 1,200 篇新闻，右侧可直接阅读原文。点击“开始分析”后自动切到“分析结果”，通过“新闻原文”标签回看同一篇文章。导出 JSON 包含原文及分析结果。点击“新闻目录”下拉菜单可切换到其他本地 TXT 目录。

“分析设置”可调聚类与话题数、摘要方法。Lead-3 取前三句，TextRank 按句子重要性选句，位置加权 TextRank 额外考虑导语位置（当前默认）。聚类编号和话题编号是模型标签，需查看对应关键词理解其含义。

跨电脑演示时请完整解压项目，保留 `data/demo/`、`experiments/summary.json` 和本地训练生成的 `outputs/classifier.joblib`。附带本次模型时使用 scikit-learn 1.9.1，无需下载原始训练集。

实体抽取调用 Jieba 词性标注，将 `nr`、`nrfg`、`nrt` 作为人物候选，`ns`、`nt` 分别作为地点和机构候选。其表现受分词词典影响，可能漏标或错标。

## 环境准备

课程附件首选高于 Python 3.12 的版本。建议使用 Python 3.13，先用 `python --version` 确认当前终端选中了预期的解释器，再在本目录执行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m tkinter
```

最后一条命令可打开 Tkinter 的测试窗口。Tkinter 由带有 Tcl/Tk 的 Python 安装提供。当前 Windows 离线包使用 Python 3.11.9，网页版运行依赖见 `requirements-web.txt`。

## 数据与输出约定

- `data/raw/` 放公开数据，`data/demo/` 放界面导入用的独立 UTF-8 文本。
- 修改 `data/demo/` 或其清单后，运行 `python scripts/validate_demo.py` 复核文件编号、编码、SHA-256、类别分布和重复情况。
- 网页导出到浏览器下载位置。`result_log.json` 顶层是数组，`result_log.jsonl` 每行一个对象。基础字段为 `TimeStamp`、`FileName`、`Title` 和 `Document`。其余字段按勾选项目生成，原文保留换行，无标题时留空。
- 摘要模块保留原文句子位置，供界面定位。提交前核对至少 500 条有效结果。
- 提交清单指定 `result_log.json`，附件详细说明另列 `.jsonl` 或 `.csv`。提交时以课程平台的最终要求为准。
