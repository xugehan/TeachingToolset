#!/usr/bin/env bash
# 在 Mac 上打出 Windows 老师用的压缩包。解压后双击即可，不用安装 Python 或 Node。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CACHE="$ROOT/dist/cache"
BUNDLE="$ROOT/dist/教学工具集-Windows"
SITE="$BUNDLE/python/Lib/site-packages"
ZIP="$ROOT/dist/教学工具集-Windows.zip"
VENV="$ROOT/.venv/bin/python"
mkdir -p "$CACHE"

if [[ ! -f "$CACHE/python-embed/python.exe" ]]; then
  echo "下载 Windows 版 Python…"
  PY_ZIP=""
  for url in \
    "https://repo.huaweicloud.com/python/3.11.9/python-3.11.9-embed-amd64.zip" \
    "https://mirrors.huaweicloud.com/python/3.11.9/python-3.11.9-embed-amd64.zip" \
    "https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
  do
    if curl -4 -fL --retry 3 --retry-all-errors --retry-delay 2 --max-time 180 -o "$CACHE/python-embed.zip" "$url"; then
      PY_ZIP="$CACHE/python-embed.zip"
      break
    fi
  done
  if [[ -z "$PY_ZIP" ]]; then
    echo "没有下载到 Windows 版 Python。"
    exit 1
  fi
  rm -rf "$CACHE/python-embed"
  mkdir -p "$CACHE/python-embed"
  unzip -q "$PY_ZIP" -d "$CACHE/python-embed"
fi

if [[ ! -f "$CACHE/node-win/node.exe" ]]; then
  echo "下载 Windows 版 Node.js…"
  if ! curl -4 -fL --retry 3 --retry-delay 2 --max-time 180 -o "$CACHE/node-win.zip" \
    "https://cdn.npmmirror.com/binaries/node/v22.24.0/node-v22.24.0-win-x64.zip"; then
    curl -4 -fL --retry 3 --retry-delay 2 --max-time 180 -o "$CACHE/node-win.zip" \
      "https://nodejs.org/dist/v22.24.0/node-v22.24.0-win-x64.zip"
  fi
  rm -rf "$CACHE/node-win"
  mkdir -p "$CACHE/node-win"
  unzip -q "$CACHE/node-win.zip" -d "$CACHE/node-win-extract"
  extracted="$(find "$CACHE/node-win-extract" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
  mv "$extracted" "$CACHE/node-win"
  rm -rf "$CACHE/node-win-extract"
fi

echo "整理程序…"
rm -rf "$BUNDLE"
mkdir -p "$BUNDLE/app" "$BUNDLE/python" "$BUNDLE/node" "$SITE"
cp -R "$CACHE/python-embed/." "$BUNDLE/python/"
cp -R "$CACHE/node-win/." "$BUNDLE/node/"

"$VENV" - << 'PY'
from importlib.metadata import version
names = [
    "streamlit",
    "pandas",
    "pymupdf",
    "pillow",
    "python-docx",
    "openpyxl",
    "reportlab",
    "streamlit-cropper",
]
print(" ".join(f"{name}=={version(name)}" for name in names))
PY
REQ="$("$VENV" - << 'PY'
from importlib.metadata import version
names = ["streamlit", "pandas", "pymupdf", "pillow", "python-docx", "openpyxl", "reportlab", "streamlit-cropper"]
print(" ".join(f"{name}=={version(name)}" for name in names))
PY
)"
echo "安装 Windows 组件：$REQ"
"$VENV" -m pip install \
  --platform win_amd64 \
  --python-version 3.11 \
  --implementation cp \
  --only-binary=:all: \
  --target "$SITE" \
  $REQ

PTH="$(find "$BUNDLE/python" -maxdepth 1 -name 'python*._pth' | head -n 1)"
cat > "$PTH" << 'EOF'
python311.zip
.
Lib\site-packages
import site
EOF

