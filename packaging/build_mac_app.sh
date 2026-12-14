#!/usr/bin/env bash
# 把已经装好的组件打成「教学工具集.app」。
# 老师双击后直接出现窗口，不用另外安装 Python 或 Node，也不用自己输入网址。
# 这一版只适用于苹果芯片 Mac（M 系列）。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$(uname -m)" != "arm64" ]]; then
  echo "这个脚本只在苹果芯片 Mac 上打包。当前是 $(uname -m)。"
  exit 1
fi

CACHE="$ROOT/dist/cache"
STAGE="$ROOT/dist/colleague"
PYI_DIST="$ROOT/dist/pyi"
APP_INTERNAL="$PYI_DIST/TeachingToolset.app"
APP="$ROOT/dist/教学工具集.app"
VENV="$ROOT/.venv/bin/python"
mkdir -p "$CACHE"

if [[ ! -x "$CACHE/node/bin/node" ]]; then
  echo "下载 Node.js…"
  NODE_VER="$(curl -4 -fsSL --max-time 40 https://nodejs.org/dist/latest-v22.x/ | python3 -c '
import re, sys
found = sorted(set(re.findall(r"node-(v[\d.]+)-darwin-arm64\.tar\.gz", sys.stdin.read())))
if not found:
    raise SystemExit("没有找到 Node.js 安装包")
print(found[-1])
')"
  curl -4 -fL --retry 3 --retry-delay 2 -o "$CACHE/node.tar.gz" \
    "https://nodejs.org/dist/latest-v22.x/node-${NODE_VER}-darwin-arm64.tar.gz"
  rm -rf "$CACHE/node"
  mkdir -p "$CACHE/node"
  tar -xzf "$CACHE/node.tar.gz" -C "$CACHE/node" --strip-components=1
fi

echo "准备打包工具…"
"$VENV" -m pip install pyinstaller pywebview

echo "整理要放进应用的文件…"
rm -rf "$STAGE"
mkdir -p "$STAGE"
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
  "$ROOT/" "$STAGE/"
mkdir -p "$STAGE/exam-paper"
rsync -a "$ROOT/exam-paper/node_modules/" "$STAGE/exam-paper/node_modules/"

echo "开始打包，这一步会比较久…"
rm -rf "$PYI_DIST" "$ROOT/dist/pyi-build"
"$VENV" -m PyInstaller \
  --noconfirm \
  --windowed \
  --name TeachingToolset \
  --osx-bundle-identifier cn.xugehan.teachingtoolset \
  --distpath "$PYI_DIST" \
  --workpath "$ROOT/dist/pyi-build" \
  --specpath "$ROOT/dist" \
  --add-data "$STAGE:." \
  --collect-all streamlit \
  --collect-all altair \
  --collect-all streamlit_cropper \
  --collect-all reportlab \
  --collect-all pymupdf \
  --collect-all PIL \
  --collect-all docx \
  --collect-all webview \
  --hidden-import pandas \
  --hidden-import english_toolkit.ssp \
  --hidden-import english_toolkit.ssp_answers \
  --hidden-import english_toolkit.mkyice \
  --hidden-import english_toolkit.exam \
  --hidden-import english_toolkit.fonts \
  --hidden-import english_toolkit.grades \
  --exclude-module english_toolkit.parent_meeting \
  "$ROOT/packaging/desktop.py"

echo "放入试卷组件…"
mkdir -p "$APP_INTERNAL/Contents/Frameworks/node"
cp -R "$CACHE/node/." "$APP_INTERNAL/Contents/Frameworks/node/"

PLIST="$APP_INTERNAL/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleName 教学工具集" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName 教学工具集" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :LSMinimumSystemVersion 12.0" "$PLIST" || \
  /usr/libexec/PlistBuddy -c "Add :LSMinimumSystemVersion string 12.0" "$PLIST"

rm -rf "$APP"
mv "$APP_INTERNAL" "$APP"
codesign --force --deep --sign - "$APP"
echo "完成：$APP"
du -sh "$APP"
