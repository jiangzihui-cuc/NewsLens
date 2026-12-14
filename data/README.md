# 数据准备

## CNews 新闻分类

数据是 THUCNews 的一个子集，包含新闻正文和分类标签。解压到 `data/raw/cnews/`，核对 `cnews.train.txt`、`cnews.val.txt`、`cnews.test.txt`。每行按首个制表符读取标签和正文。初版选择科技、财经、体育、教育、娱乐、时政六类，沿用发布划分，记录各集合清洗前后条数以及跨集合重复正文的处理规则。 [CNews 下载说明](https://github.com/gaussic/text-classification-cnn-rnn#数据集) · [THUCTC 项目](https://github.com/thunlp/THUCTC)

## CNewSum 新闻摘要

数据包含新闻正文和人工参考摘要。解压到 `data/raw/cnewsum/` 后，先查验正文、参考摘要字段和验证、测试划分。用验证集选参数，测试时固定抽取一批样本，起始规模可取 1,000 篇，并保存样本 ID 与随机种子。各方法统一使用同一批正文和参考摘要。 [CNewSum 发布与下载页](https://dqwang122.github.io/projects/CNewSum/)

## 目录导入样本

已把 CNews 测试集中的 600 篇真实新闻拆为独立的 UTF-8 文本，位于 `data/demo/`。科技、财经、体育、教育、娱乐和时政各 100 篇。抽样前排除含乱码替换符或空字符的记录，去掉忽略空白后正文完全重复的记录，只保留至少含 150 个汉字和 3 个句末标点（。！？）的文稿。按上述类别顺序分别使用同一个随机数生成器抽样，随后打乱全部 600 篇，随机种子为 `20261213`。

文件从 `news_0001.txt` 编号至 `news_0600.txt`。正文保留语料原有文字，去掉行首的类别字段和正文两端的空白。旁边的 [demo_manifest.csv](demo_manifest.csv) 记录源类别、划分、原始文件中的行号（从 1 开始）和各 TXT 文件的 SHA-256。批量导入时选择 `data/demo/`。

[下载所用的 CNews 测试集镜像](https://huggingface.co/datasets/spiritx2023/ThuCnews/blob/main/cnews.test.txt)。下载文件的 SHA-256 已核对为 `50eca8f454908c842da883d34e5953df6203685dffe1f3fbfad1d22687d2aad3`。
