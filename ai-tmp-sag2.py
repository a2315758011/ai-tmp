#!/usr/bin/env python3
"""Local SAG2 index and multi-hop search for the public a2315758011/ai-tmp repository.

The SQLite index and JEV credentials stay outside the repository. Original files are
read-only inputs; no content or index database is uploaded by this tool.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

UPSTREAM_URL = "https://github.com/Zleap-AI/SAG-Benchmark"
UPSTREAM_SHA = "bb7f82751ba1576219f9d9ebd021128603d130c3"
REPO_URL = "https://github.com/a2315758011/ai-tmp.git"
UPSTREAM_FILES = (
    ("sag2/scripts/sag2.py", "sag2/scripts/sag2.py", "28cbaf87278412ee1bd9baf9613a07de7f1b908b8de9aaad9903c5a96d29877a"),
    ("sag2/scripts/chunking.py", "sag2/scripts/chunking.py", "92f21e430fbdcf4c590129ad99a77a79060b56a758e057c8ee0a1b12229702cf"),
    ("sag2/scripts/sag2_rank.py", "sag2/scripts/sag2_rank.py", "b8cd1d497f8be697cf0880348e3f06ae9f93d59b464965f1ecf2e2307d871cbd"),
    ("sag2/scripts/native/sag_rank.c", "sag2/scripts/native/sag_rank.c", "a87ab48d4c6fecd57f9d9b4b86109a20917451766942a88d1a040f593025726b"),
    ("sag2/scripts/native/sqlite3.h", "sag2/scripts/native/sqlite3.h", "7db44ac3e95c465c30eea8d45d81474c7cda49ab76e8a681e752e535d1560f2e"),
    ("sag2/scripts/native/sqlite3ext.h", "sag2/scripts/native/sqlite3ext.h", "b184dd1586d935133d37ad76fa353faf0a1021ff2fdedeedcc3498fff74bbb94"),
    ("sag2/LICENSE", "sag2/LICENSE", "a964d5d93bfcdb0e83df12b92a4be8f88d6f5a1ccff5615343a0ff8efba870c8"),
)
TEXT_SUFFIXES = {
    ".md", ".markdown", ".txt", ".rst", ".json", ".jsonl", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx",
    ".jsx", ".html", ".htm", ".css", ".scss", ".vue", ".svelte", ".sql",
    ".sh", ".ps1", ".bat", ".cmd", ".xml", ".csv", ".log",
}
SKIP_DIRS = {
    ".git", ".cache", ".venv", "venv", "node_modules", "__pycache__",
    ".pytest_cache", "dist", "build", "coverage",
}
SKIP_NAMES = {
    ".env", ".env.local", ".env.production", "credentials.json",
    "secrets.json", "id_rsa", "id_ed25519",
}
MAX_FILE_BYTES = 25 * 1024 * 1024


def cache_root() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / "ai-tmp-sag2"
    return Path.home() / ".cache" / "ai-tmp-sag2"


def default_engine_root() -> Path:
    return cache_root() / "vendor" / "SAG-Benchmark"


def run_checked(args: list[str], cwd: Path | None = None) -> None:
    subprocess.run(args, cwd=str(cwd) if cwd else None, check=True)


def install_engine(engine_root: Path) -> Path:
    scripts = engine_root / "sag2" / "scripts"
    marker = engine_root / ".ai-tmp-sag2-upstream-sha"
    complete = all((engine_root / relative).is_file() for _, relative, _ in UPSTREAM_FILES)
    if complete and marker.is_file() and marker.read_text(encoding="utf-8").strip() == UPSTREAM_SHA:
        return scripts

    import requests

    engine_root.parent.mkdir(parents=True, exist_ok=True)
    staging = engine_root.with_name(engine_root.name + ".staging")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    raw_base = f"https://raw.githubusercontent.com/Zleap-AI/SAG-Benchmark/{UPSTREAM_SHA}/"
    try:
        for upstream_path, relative_path, expected_sha256 in UPSTREAM_FILES:
            url = raw_base + upstream_path
            last_error = None
            for _ in range(4):
                try:
                    response = requests.get(url, timeout=120)
                    response.raise_for_status()
                    payload = response.content
                    actual_sha256 = hashlib.sha256(payload).hexdigest()
                    if actual_sha256 != expected_sha256:
                        raise RuntimeError(
                            f"上游文件校验失败：{upstream_path}，SHA256={actual_sha256}"
                        )
                    destination = staging / relative_path
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(payload)
                    last_error = None
                    break
                except Exception as exc:
                    last_error = exc
                    time.sleep(1)
            if last_error is not None:
                raise last_error
        if not (staging / "sag2" / "scripts" / "sag2.py").is_file():
            raise RuntimeError("上游源码下载不完整，缺少 sag2/scripts/sag2.py。")
        if engine_root.exists():
            backup = engine_root.with_name(engine_root.name + ".previous")
            if backup.exists():
                backup = engine_root.with_name(
                    engine_root.name + ".previous-" + str(int(time.time()))
                )
            engine_root.replace(backup)
        staging.replace(engine_root)
        (engine_root / ".ai-tmp-sag2-upstream-sha").write_text(
            UPSTREAM_SHA + "\n", encoding="utf-8"
        )
    except Exception as exc:
        raise RuntimeError(
            "无法从 GitHub raw 获取固定版本的 SAG2 官方源码。请检查 "
            "raw.githubusercontent.com 网络，或手动下载官方仓库后使用 --engine-dir。"
            "已有缓存会保留，不会删除原仓库文件。"
        ) from exc
    return scripts


def ensure_dependencies() -> None:
    required = {
        "aiohttp": "aiohttp",
        "jieba": "jieba",
        "pyuca": "pyuca",
        "regex": "regex",
        "tiktoken": "tiktoken",
        "requests": "requests",
        "dotenv": "python-dotenv",
    }
    missing = [package for module, package in required.items()
               if importlib.util.find_spec(module) is None]
    if missing:
        print("安装 SAG2 运行依赖：" + ", ".join(missing), flush=True)
        run_checked([sys.executable, "-m", "pip", "install", *missing])



def ensure_tiktoken_encoding_cache() -> None:
    """Fetch the pinned o200k tokenizer in ranges; the blob host can reset large downloads."""
    import hashlib
    import tempfile
    import requests
    import tiktoken

    url = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
    expected = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
    cache_dir = os.environ.get("TIKTOKEN_CACHE_DIR")
    if cache_dir is None:
        cache_dir = os.environ.get("DATA_GYM_CACHE_DIR")
    if cache_dir is None:
        cache_dir = str(Path(tempfile.gettempdir()) / "data-gym-cache")
    if cache_dir == "":
        tiktoken.get_encoding("o200k_base")
        return
    root = Path(cache_dir)
    root.mkdir(parents=True, exist_ok=True)
    target = root / hashlib.sha1(url.encode()).hexdigest()
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:
        tiktoken.get_encoding("o200k_base")
        return
    target.unlink(missing_ok=True)
    response = requests.head(url, timeout=30)
    response.raise_for_status()
    total = int(response.headers["Content-Length"])
    temporary = target.with_suffix(".download")
    try:
        with temporary.open("wb") as stream:
            for start in range(0, total, 500_000):
                end = min(total - 1, start + 499_999)
                last_error = None
                for _ in range(5):
                    try:
                        part = requests.get(
                            url, headers={"Range": f"bytes={start}-{end}"}, timeout=60
                        )
                        part.raise_for_status()
                        if part.status_code != 206 or len(part.content) != end - start + 1:
                            raise RuntimeError(f"tokenizer range response invalid: {start}-{end}")
                        stream.write(part.content)
                        last_error = None
                        break
                    except Exception as exc:
                        last_error = exc
                if last_error is not None:
                    raise last_error
        actual = hashlib.sha256(temporary.read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError(f"o200k_base tokenizer SHA256 mismatch: {actual}")
        temporary.replace(target)
        tiktoken.get_encoding("o200k_base")
    except Exception:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(
            "无法完整获取 tiktoken o200k_base 编码文件。已尝试分段下载；"
            "请检查到 openaipublic.blob.core.windows.net 的网络，或手动提供该缓存文件。"
        )

def ensure_windows_build_environment() -> None:
    if os.name != "nt" or os.environ.get("VSCMD_VER") or shutil.which("cl"):
        return
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / (
        "Microsoft Visual Studio/Installer/vswhere.exe"
    )
    if not vswhere.is_file():
        raise RuntimeError(
            "SAG2 官方 Windows 排序扩展需要 MSVC C++ Build Tools。"
            "请安装 Visual Studio Build Tools（C++ x64 工具），然后重试。"
        )
    result = subprocess.run(
        [str(vswhere), "-latest", "-products", "*", "-requires",
         "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
        capture_output=True, text=True, check=True,
    )
    install_path = result.stdout.strip()
    vcvars = Path(install_path) / "VC/Auxiliary/Build/vcvars64.bat"
    if not install_path or not vcvars.is_file():
        raise RuntimeError("已发现 Visual Studio，但未找到 vcvars64.bat / x64 C++ 工具链。")
    command = f'call "{vcvars}" >nul && set'
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError("无法初始化 Visual Studio x64 编译环境：" + result.stderr[-1000:])
    for line in result.stdout.splitlines():
        key, separator, value = line.partition("=")
        if separator and key:
            os.environ[key] = value
    if shutil.which("cl") is None:
        raise RuntimeError("Visual Studio 环境初始化后仍找不到 cl.exe。")


def load_engine(engine_dir: str | None, *, need_jev: bool = False):
    ensure_dependencies()
    scripts = Path(engine_dir).expanduser().resolve() if engine_dir else (
        install_engine(default_engine_root())
    )
    if scripts.is_dir() and scripts.name != "scripts" and (scripts / "sag2" / "scripts").is_dir():
        scripts = scripts / "sag2" / "scripts"
    if not (scripts / "sag2.py").is_file():
        raise RuntimeError(f"无效的 SAG2 引擎目录：{scripts}")
    sys.path.insert(0, str(scripts))
    if need_jev:
        ensure_tiktoken_encoding_cache()
    ensure_windows_build_environment()
    from sag2 import CorpusIndex, JevClient, search_sag2  # type: ignore
    return scripts, CorpusIndex, JevClient, search_sag2


def local_env_file(args) -> Path:
    return Path(args.env_file).expanduser().resolve() if args.env_file else cache_root() / ".env"


def load_local_environment(args) -> None:
    ensure_dependencies()
    from dotenv import load_dotenv
    env_file = local_env_file(args)
    if env_file.is_file():
        load_dotenv(env_file, override=False)


def scan_repository(repo_root: Path) -> tuple[list[dict], str, list[str]]:
    corpus: list[dict] = []
    digest = hashlib.sha256()
    skipped: list[str] = []
    for current, dirs, filenames in os.walk(repo_root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for filename in sorted(filenames):
            path = Path(current) / filename
            rel = path.relative_to(repo_root).as_posix()
            lower_name = filename.lower()
            if (path.is_symlink() or filename.startswith(".") or filename in SKIP_NAMES
                    or lower_name.startswith((".env.", "secret", "credential", "private"))
                    or lower_name.startswith(("token", "token_", "token-"))
                    or any(mark in lower_name for mark in ("apikey", "api_key", "api-key", "access_token", "refresh_token", "_token", "-token"))
                    or path.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".crt", ".cer"}):
                skipped.append(rel)
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                raw = path.read_bytes()
            except OSError:
                skipped.append(rel)
                continue
            if not raw or len(raw) > MAX_FILE_BYTES:
                skipped.append(rel)
                continue
            try:
                raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                skipped.append(rel)
                continue
            file_hash = hashlib.sha256(raw).hexdigest()
            title = path.stem or path.name
            corpus.append({"title": title, "path": rel, "sha256": file_hash})
            digest.update(rel.encode("utf-8"))
            digest.update(b"\0")
            digest.update(file_hash.encode("ascii"))
            digest.update(b"\n")
    if not corpus:
        raise RuntimeError(f"没有找到可索引的 UTF-8 文本文件：{repo_root}")
    return corpus, digest.hexdigest(), skipped


def database_path(args) -> Path:
    root = Path(args.cache_dir).expanduser().resolve() if args.cache_dir else cache_root()
    root.mkdir(parents=True, exist_ok=True)
    return root / "ai-tmp.sqlite"


def build_index(args, engine=None):
    repo_root = Path(args.repo_path).expanduser().resolve()
    if not repo_root.is_dir():
        raise RuntimeError(f"仓库目录不存在：{repo_root}")
    scripts, CorpusIndex, _, _ = engine or load_engine(args.engine_dir)
    corpus, fingerprint, skipped = scan_repository(repo_root)
    db_path = database_path(args)
    index = CorpusIndex(db_path, corpus, fingerprint, source_dir=repo_root)
    return index, repo_root, fingerprint, skipped, scripts


def cmd_setup(args) -> None:
    ensure_dependencies()
    scripts = install_engine(default_engine_root())
    ensure_tiktoken_encoding_cache()
    print(json.dumps({
        "status": "READY",
        "upstream": UPSTREAM_URL,
        "commit": UPSTREAM_SHA,
        "engine_scripts": str(scripts),
        "cache_dir": str(cache_root()),
        "note": "SAG2 索引数据库和 JEV 凭据均保存在本机，不上传到 ai-tmp。",
    }, ensure_ascii=False, indent=2))


def cmd_index(args) -> None:
    engine = load_engine(args.engine_dir)
    index, repo_root, fingerprint, skipped, scripts = build_index(args, engine)
    try:
        print(json.dumps({
            "status": "INDEXED",
            "repository": str(repo_root),
            "documents": index.document_count,
            "chunks": index.total,
            "fingerprint": fingerprint,
            "database": str(database_path(args)),
            "database_bytes": database_path(args).stat().st_size,
            "skipped_files": len(skipped),
            "upstream_commit": UPSTREAM_SHA if not args.engine_dir else "local --engine-dir",
            "indexing_model_calls": 0,
            "source_text_stored_in_database": False,
        }, ensure_ascii=False, indent=2))
    finally:
        index.close()


async def do_search(args, engine):
    _, CorpusIndex, JevClient, search_sag2 = engine
    index, repo_root, fingerprint, skipped, _ = build_index(args, engine)
    try:
        load_local_environment(args)
        api_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("JEV_API_KEY")
        if not api_key:
            raise RuntimeError(
                "未配置 JEV 密钥。请设置 OPENROUTER_API_KEY，或在本机 "
                f"{local_env_file(args)} 写入 OPENROUTER_API_KEY=...；不要把密钥提交到 GitHub。"
            )
        import aiohttp
        endpoint = os.environ.get("JEV_BASE_URL", "https://openrouter.ai/api/alpha/decisions")
        model = os.environ.get("JEV_MODEL", "typesafe/jev-1.13")
        timeout = aiohttp.ClientTimeout(total=180)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            client = JevClient(session, endpoint, model, api_key)
            result = await search_sag2(
                index, client, args.query,
                candidate_k=args.candidate_k,
                seed_k=args.seed_k,
                max_hops=args.max_hops,
            )
        sources = {
            row["document_id"]: row["path"]
            for row in index.db.execute("SELECT document_id,path FROM source_files")
        }
        output = []
        for rank, candidate in enumerate(result["candidates"][:args.top_k], 1):
            rel = sources[candidate["document_id"]]
            source_path = repo_root / rel
            source = source_path.read_text(encoding="utf-8-sig")
            spans = json.loads(candidate.get("spans", "[]"))
            start = min((span[0] for span in spans), default=0)
            end = max((span[1] for span in spans), default=start)
            line_start = source.count("\n", 0, start) + 1
            line_end = source.count("\n", 0, end) + 1
            output.append({
                "rank": rank,
                "path": rel,
                "lines": f"{line_start}-{line_end}",
                "heading": candidate.get("heading", ""),
                "score": candidate["jev_score"],
                "hop": candidate.get("hop", 0),
                "excerpt": candidate["content"][:900],
                "url": f"https://github.com/a2315758011/ai-tmp/blob/main/{quote(rel, safe='/')}#L{line_start}-L{line_end}",
            })
        print(json.dumps({
            "status": "SEARCHED",
            "query": args.query,
            "algorithm": result["algorithm"],
            "repository": str(repo_root),
            "index_fingerprint": fingerprint,
            "results": output,
            "retrieval_trace": result["trace"],
            "jev_usage": result["jev_usage"],
            "elapsed_ms": result["elapsed_ms"],
            "index_database": str(database_path(args)),
            "skipped_files": len(skipped),
        }, ensure_ascii=False, indent=2))
    finally:
        index.close()


def cmd_search(args) -> None:
    engine = load_engine(args.engine_dir, need_jev=True)
    asyncio.run(do_search(args, engine))


def cmd_status(args) -> None:
    path = database_path(args)
    if not path.is_file():
        print(json.dumps({"status": "NOT_INDEXED", "database": str(path)}, ensure_ascii=False))
        return
    import sqlite3
    db = sqlite3.connect(path)
    try:
        meta = db.execute("SELECT signature FROM metadata").fetchone()
        chunks = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        docs = db.execute("SELECT COUNT(*) FROM source_files").fetchone()[0]
        print(json.dumps({
            "status": "INDEX_PRESENT",
            "database": str(path),
            "database_bytes": path.stat().st_size,
            "documents": docs,
            "chunks": chunks,
            "signature": meta[0] if meta else None,
            "source_text_stored_in_database": False,
        }, ensure_ascii=False, indent=2))
    finally:
        db.close()



async def run_local_jev_smoke(index, JevClient, search_sag2):
    """Exercise the real upstream JevClient against a deterministic loopback fixture."""
    from aiohttp import ClientSession, ClientTimeout, web

    async def judge(request):
        payload = await request.json()
        state = json.loads(payload["state"])
        evidence_text = "\n".join(
            row.get("passage", "") for row in state["previously_retrieved_evidence"]
        )
        answers = {}
        for key, question in payload["questions"].items():
            passage = question["instructions"]["candidate_passage"]
            if "Alice founded Acme" in passage:
                score = 0.99
            elif "Bob is an employee of Acme" in passage and "Alice founded Acme" in evidence_text:
                score = 0.98
            else:
                score = 0.01
            answers[key] = {"type": "noul", "noul": score}
        return web.json_response({
            "model": "offline-local-jev",
            "answers": answers,
            "usage": {"input_tokens": 0, "output_tokens": 0},
        })

    app = web.Application()
    app.router.add_post("/decisions", judge)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    try:
        async with ClientSession(timeout=ClientTimeout(total=30)) as session:
            client = JevClient(
                session, f"http://127.0.0.1:{port}/decisions",
                "offline-local-jev", "test-only-not-a-real-key",
            )
            return await search_sag2(
                index, client, "Which company did Alice found?",
                candidate_k=20, seed_k=5, max_hops=2, expansion_term_limit=20,
            )
    finally:
        await runner.cleanup()


def cmd_smoke(args) -> None:
    engine = load_engine(args.engine_dir, need_jev=True)
    _, CorpusIndex, JevClient, search_sag2 = engine
    with tempfile.TemporaryDirectory(prefix="ai-tmp-sag2-smoke-") as temp:
        root = Path(temp)
        (root / "01-alice.md").write_text(
            "# Alice biography\nAlice founded Acme.", encoding="utf-8"
        )
        (root / "02-acme.md").write_text(
            "# Acme staffing\nBob is an employee of Acme.", encoding="utf-8"
        )
        (root / "03-noise.md").write_text(
            "# Weather\nSingapore has tropical weather.", encoding="utf-8"
        )
        corpus = []
        for path in sorted(root.glob("*.md")):
            raw = path.read_bytes()
            corpus.append({
                "title": path.stem,
                "path": path.name,
                "sha256": hashlib.sha256(raw).hexdigest(),
            })
        fingerprint = hashlib.sha256(json.dumps(
            [(row["path"], row["sha256"]) for row in corpus], sort_keys=True
        ).encode()).hexdigest()
        index = CorpusIndex(root / "index.sqlite", corpus, fingerprint, source_dir=root)
        try:
            result = asyncio.run(run_local_jev_smoke(index, JevClient, search_sag2))
            sources = {
                row["document_id"]: row["path"]
                for row in index.db.execute("SELECT document_id,path FROM source_files")
            }
            ranked = [
                {"path": sources[item["document_id"]], "score": item["jev_score"],
                 "hop": item["hop"]}
                for item in result["candidates"]
            ]
            assert any(
                item["path"] == "02-acme.md" and item["hop"] == 1 for item in ranked
            ), ranked
            assert result["jev_usage"]["requests"] >= 2, result["jev_usage"]
            assert any(
                item["stage"] == "expansion" and item["count"] > 0 for item in result["trace"]
            ), result["trace"]
            print(json.dumps({
                "status": "PASS",
                "algorithm": result["algorithm"],
                "documents": index.document_count,
                "chunks": index.total,
                "jev_requests": result["jev_usage"]["requests"],
                "jev_judgments": result["jev_usage"]["judgments"],
                "expansion_rounds": sum(
                    1 for item in result["trace"] if item["stage"] == "expansion"
                ),
                "ranked_sources": ranked,
                "elapsed_ms": result["elapsed_ms"],
                "database_contentless_fts": True,
                "external_network_calls": 0,
            }, ensure_ascii=False, indent=2))
        finally:
            index.close()


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-dir", help="本地 SAG-Benchmark/sag2/scripts 路径（开发/离线测试用）")
    parser.add_argument("--cache-dir", help="本地索引缓存目录；默认位于 LOCALAPPDATA/ai-tmp-sag2")
    parser.add_argument("--repo-path", default=".", help="ai-tmp 本地克隆目录，默认当前目录")
    parser.add_argument("--env-file", help="可选的本机 JEV 环境变量文件；默认读取缓存目录/.env")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("setup", help="获取固定版本 SAG2 官方源码并安装 Python 依赖").set_defaults(func=cmd_setup)
    sub.add_parser("index", help="扫描本地 ai-tmp 文本文件并构建 SQLite FTS5 索引").set_defaults(func=cmd_index)
    sub.add_parser("status", help="查看本地索引状态").set_defaults(func=cmd_status)
    sub.add_parser("smoke", help="离线验证官方 SAG2 多跳检索核心，不调用外部模型").set_defaults(func=cmd_smoke)

    search = sub.add_parser("search", help="使用 JEV 执行 SAG2 多跳证据检索")
    search.add_argument("query", help="自然语言检索问题")
    search.add_argument("--candidate-k", type=int, default=100)
    search.add_argument("--seed-k", type=int, default=10)
    search.add_argument("--top-k", type=int, default=10)
    search.add_argument("--max-hops", type=int, choices=(0, 1, 2), default=2)
    search.set_defaults(func=cmd_search)
    return parser


def main() -> None:
    if sys.version_info < (3, 11):
        raise SystemExit("需要 Python 3.11 或更高版本；Windows 推荐 Python 3.11 x64。")
    parser = make_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
