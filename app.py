"""Tkinter desktop interface for batch Chinese news analysis."""

import json
from pathlib import Path
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from news_analyzer import cluster_news, discover_topics, extract_entities, extract_keywords, summarize_extractive


class NewsLensApp:
    """Load a folder of UTF-8 news text and browse NLP analysis results."""

    def __init__(self, root):
        self.root = root
        self.root.title("闻析 · 中文新闻分析系统")
        self.root.geometry("1120x760")
        self.records = []
        self.folder = tk.StringVar(value="")
        self.topic_count = tk.IntVar(value=6)
        self._build_interface()

    def _build_interface(self):
        toolbar = ttk.Frame(self.root, padding=12)
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="选择新闻目录", command=self.choose_folder).pack(side="left")
        ttk.Label(toolbar, textvariable=self.folder, width=60).pack(side="left", padx=10)
        ttk.Label(toolbar, text="话题数").pack(side="left")
        ttk.Spinbox(toolbar, from_=2, to=20, textvariable=self.topic_count, width=5).pack(side="left", padx=6)
        ttk.Button(toolbar, text="开始分析", command=self.start_analysis).pack(side="left", padx=8)
        ttk.Button(toolbar, text="导出 JSON", command=self.export_results).pack(side="left")

        self.status = tk.StringVar(value="选择包含 .txt 新闻文稿的文件夹开始分析")
        ttk.Label(self.root, textvariable=self.status, padding=(12, 2)).pack(fill="x")
        split = ttk.Panedwindow(self.root, orient="horizontal")
        split.pack(fill="both", expand=True, padx=12, pady=12)
        left = ttk.Frame(split)
        right = ttk.Frame(split)
        split.add(left, weight=1)
        split.add(right, weight=3)
        self.listbox = tk.Listbox(left, width=34, exportselection=False)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listbox.yview)
        scroll.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.bind("<<ListboxSelect>>", self.show_record)
        self.details = tk.Text(right, wrap="word", font=("Microsoft YaHei UI", 10))
        self.details.pack(fill="both", expand=True)

    def choose_folder(self):
        selected = filedialog.askdirectory(title="选择中文新闻文稿目录")
        if selected:
            self.folder.set(selected)

    def start_analysis(self):
        folder = Path(self.folder.get())
        files = sorted(folder.glob("*.txt")) if folder.is_dir() else []
        if not files:
            messagebox.showinfo("没有文稿", "请选择至少包含一篇 .txt 新闻的目录。")
            return
        self.status.set(f"正在分析 {len(files)} 篇新闻…")
        threading.Thread(target=self._analyze_files, args=(files,), daemon=True).start()

    def _analyze_files(self, files):
        records, failures = [], []
        for path in files:
            try:
                text = path.read_text(encoding="utf-8").strip()
                if not text:
                    failures.append(path.name)
                    continue
                records.append({"TimeStamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                                "FileName": path.name, "Title": "", "Document": text,
                                "Keywords": extract_keywords(text),
                                "Summary": summarize_extractive(text),
                                "Entities": extract_entities(text)})
            except (OSError, UnicodeError):
                failures.append(path.name)
        if len(records) >= 2:
            count = self.topic_count.get()
            try:
                cluster_labels, cluster_terms = cluster_news([row["Document"] for row in records], count)
                topic_labels, topic_terms = discover_topics([row["Document"] for row in records], count)
                for index, row in enumerate(records):
                    row["Cluster"] = {"id": cluster_labels[index], "keywords": cluster_terms[cluster_labels[index]]}
                    row["Topic"] = {"id": topic_labels[index], "keywords": topic_terms[topic_labels[index]]}
            except ValueError as error:
                self.root.after(0, lambda: messagebox.showerror("话题分析失败", str(error)))
        self.root.after(0, self._show_results, records, failures)

    def _show_results(self, records, failures):
        self.records = records
        self.listbox.delete(0, "end")
        for row in records:
            topic = row.get("Topic", {}).get("id", "-")
            self.listbox.insert("end", f"{row['FileName']}  ·  话题 {topic}")
        failed_text = f"，跳过 {len(failures)} 篇无法读取或空文稿" if failures else ""
        self.status.set(f"完成 {len(records)} 篇新闻分析{failed_text}")
        if records:
            self.listbox.selection_set(0)
            self.show_record()

    def show_record(self, _event=None):
        selected = self.listbox.curselection()
        if not selected:
            return
        row = self.records[selected[0]]
        self.details.delete("1.0", "end")
        self.details.insert("end", f"文件：{row['FileName']}\n")
        self.details.insert("end", f"关键词：{'、'.join(row['Keywords'])}\n")
        self.details.insert("end", f"摘要：{row['Summary']}\n")
        self.details.insert("end", f"聚类：{row.get('Cluster', {})}\n")
        self.details.insert("end", f"话题模型：{row.get('Topic', {})}\n")
        self.details.insert("end", f"实体候选：{row['Entities']}\n\n原文\n{row['Document']}")

    def export_results(self):
        if not self.records:
            messagebox.showinfo("暂无结果", "请先导入目录并完成分析。")
            return
        path = filedialog.asksaveasfilename(title="导出分析结果", defaultextension=".json",
                                            initialfile="result_log.json",
                                            filetypes=[("JSON 文件", "*.json")])
        if path:
            Path(path).write_text(json.dumps(self.records, ensure_ascii=False, indent=2), encoding="utf-8")
            self.status.set(f"结果已导出到 {path}")


def main():
    """Launch the desktop application."""
    root = tk.Tk()
    NewsLensApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
