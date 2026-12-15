"""Build an offline Windows x64 web demo outside the repository."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlretrieve
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "3.11.9"
SHA256 = "009d6bf7e3b2ddca3d784fa09f90fe54336d5b60f0e0f305c37f400bf83cfd3b"


def runtime(dest, archive):
    if not archive.exists():
        urlretrieve(f"https://www.python.org/ftp/python/{VERSION}/python-{VERSION}-embed-amd64.zip", archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected Python archive checksum")
    with ZipFile(archive) as z:
        z.extractall(dest)
    (dest / "python311._pth").write_text("python311.zip\n.\n..\npackages\nimport site\n", encoding="ascii")


def sync_runtime(dest):
    requirements = ROOT / "requirements-web.txt"
    marker = dest / "requirements.sha256"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    if (dest / "packages").is_dir() and marker.exists() and marker.read_text() == digest:
        return
    subprocess.run(["uv", "pip", "install", "--python", sys.executable,
                    "--target", str(dest / "packages"), "-r", str(requirements)], check=True)
    marker.write_text(digest, encoding="ascii")


def bundle(folder):
    (folder / "outputs/web_demo.json").unlink(missing_ok=True)
    for asset in (folder / "web/dist/assets").glob("index-*"):
        if not (ROOT / "web/dist/assets" / asset.name).exists():
            asset.unlink()
    for item in ("web/dist", "data/demo"):
        shutil.copytree(ROOT / item, folder / item, dirs_exist_ok=True)
    for item in ("analysis_core.py", "news_analyzer.py", "webapp.py", "requirements-web.txt",
                 "outputs/classifier.joblib", "outputs/eval_classification.joblib",
                 "outputs/eval_summary.json", "evaluation.py", "data/demo_manifest.csv",
                 "experiments/summary.json", "experiments/classification.json"):
        (folder / item).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / item, folder / item)
    (folder / "双击启动闻析.cmd").write_text(
        '@echo off\ncd /d "%~dp0"\ntitle NewsLens - Local Web\n'
        'echo Starting NewsLens... Keep this window open. Press Ctrl+C to stop.\n'
        '"runtime\\python.exe" -B -X utf8 webapp.py\nif errorlevel 1 pause\n', encoding="ascii")
    (folder / "使用说明.txt").write_text(
        "闻析 NewsLens | Windows 10/11 x64 离线网页版\n\n"
        "1. 完整解压到可写的本地文件夹，双击「双击启动闻析.cmd」。\n"
        "2. 保留命令行窗口。默认浏览器会自动打开；如果未打开，请复制窗口中的本地网址。\n"
        "3. 在「新闻管理」勾选文章，或在右侧设置篇数和分析项目。点击「开始分析」才会生成结果。\n"
        "4. 「话题探索」可单独运行分组。「模型评估」使用带标注的独立测试语料，请选择算法和篇数再点击运行。\n"
        "5. 自定义结果保存在当前页面内，请在刷新前导出 JSON。关闭命令行窗口可停止服务。\n"
        "不需安装 Python 或 Node.js，无需联网，勿单独移动启动文件。", encoding="utf-8-sig")
    target = folder.with_suffix(".zip")
    with ZipFile(target, "w", compression=8) as out:
        for file in folder.rglob("*"):
            if file.is_file() and "__pycache__" not in file.parts:
                out.write(file, file.relative_to(folder.parent))
    print(target, target.stat().st_size)


def source_bundle():
    """Include both UIs, only validated source/data paths and the current build."""
    target = ROOT.parent / "NewsLens-Web-Source.zip"
    files = [ROOT / name for name in ("README.md", "requirements.txt", "requirements-web.txt",
             "app.py", "analysis_core.py", "news_analyzer.py", "webapp.py",
             "outputs/classifier.joblib", "outputs/eval_classification.joblib",
             "outputs/eval_summary.json", "evaluation.py", "data/demo_manifest.csv", "data/README.md")]
    for pattern in ("web/*.json", "web/*.ts", "web/index.html", "web/src/*", "web/dist/**/*",
                    "scripts/*.py", "tests/*.py", "tests/*.md", "experiments/*.md", "experiments/*.json",
                    "data/demo/*.txt"):
        files.extend(ROOT.glob(pattern))
    with ZipFile(target, "w", compression=8) as out:
        for file in files:
            if file.is_file():
                out.write(file, Path("NewsLens") / file.relative_to(ROOT))
        out.writestr("NewsLens/START.txt",
                     "Python 3.11 x64 / Windows PowerShell\npython -m venv .venv\n"
                     ".\\.venv\\Scripts\\python.exe -m pip install -r requirements-web.txt\n\n"
                     "Local Web:\n.\\.venv\\Scripts\\python.exe webapp.py\n\n"
                     "Tkinter Desktop:\n.\\.venv\\Scripts\\python.exe app.py\n")
    print(target, target.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-only", action="store_true")
    parser.add_argument("--python-zip", type=Path, default=ROOT.parent / "python-embed.zip")
    args = parser.parse_args()
    folder = ROOT.parent / "NewsLens-Web-Windows"
    if not (folder / "runtime/python.exe").exists():
        runtime(folder / "runtime", args.python_zip)
    sync_runtime(folder / "runtime")
    if not args.runtime_only:
        bundle(folder)
        source_bundle()
