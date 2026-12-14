# -*- coding: utf-8 -*-
"""双击后在自己的窗口里打开教学工具集。"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

def bundle_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


APP_ROOT = bundle_root()
PORT = int(os.environ.get("TOOLKIT_PORT", "8501"))
EXAM_PORT = int(os.environ.get("EXAM_PORT", "4173"))


def alert(message: str) -> None:
    safe = message.replace("\\", "\\\\").replace('"', '\\"')
    subprocess.run(
        ["osascript", "-e", f'display alert "教学工具集" message "{safe}" as warning'],
        check=False,
    )


def port_busy(port: int) -> bool:
    import socket

    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_http(url: str, timeout: float = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status < 500:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def stop(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except OSError:
        proc.terminate()


def find_node() -> Path | None:
    for path in (
        APP_ROOT / "node" / "bin" / "node",
        APP_ROOT.parent / "node" / "bin" / "node",
    ):
        if path.is_file():
            return path
    return None


def streamlit_command() -> list[str]:
    flags = [
        "run",
        "主页.py",
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(PORT),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--server.fileWatcherType",
        "none",
        "--global.developmentMode",
        "false",
    ]
    if getattr(sys, "frozen", False):
        return [sys.executable, "--run-streamlit"]
    return [sys.executable, "-m", "streamlit", *flags]


def run_streamlit_child() -> None:
    os.chdir(APP_ROOT)
    os.environ.setdefault("PYTHONNOUSERSITE", "1")
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    from streamlit.web import cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        "主页.py",
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(PORT),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--server.fileWatcherType",
        "none",
        "--global.developmentMode",
        "false",
    ]
    stcli.main()


def main() -> int:
    if port_busy(PORT) or port_busy(EXAM_PORT):
        alert("教学工具集已经开着。先关掉之前那个窗口，再打开一次。")
        return 1

    node = find_node()
    if node is None:
        alert("应用不完整，缺少试卷组件。请重新下载完整的压缩包，解压后再打开。")
        return 1

    log_dir = Path.home() / "Library" / "Logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = open(log_dir / "教学工具集.log", "a", encoding="utf-8")

    env = os.environ.copy()
    env.update(
        {
            "HOST": "127.0.0.1",
            "PORT": str(EXAM_PORT),
            "EXAM_PORT": str(EXAM_PORT),
            "TOOLKIT_PORT": str(PORT),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
        }
    )

    node_proc = subprocess.Popen(
        [str(node), "exam-paper/server.js"],
        cwd=APP_ROOT,
        env=env,
        stdout=log_file,
        stderr=log_file,
        start_new_session=True,
    )
    streamlit = subprocess.Popen(
        streamlit_command(),
        cwd=APP_ROOT,
        env=env,
        stdout=log_file,
        stderr=log_file,
        start_new_session=True,
    )

    try:
        ready = wait_http(f"http://127.0.0.1:{PORT}/_stcore/health")
        if not ready or streamlit.poll() is not None:
            alert("没有打开成功。请关掉后重新双击一次。")
            return 1
        import webview

        webview.create_window(
            "教学工具集",
            f"http://127.0.0.1:{PORT}",
            width=1280,
            height=840,
            min_size=(960, 640),
            text_select=True,
        )
        webview.start()
    finally:
        stop(streamlit)
        stop(node_proc)
        time.sleep(0.3)
        stop(streamlit)
        stop(node_proc)
        for proc in (streamlit, node_proc):
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    proc.kill()
        log_file.close()
    return 0


def self_check() -> int:
    import docx
    import pandas
    import pymupdf
    import reportlab
    import streamlit
    from PIL import Image
    import english_toolkit.exam
    import english_toolkit.mkyice
    import english_toolkit.ssp
    import english_toolkit.ssp_answers

    node = find_node()
    if node is None or not (APP_ROOT / "主页.py").is_file():
        print("self-check-missing-files")
        return 1
    if list(APP_ROOT.glob("pages/4_*")) or list(APP_ROOT.glob("pages/5_*")) or list(APP_ROOT.glob("pages/7_*")):
        print("self-check-private-page")
        return 1
    probe = subprocess.run(
        [str(node), "-e", "require('./exam-paper/node_modules/docx')"],
        cwd=APP_ROOT,
        check=False,
    )
    if probe.returncode != 0:
        print("self-check-docx")
        return 1
    print("self-check-ok", streamlit.__version__, pandas.__version__, pymupdf.__doc__ is not None, docx is not None, reportlab is not None, Image is not None, english_toolkit.ssp is not None)
    return 0


if __name__ == "__main__":
    if "--self-check" in sys.argv:
        raise SystemExit(self_check())
    if "--run-streamlit" in sys.argv:
        run_streamlit_child()
    else:
        try:
            raise SystemExit(main())
        except Exception as exc:
            alert(f"没有打开成功：{exc}")
            raise
