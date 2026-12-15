"""Tkinter desktop interface for batch Chinese news analysis."""

import json
from pathlib import Path
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import joblib
from analysis_core import analyze
from news_analyzer import SUMMARY_METHODS

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "outputs/classifier.joblib"
DEMO_DIR = ROOT / "data/demo"


class NewsLensApp:
    """Load a folder of UTF-8 news text and browse NLP analysis results."""

    def __init__(self, root):
        self.root = root
        self.root.title("闻析 · 中文新闻分析系统")
        self.root.geometry("1120x760")
        self.records = []
        self.files = []
        self.folder = tk.StringVar()
        self.topic_count = tk.IntVar(value=6)
        report = ROOT / "experiments/summary.json"
        config = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
        self.method = tk.StringVar(value=config.get("selected", "Lead-3"))
        self.weight = config.get("weight", 0.5)
        self._build_interface()
        self.load_folder(DEMO_DIR)

    def _build_interface(self):
        toolbar = ttk.Frame(self.root, padding=12)
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text="新闻目录").pack(side="left", padx=(0, 8))
        self.source = ttk.Menubutton(toolbar, textvariable=self.folder, width=30)
        menu = tk.Menu(self.source, tearoff=False)
        menu.add_command(label="内置新闻 · data/demo", command=lambda: self.load_folder(DEMO_DIR))
        menu.add_command(label="打开其他目录…", command=self.choose_folder)
        self.source.configure(menu=menu)
        self.source.pack(side="left")
        self.settings_button = ttk.Button(toolbar, text="分析设置", command=self.toggle_settings)
        self.settings_button.pack(side="left", padx=(12, 0))
        self.start_button = ttk.Button(toolbar, text="开始分析", command=self.start_analysis)
        self.start_button.pack(side="left", padx=8)
        self.export_button = ttk.Button(toolbar, text="导出 JSON", command=self.export_results)
        self.export_button.pack(side="left")

        self.settings = ttk.Frame(self.root, padding=(12, 0, 12, 10))
        ttk.Label(self.settings, text="摘要方法").pack(side="left")
        ttk.Combobox(self.settings, textvariable=self.method, values=SUMMARY_METHODS,
                     state="readonly", width=20).pack(side="left", padx=6)
        ttk.Label(self.settings, text="聚类与话题数").pack(side="left")
        ttk.Spinbox(self.settings, from_=2, to=20, textvariable=self.topic_count, width=5).pack(side="left", padx=6)
        self.status = tk.StringVar()
        self.status_label = ttk.Label(self.root, textvariable=self.status, padding=(12, 2))
        self.status_label.pack(fill="x")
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
        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True)
        self.details = self.add_page("分析结果")
        self.original = self.add_page("新闻原文")

    def add_page(self, title):
        page = ttk.Frame(self.tabs)
        self.tabs.add(page, text=title)
        text = ScrolledText(page, wrap="word", font=("Microsoft YaHei UI", 11),
                            padx=14, pady=12, spacing2=4, relief="flat", state="disabled")
        text.pack(fill="both", expand=True)
        return text

    @staticmethod
    def set_text(widget, value):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.yview_moveto(0)
        widget.configure(state="disabled")

    def toggle_settings(self):
        if self.settings.winfo_manager():
            self.settings.pack_forget()
        else:
            self.settings.pack(fill="x", before=self.status_label)

    def load_folder(self, folder):
        self.files = sorted(p for p in folder.glob("*.txt") if p.is_file())
        self.folder.set("内置新闻 · data/demo" if folder == DEMO_DIR else folder.name or str(folder))
        self.preview_files()

    def preview_files(self):
        self.listbox.delete(0, "end")
        self.records = []
        self.export_button.state(["disabled"])
        self.set_text(self.details, "点击「开始分析」生成分析结果。")
        self.set_text(self.original, "")
        self.tabs.select(1)
        if not self.files:
            self.start_button.state(["disabled"])
            self.status.set("没有找到 TXT 新闻。请从新闻目录菜单打开其他目录，或检查项目中的 data/demo。")
            return
        self.start_button.state(["!disabled"])
        self.listbox.insert("end", *(path.name for path in self.files))
        self.status.set(f"已载入 {len(self.files)} 篇新闻，可直接阅读原文或点击「开始分析」。")
        self.listbox.selection_set(0)
        self.show_record()

    def choose_folder(self):
        selected = filedialog.askdirectory(title="选择中文新闻文稿目录")
        if selected:
            self.load_folder(Path(selected))

    def start_analysis(self):
        files = self.files
        try:
            count = self.topic_count.get()
            if not 2 <= count <= 20:
                raise ValueError
        except (tk.TclError, ValueError):
            if not self.settings.winfo_manager():
                self.toggle_settings()
            return messagebox.showerror("参数错误", "话题数应为 2 至 20 的整数。")
        self._busy(True)
        self.status.set(f"正在分析 {len(files)} 篇新闻…")
        threading.Thread(target=self._run, args=(files, count, self.method.get()), daemon=True).start()

    def _busy(self, active):
        for widget in (self.start_button, self.source, self.settings_button, *self.settings.winfo_children()):
            widget.state(["disabled" if active else "!disabled"])
        self.export_button.state(["disabled" if active or not self.records else "!disabled"])

    def _run(self, files, count, method):
        try:
            results = self._analyze_files(files, count, method)
            self.root.after(0, self._show_results, *results)
        except Exception as error:
            self.root.after(0, self.status.set, f"分析失败：{error}")
        finally:
            self.root.after(0, self._busy, False)

    def _analyze_files(self, files, count, method):
        articles, failures = [], []
        classifier = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None
        for path in files:
            try:
                text = path.read_text(encoding="utf-8").strip()
                if not text:
                    failures.append(path.name)
                    continue
                articles.append((path.name, text))
            except (OSError, UnicodeError):
                failures.append(path.name)
        records, notices = analyze(articles, classifier, method, self.weight, count)
        return records, failures, notices

    def _show_results(self, records, failures, notices):
        if not records:
            self.preview_files()
            self.status.set("没有可分析的新闻，请检查文件是否为空或使用 UTF-8 编码。")
            return
        selected = self.listbox.curselection()
        filename = None
        if selected:
            i = selected[0]
            filename = self.records[i]["FileName"] if self.records else self.files[i].name
        self.records = records
        self.listbox.delete(0, "end")
        for row in records:
            topic = row.get("Topic", {}).get("id", "-")
            self.listbox.insert("end", f"{row['FileName']} · {row['Category'] or '未分类'} · 话题 {topic}")
        failed_text = f"，跳过 {len(failures)} 篇无法读取或空文稿" if failures else ""
        self.status.set("；".join([f"完成 {len(records)} 篇新闻分析{failed_text}", *notices]))
        index = next((i for i, row in enumerate(records) if row["FileName"] == filename), 0)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self.tabs.select(0)
        self.show_record()

    def show_record(self, _event=None):
        selected = self.listbox.curselection()
        if not selected:
            return
        if not self.records:
            try:
                text = self.files[selected[0]].read_text(encoding="utf-8").strip()
            except (OSError, UnicodeError):
                text = "文件无法读取，请检查路径和 UTF-8 编码。"
            self.set_text(self.original, text or "此文件为空。")
            return
        row = self.records[selected[0]]
        self.set_text(self.original, row["Document"])
        lines = [f"文件：{row['FileName']}", f"分类：{row['Category'] or '未分类'}",
                 f"关键词：{'、'.join(row['Keywords']) or '暂无'}",
                 f"\n摘要（{row['SummaryMethod']}）", row["Summary"]]
        for key, title in (("Cluster", "聚类"), ("Topic", "话题")):
            group = row.get(key)
            if group:
                lines.append(f"\n{title} {group['id']}：{'、'.join(group['keywords'])}")
        lines.append("\n实体候选")
        for kind in ("人物", "地点", "机构"):
            names = [f"{e['text']}（{e['count']}次）" for e in row["Entities"] if e["type"] == kind]
            lines.append(f"{kind}：{'、'.join(names) or '暂无'}")
        self.set_text(self.details, "\n".join(lines))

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
