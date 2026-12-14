# 双击 bat 后由这个脚本打开教学工具集。窗口是 Edge 或 Chrome 的应用模式，没有地址栏。
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$env:PYTHONNOUSERSITE = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = Join-Path $root "app\src"
$env:HOST = "127.0.0.1"
$env:PORT = "4173"
$env:EXAM_PORT = "4173"
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"

function Test-Port([int]$Port) {
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect("127.0.0.1", $Port)
        $client.Close()
        return $true
    } catch {
        return $false
    }
}

function Find-Browser {
    $candidates = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:LocalAppData\Google\Chrome\Application\chrome.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
    )
    foreach ($path in $candidates) {
        if ($path -and (Test-Path -LiteralPath $path)) {
            return $path
        }
    }
    return $null
}

function Open-ToolWindow([string]$Url) {
    $browser = Find-Browser
    if ($browser) {
        Start-Process -FilePath $browser -ArgumentList "--app=$Url", "--window-size=1280,840"
    } else {
        Start-Process $Url
    }
}

if (Test-Port 8501) {
    Write-Host "教学工具集已经开着。如果没看见窗口，看一下任务栏。"
    Open-ToolWindow "http://127.0.0.1:8501"
    Read-Host "按回车键关闭这个提示"
    exit 0
}

$app = Join-Path $root "app"
$logDir = Join-Path $env:LOCALAPPDATA "教学工具集"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$nodeOut = Join-Path $logDir "node-out.log"
$nodeErr = Join-Path $logDir "node-err.log"
$pyOut = Join-Path $logDir "python-out.log"
$pyErr = Join-Path $logDir "python-err.log"
$pyLog = $pyErr

$node = Start-Process -FilePath (Join-Path $root "node\node.exe") `
    -ArgumentList "exam-paper\server.js" `
    -WorkingDirectory $app `
    -WindowStyle Hidden `
    -RedirectStandardOutput $nodeOut `
    -RedirectStandardError $nodeErr `
    -PassThru

$py = Start-Process -FilePath (Join-Path $root "python\python.exe") `
    -ArgumentList @(
        "-m", "streamlit", "run", "主页.py",
        "--server.address", "127.0.0.1",
        "--server.port", "8501",
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
        "--server.fileWatcherType", "none",
        "--global.developmentMode", "false"
    ) `
    -WorkingDirectory $app `
    -WindowStyle Hidden `
    -RedirectStandardOutput $pyOut `
    -RedirectStandardError $pyErr `
    -PassThru

$ready = $false
try {
    for ($i = 0; $i -lt 80; $i++) {
        if ($py.HasExited) { break }
        try {
            $response = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8501/_stcore/health" -TimeoutSec 2
            if ($response.StatusCode -lt 500) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $ready) {
        Write-Host "没有打开成功。请关掉这个窗口后再双击一次。"
        Write-Host "如果还是不行，把这个文件发给徐老师：$pyLog"
        Read-Host "按回车键关闭"
        exit 1
    }
    Open-ToolWindow "http://127.0.0.1:8501"
    Write-Host ""
    Write-Host "工具已经打开。这个黑色窗口不要关。"
    Write-Host "用完后点这个窗口，按回车键，工具就停了。"
    Read-Host "用完后按回车键"
} finally {
    foreach ($proc in @($py, $node)) {
        if ($proc -and -not $proc.HasExited) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
    }
}