rsync -a \
  --exclude '.git/' \
  --exclude '.venv/' \
  --exclude 'dist/' \
  --exclude 'data/' \
  --exclude 'logs/' \
  --exclude '__pycache__/' \
  --exclude '*.pyc' \
  --exclude 'packaging/' \
  --exclude 'node_modules/' \
  --exclude 'exam-paper/node_modules/' \
  --exclude 'exam-paper/tmp/' \
  --exclude 'exam-paper/data/' \
  --exclude 'pages/4_*' \
  --exclude 'pages/5_*' \
  --exclude 'pages/7_*' \
  --exclude 'src/english_toolkit/parent_meeting.py' \
  --exclude 'scripts/build_parent_meeting_scores.py' \
  --exclude 'tests/test_parent_meeting.py' \
  --exclude '每周听写重默.md' \
  --exclude '大默写分析.md' \
  --exclude '周练成绩分析.md' \
  --exclude 'skills/' \
  --exclude '.cursor/' \
  --exclude '.claude/' \
  --exclude '.agents/' \
  --exclude '.DS_Store' \
  "$ROOT/" "$BUNDLE/app/"
mkdir -p "$BUNDLE/app/exam-paper"
rsync -a "$ROOT/exam-paper/node_modules/" "$BUNDLE/app/exam-paper/node_modules/"
cp "$ROOT/packaging/windows/start.ps1" "$BUNDLE/start.ps1"

python3 - << PY
from pathlib import Path
bat = r"""@echo off
cd /d "%~dp0"
title 请勿关闭-教学工具集
echo 正在打开教学工具集，请稍等。
echo 第一次可能要等半分钟。不要关这个窗口。
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
"""
Path(r"$BUNDLE/双击打开教学工具集.bat").write_bytes(bat.replace("\n", "\r\n").encode("gbk"))
note = """教学工具集（Windows）

1. 把压缩包解压到桌面。不要在压缩包里面直接双击。
2. 双击「双击打开教学工具集.bat」。
3. 等一会儿，会弹出工具窗口。黑色窗口不要关。
4. 用完后，点黑色窗口，按回车键，工具就停了。

不用安装 Python 或 Node，也不用自己输入网址。
左边可以选择：默写纸、成绩小分条、试卷、英文报。

如果电脑问是否允许访问网络，选允许。工具只在这台电脑上打开。
"""
Path(r"$BUNDLE/先看这里.txt").write_text(note, encoding="utf-8-sig", newline="\r\n")
PY

"$VENV" - << PY
from pathlib import Path
root = Path(r"$BUNDLE")
exe = root / "python" / "python.exe"
data = exe.read_bytes()
pe = int.from_bytes(data[0x3C:0x40], "little")
machine = int.from_bytes(data[pe + 4:pe + 6], "little")
if machine != 0x8664:
    raise SystemExit(f"python.exe 不是 64 位 Windows 程序：{machine:#x}")
pyds = list((root / "python" / "Lib" / "site-packages").rglob("*.pyd"))
if not pyds:
    raise SystemExit("没有装上 Windows 版的 Python 组件")
sample = pyds[0].read_bytes()
pe = int.from_bytes(sample[0x3C:0x40], "little")
machine = int.from_bytes(sample[pe + 4:pe + 6], "little")
if machine != 0x8664:
    raise SystemExit(f"{pyds[0].name} 不是 Windows 组件")
for banned in ("pages/4_", "pages/5_", "pages/7_", "parent_meeting.py"):
    hits = [p for p in (root / "app").rglob("*") if banned in p.name or banned in str(p)]
    if hits:
        raise SystemExit(f"不该放进压缩包：{hits[0]}")
if not (root / "app" / "exam-paper" / "node_modules" / "docx").is_dir():
    raise SystemExit("缺少试卷组件")
print(f"windows-check-ok pyd={len(pyds)}")
PY

python3 - << PY
import os
import zipfile
from pathlib import Path
bundle = Path(r"$BUNDLE")
zip_path = Path(r"$ZIP")
if zip_path.exists():
    zip_path.unlink()
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for path in bundle.rglob("*"):
        if not path.is_file():
            continue
        rel = Path("教学工具集-Windows") / path.relative_to(bundle)
        info = zipfile.ZipInfo(rel.as_posix())
        info.flag_bits |= 0x800
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, path.read_bytes())
print(zip_path, zip_path.stat().st_size)
PY

echo "完成：$ZIP"
du -sh "$BUNDLE" "$ZIP"
