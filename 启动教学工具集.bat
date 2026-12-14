@echo off
cd /d "%~dp0"
title 请勿关闭-教学工具集
echo 教学工具集
echo 第一次打开会多等几分钟。窗口里的字还在走，就说明正在准备，请不要关。
echo.

set "PY="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info>=(3,11) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; raise SystemExit(0 if sys.version_info>=(3,11) else 1)" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo 还没装好 Python，或版本太旧。需要 3.11 或更新的版本。
  echo 请打开 https://www.python.org/downloads/
  echo 安装时一定要勾选 Add python.exe to PATH，再点 Install Now。
  echo 装好后关掉这个窗口，再双击一次「启动教学工具集」。
  start https://www.python.org/downloads/
  echo.
  pause
  exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
  echo 还没装 Node.js。试卷生成器需要它。
  echo 请打开 https://nodejs.org/zh-cn/download
  echo 下载带 LTS 字样的安装包，一路下一步。
  echo 装好后关掉这个窗口，再双击一次「启动教学工具集」。
  start https://nodejs.org/zh-cn/download
  echo.
  pause
  exit /b 1
)

netstat -ano | findstr ":8501" | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
  echo 工具已经开着。浏览器里打开 http://127.0.0.1:8501
  echo 要重新启动的话，先关掉标题里写着「请勿关闭」的窗口，再双击一次。
  start http://127.0.0.1:8501
  echo.
  pause
  exit /b 0
)

if not exist .venv (
  echo 正在准备运行环境，第一次会稍等一会儿…
  %PY% -m venv .venv
  if errorlevel 1 (
    echo 运行环境没有准备好。请确认 Python 已安装，然后重新双击。
    pause
    exit /b 1
  )
)

call .venv\Scripts\activate.bat
python -c "import streamlit, english_toolkit" >nul 2>&1
if errorlevel 1 (
  echo 正在下载组件。请保持联网，不要关这个窗口。
  python -m pip install -U pip
  python -m pip install -e .
  if errorlevel 1 (
    echo 组件下载失败。请检查网络，关掉窗口后再双击一次。
    pause
    exit /b 1
  )
)

if not exist exam-paper\node_modules\docx (
  echo 正在准备试卷生成器，第一次会稍等一会儿…
  pushd exam-paper
  call npm install
  if errorlevel 1 (
    popd
    echo 试卷生成器准备失败。请检查网络，关掉窗口后再双击一次。
    pause
    exit /b 1
  )
  popd
)

echo.
echo 准备好了。浏览器如果没有自己打开，请在地址栏输入：
echo http://127.0.0.1:8501
echo 会再弹出一个标题为「请勿关闭-试卷」的窗口。两个窗口都不要关。
echo 用完后把这两个窗口都关掉，工具就停了。
echo.
start "请勿关闭-试卷" cmd /c "set HOST=127.0.0.1&& node exam-paper\server.js"
timeout /t 2 /nobreak >nul
start http://127.0.0.1:8501
python -m streamlit run 主页.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
echo.
echo 工具已停止。
pause
