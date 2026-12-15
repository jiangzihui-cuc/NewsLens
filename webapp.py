"""Loopback-only NewsLens server. No remote assets or external APIs."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import socket
import threading
import webbrowser

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import joblib
import jieba
from pydantic import BaseModel, Field
import uvicorn

from analysis_core import analyze, DEFAULT_TASKS
from evaluation import Evaluation, evaluate
from news_analyzer import SUMMARY_METHODS

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "outputs/classifier.joblib"
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
analysis_lock = threading.Lock()
progress = {}


def report(name):
    return json.loads((ROOT / f"experiments/{name}.json").read_text(encoding="utf-8"))


summary = report("summary")


@app.middleware("http")
async def local_only(request: Request, call_next):
    host = request.headers.get("host", "")
    origin = request.headers.get("origin")
    if host.split(":")[0] not in ("127.0.0.1", "localhost") or (origin and origin != f"http://{host}"):
        return JSONResponse({"detail": "仅限本地访问"}, 403)
    if request.method == "POST" and request.headers.get("content-type", "").split(";")[0] != "application/json":
        return JSONResponse({"detail": "请发送 JSON"}, 415)
    return await call_next(request)


@lru_cache
def classifier():
    return joblib.load(MODEL) if MODEL.is_file() else None


class Article(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    text: str = Field(max_length=50000)


class Batch(BaseModel):
    articles: list[Article] = Field(min_length=1, max_length=1200)
    method: str = summary["selected"]
    count: int = Field(default=6, ge=2, le=20)
    tasks: set[str] = Field(default=DEFAULT_TASKS | {"Sentiment", "Tokens"}, min_length=1)
    job: str = Field(default="", max_length=64)


def run(articles, method, count, tasks, update=None):
    with analysis_lock:
        model = classifier() if "Category" in tasks else None
        rows, notices = analyze(articles, model, method, summary["weight"], count, tasks, update)
        if "Tokens" in tasks:
            for row in rows:
                row["Tokens"] = [s for s in jieba.cut(row["Document"]) if s.strip()]
        return {"rows": rows, "notices": notices}


@app.post("/api/analyze")
def analyze_batch(batch: Batch):
    if batch.method not in SUMMARY_METHODS:
        raise HTTPException(400, "未知摘要方法")
    articles = [(a.name, a.text) for a in batch.articles if a.text.strip()]
    if not articles or sum(len(text) for _, text in articles) > 3_000_000:
        raise HTTPException(400, "请提供有效正文，合计不超过 300 万字符。")
    if batch.tasks - DEFAULT_TASKS - {"Sentiment", "Tokens", "Related"}:
        raise HTTPException(400, "未知分析任务")
    if len(articles)<2 and batch.tasks <= {"Cluster", "Topic", "Related"}:
        raise HTTPException(400, "话题探索至少需要两篇新闻")
    def update(done, stage):
        if batch.job:
            progress[batch.job] = {"done": done, "stage": stage}
    try:
        return run(articles, batch.method, batch.count, batch.tasks, update)
    finally:
        progress.pop(batch.job, None)


@app.get("/api/progress/{job}")
def get_progress(job: str):
    return progress.get(job)


@app.get("/api/demo")
def demo():
    return [Article(name=p.name, text=p.read_text(encoding="utf-8-sig"))
            for p in sorted((ROOT / "data/demo").glob("*.txt"))]


@app.get("/api/models")
def models():
    return {"default": summary["selected"], "weight": summary["weight"],
            "demoSize": sum(1 for _ in (ROOT / "data/demo").glob("*.txt")),
            "methods": SUMMARY_METHODS, "available": MODEL.exists()}


@app.post("/api/evaluate")
def evaluate_models(options: Evaluation):
    with analysis_lock:
        return evaluate(options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", default=0, type=int)
    args = parser.parse_args()
    app.mount("/", StaticFiles(directory=ROOT / "web/dist", html=True), name="web")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", args.port))
        address = f"http://127.0.0.1:{sock.getsockname()[1]}"
        print("NewsLens:", address, flush=True)
        if not args.no_browser:
            threading.Timer(1, webbrowser.open, (address,)).start()
        uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[sock])
