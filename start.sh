#!/usr/bin/env bash
# 双击「启动教学工具集.command」时会运行这个文件。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

say() { printf '%s\n' "$*"; }

pause_if_clicked() {
  # 从访达双击打开时，窗口会在退出时立刻关掉，先停住让人看完提示。
  if [[ -t 0 ]]; then
    say ""
    say "看完后按回车键关掉这个窗口。"
    read -r _ || true
  fi
}

say "教学工具集"
say "第一次打开会多等几分钟。窗口里的字还在走，就说明正在准备，请不要关。"
say ""

find_python() {
  local candidates=(
    python3
    /usr/local/bin/python3
    /opt/homebrew/bin/python3
    /Library/Frameworks/Python.framework/Versions/3.13/bin/python3
    /Library/Frameworks/Python.framework/Versions/3.12/bin/python3
    /Library/Frameworks/Python.framework/Versions/3.11/bin/python3
  )
  local candidate
  for candidate in "${candidates[@]}"; do
    if { command -v "$candidate" >/dev/null 2>&1 || [[ -x "$candidate" ]]; } \
      && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
      command -v "$candidate" 2>/dev/null || printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! PY="$(find_python)"; then
  say "还没装好 Python，或版本太旧。需要 3.11 或更新的版本。"
  say "请打开下面这个网页，下载 macOS 安装包，安装时一直点「继续」："
  say "https://www.python.org/downloads/"
  open "https://www.python.org/downloads/" >/dev/null 2>&1 || true
  say "装好后关掉这个窗口，再双击一次「启动教学工具集」。"
  pause_if_clicked
  exit 1
fi

NODE=""
for candidate in \
  "$(command -v node 2>/dev/null || true)" \
  /usr/local/bin/node \
  /opt/homebrew/bin/node
do
  if [[ -n "$candidate" && -x "$candidate" ]]; then
    NODE="$candidate"
    break
  fi
done
if [[ -z "$NODE" ]]; then
  say "还没装 Node.js。试卷生成器需要它。"
  say "请打开下面这个网页，下载带 LTS 字样的 macOS 安装包，一路下一步："
  say "https://nodejs.org/zh-cn/download"
  open "https://nodejs.org/zh-cn/download" >/dev/null 2>&1 || true
  say "装好后关掉这个窗口，再双击一次「启动教学工具集」。"
  pause_if_clicked
  exit 1
fi
NPM="$(dirname "$NODE")/npm"
if [[ ! -x "$NPM" ]]; then
  NPM="$(command -v npm 2>/dev/null || true)"
fi
if [[ -z "$NPM" || ! -x "$NPM" ]]; then
  say "找到了 Node.js，但没有一起带上 npm。请到 nodejs.org 重新安装带 LTS 字样的版本。"
  pause_if_clicked
  exit 1
fi

if [[ ! -d .venv ]]; then
  say "正在准备运行环境，第一次会稍等一会儿…"
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
if ! python -c "import streamlit, english_toolkit" >/dev/null 2>&1; then
  say "正在下载组件。请保持联网，不要关这个窗口。"
  python -m pip install -U pip
  python -m pip install -e . || {
    say "组件下载失败。请检查网络，关掉窗口后再双击一次。"
    pause_if_clicked
    exit 1
  }
fi

if [[ ! -d exam-paper/node_modules/docx ]]; then
  say "正在准备试卷生成器，第一次会稍等一会儿…"
  (cd exam-paper && "$NPM" install) || {
    say "试卷生成器准备失败。请检查网络，关掉窗口后再双击一次。"
    pause_if_clicked
    exit 1
  }
fi

for port in 8501 4173; do
  pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "$pids" ]]; then
    kill $pids 2>/dev/null || true
  fi
done
sleep 0.4

HOST=127.0.0.1 "$NODE" exam-paper/server.js &
EXAM_PID=$!
cleanup() {
  kill "$EXAM_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

sleep 0.4
say ""
say "准备好了。浏览器如果没有自己打开，请在地址栏输入："
say "http://127.0.0.1:8501"
say "这个窗口不要关。用完后关掉它，工具就停了。"
say ""
(sleep 2 && open "http://127.0.0.1:8501") >/dev/null 2>&1 &

if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -i -s streamlit run 主页.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
else
  streamlit run 主页.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
fi
