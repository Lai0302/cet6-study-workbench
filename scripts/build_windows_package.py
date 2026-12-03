#!/usr/bin/env python3
"""Build a self-contained, zero-setup, editable Windows portable ZIP for CET6-WordFlow."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent.parent
EXAM_SRC_DIR = Path(os.environ.get("CET6_EXAM_DIR") or (PROJECT_DIR / "exams_pdf"))
ICON_SRC_PNG = PROJECT_DIR / "work" / "icon_v2_preview.png"
DIST_DIR = PROJECT_DIR / "dist"
PACKAGE_NAME = "六级全能备考台-Windows版"
STAGE_DIR = DIST_DIR / "win_stage"
OUTPUT_ZIP = DIST_DIR / f"{PACKAGE_NAME}.zip"

EXAM_FILES = [
    "2025年12月六级三套真题带答案解析.pdf",
    "2025年6月六级三套真题带答案解析.pdf",
    "2024年12月六级三套真题带答案解析.pdf",
    "2024年6月六级三套真题带答案解析.pdf",
    "就这样过英语六级 自我评测卷.pdf",
    "就这样过英语六级 刷题冲刺卷.pdf",
    "就这样过英语六级 模拟预测卷.pdf",
    "就这样过英语六级 专项预测.pdf",
]

STORED_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".mp3", ".zip", ".ico", ".gif"}


def write_utf16le_bom(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    crlf = text.replace("\r\n", "\n").replace("\n", "\r\n")
    path.write_bytes(b"\xff\xfe" + crlf.encode("utf-16-le"))


def write_utf8_bom(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    crlf = text.replace("\r\n", "\n").replace("\n", "\r\n")
    path.write_bytes(b"\xef\xbb\xbf" + crlf.encode("utf-8"))


def write_utf8_crlf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    crlf = text.replace("\r\n", "\n").replace("\n", "\r\n")
    path.write_bytes(crlf.encode("utf-8"))


def build_ico(src_png: Path, dst_ico: Path) -> None:
    dst_ico.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src_png).convert("RGBA")
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(dst_ico, format="ICO", sizes=sizes)


def copy_tree_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc", "Thumbs.db"),
    )


def create_windows_scripts(stage: Path) -> None:
    tools_dir = stage / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)

    # 1. tools/launch.ps1 — smart silent server launcher + browser opener
    launch_ps1 = r'''$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms

$AppRoot = Split-Path -Parent $PSScriptRoot
$PyW = Join-Path $AppRoot "runtime\pythonw.exe"
$ServerPy = Join-Path $AppRoot "server.py"
$WorkDir = Join-Path $AppRoot "work"
$PortFile = Join-Path $WorkDir "server.port"
$LogFile = Join-Path $WorkDir "server.log"

if (-not (Test-Path $PyW)) {
    [System.Windows.Forms.MessageBox]::Show(
        "未找到内置运行环境 runtime\pythonw.exe。`r`n请确认已将压缩包完整解压后再运行（不要直接在压缩包预览界面内双击）。",
        "六级全能备考台 - 启动失败",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Error
    ) | Out-Null
    exit 1
}

if (-not (Test-Path $WorkDir)) {
    New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null
}

function Test-WordFlowHealth([int]$Port) {
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -TimeoutSec 1 -ErrorAction Stop
        return ($resp -and $resp.ok -eq $true -and $resp.app -eq "CET6-WordFlow")
    } catch {
        return $false
    }
}

function Test-PortInUse([int]$Port) {
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $iar = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        $connected = $iar.AsyncWaitHandle.WaitOne(180, $false)
        if ($connected) {
            try { $client.EndConnect($iar) } catch {}
            $client.Close()
            return $true
        }
        $client.Close()
        return $false
    } catch {
        return $false
    }
}

# Check previously saved port first, then default 8765
$PreferredPorts = @()
if (Test-Path $PortFile) {
    $saved = (Get-Content -Path $PortFile -Raw -ErrorAction SilentlyContinue).Trim()
    if ($saved -match '^\d+$') { $PreferredPorts += [int]$saved }
}
if ($PreferredPorts -notcontains 8765) { $PreferredPorts += 8765 }

foreach ($p in $PreferredPorts) {
    if (Test-WordFlowHealth $p) {
        Start-Process "http://127.0.0.1:$p/?v=9"
        exit 0
    }
}

# Pick first free port starting at 8765
$TargetPort = 8765
for ($p = 8765; $p -le 8795; $p++) {
    if (-not (Test-PortInUse $p)) {
        $TargetPort = $p
        break
    }
}

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

Set-Content -Path $PortFile -Value "$TargetPort" -Encoding ASCII
$argList = @("-X", "utf8", "`"$ServerPy`"", "--host", "0.0.0.0", "--port", "$TargetPort")
Start-Process -FilePath $PyW -ArgumentList $argList -WorkingDirectory $AppRoot -WindowStyle Hidden

$ready = $false
for ($i = 0; $i -lt 48; $i++) {
    Start-Sleep -Milliseconds 250
    if (Test-WordFlowHealth $TargetPort) {
        $ready = $true
        break
    }
}

if ($ready) {
    Start-Process "http://127.0.0.1:$TargetPort/?v=9"
    exit 0
}

[System.Windows.Forms.MessageBox]::Show(
    "本地服务未能按预期启动。`r`n`r`n可能原因：`r`n1. 杀毒软件拦截了 runtime\pythonw.exe（请添加信任）`r`n2. 压缩包未完全解压`r`n`r`n可双击目录中的「开发与调试启动.bat」查看详细提示，或检查日志：`r`n$LogFile",
    "六级全能备考台 - 启动异常",
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Warning
) | Out-Null
exit 1
'''
    write_utf8_bom(tools_dir / "launch.ps1", launch_ps1)

    # 2. tools/install_shortcut.ps1 — creates Desktop + Start Menu shortcuts with AppIcon.ico
    install_ps1 = r'''$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms

$AppRoot = Split-Path -Parent $PSScriptRoot
$LauncherVbs = Join-Path $AppRoot "2-直接启动六级全能备考台.vbs"
$IconPath = Join-Path $AppRoot "assets\AppIcon.ico"
$WScriptExe = Join-Path $env:WINDIR "System32\wscript.exe"

if (-not (Test-Path $LauncherVbs)) {
    [System.Windows.Forms.MessageBox]::Show(
        "未找到启动脚本，请确保已完整解压整个文件夹后再运行安装。",
        "六级全能备考台",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Error
    ) | Out-Null
    exit 1
}

$WshShell = New-Object -ComObject WScript.Shell
$DesktopDir = [Environment]::GetFolderPath("Desktop")
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "六级全能备考台"

$DesktopLnk = Join-Path $DesktopDir "六级全能备考台.lnk"
$sc = $WshShell.CreateShortcut($DesktopLnk)
$sc.TargetPath = $WScriptExe
$sc.Arguments = "`"$LauncherVbs`""
$sc.WorkingDirectory = $AppRoot
$sc.Description = "英语六级全能备考台 (CET6 WordFlow)"
if (Test-Path $IconPath) { $sc.IconLocation = "$IconPath,0" }
$sc.Save()

try {
    if (-not (Test-Path $StartMenuDir)) {
        New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
    }
    $MenuLnk = Join-Path $StartMenuDir "六级全能备考台.lnk"
    $sc2 = $WshShell.CreateShortcut($MenuLnk)
    $sc2.TargetPath = $WScriptExe
    $sc2.Arguments = "`"$LauncherVbs`""
    $sc2.WorkingDirectory = $AppRoot
    $sc2.Description = "英语六级全能备考台 (CET6 WordFlow)"
    if (Test-Path $IconPath) { $sc2.IconLocation = "$IconPath,0" }
    $sc2.Save()
} catch {
    # Non-fatal if Start Menu folder is restricted
}

$choice = [System.Windows.Forms.MessageBox]::Show(
    "安装完成！已在 Windows 桌面创建「六级全能备考台」软件图标。`r`n`r`n小贴士：`r`n- 请保留当前软件文件夹不要删除（学习记录保存在 data\user_progress.json）`r`n- 以后直接双击桌面图标即可开始学习`r`n`r`n是否现在立即打开「六级全能备考台」？",
    "六级全能备考台 - 安装成功",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Information
)

if ($choice -eq [System.Windows.Forms.DialogResult]::Yes) {
    $launchScript = Join-Path $PSScriptRoot "launch.ps1"
    Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", "`"$launchScript`"") -WindowStyle Hidden
}
'''
    write_utf8_bom(tools_dir / "install_shortcut.ps1", install_ps1)

    # 3. tools/stop.ps1 — cleanly stops ONLY this app's Python server process
    stop_ps1 = r'''$ErrorActionPreference = "SilentlyContinue"
Add-Type -AssemblyName System.Windows.Forms

$AppRoot = Split-Path -Parent $PSScriptRoot
$WorkDir = Join-Path $AppRoot "work"
$PidFile = Join-Path $WorkDir "server.pid"
$PortFile = Join-Path $WorkDir "server.port"

$stopped = $false

if (Test-Path $PidFile) {
    $pidText = (Get-Content -Path $PidFile -Raw).Trim()
    if ($pidText -match '^\d+$') {
        $procId = [int]$pidText
        $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
        if ($proc -and ($proc.ProcessName -like "python*")) {
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            $stopped = $true
        }
    }
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}

# Fallback: check if our app is still responding on saved/default port and stop by health PID
$PortsToCheck = @(8765)
if (Test-Path $PortFile) {
    $saved = (Get-Content -Path $PortFile -Raw).Trim()
    if ($saved -match '^\d+$' -and $PortsToCheck -notcontains [int]$saved) {
        $PortsToCheck = @([int]$saved) + $PortsToCheck
    }
}
foreach ($p in $PortsToCheck) {
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$p/api/health" -TimeoutSec 1 -ErrorAction Stop
        if ($resp -and $resp.app -eq "CET6-WordFlow" -and $resp.pid) {
            Stop-Process -Id ([int]$resp.pid) -Force -ErrorAction SilentlyContinue
            $stopped = $true
        }
    } catch {}
}

$msg = if ($stopped) {
    "六级全能备考台后台服务已安全停止。`r`n你的所有学习进度均已保存在 data\user_progress.json 中。"
} else {
    "当前没有正在运行的六级全能备考台后台服务。"
}

[System.Windows.Forms.MessageBox]::Show(
    $msg,
    "六级全能备考台",
    [System.Windows.Forms.MessageBoxButtons]::OK,
    [System.Windows.Forms.MessageBoxIcon]::Information
) | Out-Null
'''
    write_utf8_bom(tools_dir / "stop.ps1", stop_ps1)

    # 4. Root VBScript wrappers (UTF-16LE BOM -> zero black window + full Chinese path safety)
    vbs_template = '''Option Explicit
Dim fso, shell, appRoot, ps1, cmd
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
appRoot = fso.GetParentFolderName(WScript.ScriptFullName)
ps1 = appRoot & "\\tools\\{ps1_name}"
cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & ps1 & """"
shell.Run cmd, 0, False
'''
    write_utf16le_bom(stage / "1-安装到桌面快捷方式.vbs", vbs_template.format(ps1_name="install_shortcut.ps1"))
    write_utf16le_bom(stage / "2-直接启动六级全能备考台.vbs", vbs_template.format(ps1_name="launch.ps1"))
    write_utf16le_bom(stage / "3-停止后台服务.vbs", vbs_template.format(ps1_name="stop.ps1"))

    # 5. Developer / Debug launcher (.bat with UTF-8 console)
    dev_bat = r'''@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

echo ========================================================
echo   英语六级全能备考台 (CET6 WordFlow) - 调试与二次开发模式
echo ========================================================
echo.
echo [提示] 正在启动本地服务：http://127.0.0.1:8765
echo [提示] 修改 public\ 下的 HTML/CSS/JS 后，在浏览器按 Ctrl+F5 即可生效；
echo [提示] 修改 server.py 后，关闭本窗口重新打开即可生效。
echo [提示] 按 Ctrl+C 或直接关闭此窗口即可停止服务。
echo.

start /b powershell -NoProfile -Command "for($i=0;$i -lt 30;$i++){try{$r=Invoke-RestMethod http://127.0.0.1:8765/api/health -TimeoutSec 1;if($r.ok){Start-Process 'http://127.0.0.1:8765/?v=9';break}}catch{Start-Sleep -Milliseconds 300}}"
"%~dp0runtime\python.exe" -X utf8 "%~dp0server.py" --host 0.0.0.0 --port 8765
echo.
echo 服务已退出。
pause
'''
    write_utf8_crlf(stage / "开发与调试启动.bat", dev_bat)

    # 6. User & Customization Guide (UTF-8 BOM so Windows Notepad reads Chinese cleanly)
    readme_txt = '''================================================================
      英语六级全能备考台 (CET6 WordFlow · Windows 免安装版)
================================================================

【一、30 秒快速安装与使用】
1. 请务必先把整个压缩包「全部解压」到一个长期保留的文件夹（例如 D:\\六级全能备考台），
   不要直接在压缩软件预览窗口里双击！
2. 首次使用，双击文件夹中的：
       1-安装到桌面快捷方式.vbs
   程序会在你的 Windows 桌面和开始菜单创建带有专属图标的「六级全能备考台」，
   并询问你是否立即启动。
3. 以后每次学习，直接双击桌面的「六级全能备考台」图标即可！
   （不创建快捷方式也可以随时双击 2-直接启动六级全能备考台.vbs 启动；
     想彻底关闭后台服务时，双击 3-停止后台服务.vbs。）

※ 本软件已内置完整 Windows 64 位 Python 运行环境与 PDF 高清渲染引擎，
  无需安装 Python、无需配置环境、无需管理员权限！


【二、内置功能一览】
- 词库跟读刷词：7,614 词（Part 1 核心 2,158 + * 扩展词 1,181 + Part 2 基础 4,275）
  + 174 张原书词群思维导图 + 美音/英音神经语音朗读 + 遮罩自测 + 自动连播
- 艾宾浩斯 1+7 抗遗忘打卡本 + 15 天考前冲刺作战日历
- 专项突破：写译（8 作文 + 8 翻译 + 36 黄金短语 + 24 组近义词）
  / 听力（2025.12 & 2024.06 真题双人神经语音精听）
  / 阅读（选词 + 段落匹配 + 仔细阅读）
- 全真模考台：24 套六级真题与模拟全卷 + 60 篇《专项预测》原书
  - 支持「📄 单页（整页一屏展示）」「📖 双页（真实试卷左右摊开）」「🔍 缩放」三种模式
  - 支持「📋 收起/展开答题卡」、键盘 ← / → 翻页、1 / 2 / 3 切视图、自动阅卷 710 分制估分
  - 点击右上角「📄 原PDF」可直接用电脑默认 PDF 阅读器打开原版 PDF
- 🎧 磨耳朵听词台：支持「英词 + 中文释义 / 例句 / 真题听力」循环播报，支持定时关闭
- 🖥 电脑端宽度自由调节：刷词页右上角点击「↔ 宽屏」一键切标准/宽屏/超宽/铺满，也可在「⚙ 设置」中无级调节宽度与字号
- 📡 局域网 Wi-Fi 手机同步（配对码隔离防串号）：每台电脑首次启动都会自动生成独立的 6 位专属配对码（在「⚙ 设置」查看），可搭配安卓手机版实现同 Wi-Fi 一键无感双向同步，即使多人同 Wi-Fi 也绝不串号！


【三、学习进度如何保存与备份？】
- 你的所有刷词掌握状态、艾宾浩斯打卡、收藏夹、写译草稿、模考答题卡与估分记录，
  都会自动实时保存到本软件目录中的：
      data\\user_progress.json
- 页面右上角随时可点击「💾 保存」（或按 Ctrl+S）立即落盘。
- 在刷词页点击「⚙ 设置」还支持「导出 JSON 备份」和「导入恢复备份」，换电脑也不丢进度。
- 音频缓存保存在 audio_cache\\，听过的单词和例句离线也能秒播。


【四、如何自行修改与二次开发？】
本软件保留了全部清晰可读的源代码，随时可用记事本、VS Code 等工具自由修改：
1. 修改页面布局与功能（保存后浏览器按 Ctrl+F5 立刻生效）：
   - public\\index.html       主页面结构
   - public\\style.css        全站配色、字体与排版样式
   - public\\app.js           刷词引擎、艾宾浩斯、倒计时与进度管理
                             （想改考试目标日期？在 app.js 里搜索 EXAM_TARGET_ISO 修改即可！）
   - public\\training.js      写作 / 翻译 / 听力 / 阅读训练模块
   - public\\exams.js         真题模考、单双页试卷阅卷与 710 估分逻辑
2. 修改或扩充题库 / 词库内容：
   - data\\book_data.json     全书单词库与冲刺计划数据
   - public\\training_data.json  写译范文、听力对话脚本与阅读真题数据
   - public\\exams_data.json  24 套试卷目录、页码与标准答案库
   - exams_pdf\\              8 册原版高清 PDF（可随时替换为新版真题 PDF）
3. 修改后端服务（需关闭后台再重新启动生效）：
   - server.py                本地 HTTP 服务、语音合成缓存与 PDF 渲染引擎
   - 改代码时推荐双击「开发与调试启动.bat」，可在控制台实时查看运行日志与报错信息。


【五、常见问题】
Q1：启动时被 Windows Defender / 杀毒软件提示拦截？
A：因本软件为绿色免安装脚本启动本地 127.0.0.1 服务，如弹出提示选择「允许 / 仍要运行」即可。
Q2：单词和例句发音需要联网吗？
A：首次播放某单词或例句时需要联网从有道 / 微软 Edge 语音拉取，播过一次后会自动缓存在
   audio_cache\\ 文件夹中，之后完全离线秒播！所有 24 套真题 PDF 和 7,614 词库均 100% 离线可用。
'''
    write_utf8_bom(stage / "使用与二次修改说明.txt", readme_txt)


def ensure_windows_runtime() -> None:
    rt_dir = STAGE_DIR / "runtime"
    if (rt_dir / "python.exe").is_file() and (rt_dir / "Lib" / "site-packages" / "pypdfium2").is_dir():
        return
    embed_zip = PROJECT_DIR / "work" / "win_cache" / "python-3.12.10-embed-amd64.zip"
    if not embed_zip.is_file():
        raise FileNotFoundError(f"Missing cached Windows Python embed zip: {embed_zip}")
    print("0) Restoring embedded Windows Python 3.12 runtime & x64 wheels ...")
    rt_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(embed_zip, "r") as zf:
        zf.extractall(rt_dir)
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--python-platform",
            "x86_64-pc-windows-msvc",
            "--python-version",
            "3.12",
            "--only-binary=:all:",
            "--target",
            str(rt_dir / "Lib" / "site-packages"),
            "edge-tts",
            "pypdfium2",
            "pillow",
            "certifi",
        ],
        check=True,
    )


def main() -> None:
    ensure_windows_runtime()

    print("1) Configuring embedded Python python312._pth ...")
    pth_content = "python312.zip\n.\nLib\\site-packages\n..\nimport site\n"
    write_utf8_crlf(STAGE_DIR / "runtime" / "python312._pth", pth_content)

    print("2) Copying cross-platform server.py, public/, data/book_data.json ...")
    srv_text = (PROJECT_DIR / "server.py").read_text(encoding="utf-8")
    (STAGE_DIR / "server.py").write_text(srv_text, encoding="utf-8")
    copy_tree_clean(PROJECT_DIR / "public", STAGE_DIR / "public")

    data_dst = STAGE_DIR / "data"
    if data_dst.exists():
        shutil.rmtree(data_dst)
    data_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PROJECT_DIR / "data" / "book_data.json", data_dst / "book_data.json")
    # Explicitly guarantee NO personal user_progress.json in the distributable bundle
    assert not (data_dst / "user_progress.json").exists()

    print("3) Copying 8 high-res CET-6 exam PDFs into exams_pdf/ ...")
    pdf_dst = STAGE_DIR / "exams_pdf"
    pdf_dst.mkdir(parents=True, exist_ok=True)
    for fname in EXAM_FILES:
        src = EXAM_SRC_DIR / fname
        if not src.is_file():
            raise FileNotFoundError(f"Missing source PDF: {src}")
        dst = pdf_dst / fname
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)

    print("4) Generating Windows multi-resolution AppIcon.ico ...")
    build_ico(ICON_SRC_PNG, STAGE_DIR / "assets" / "AppIcon.ico")

    print("5) Creating empty work/ & audio_cache/ directories and Windows launchers ...")
    (STAGE_DIR / "work").mkdir(parents=True, exist_ok=True)
    (STAGE_DIR / "work" / ".keep").write_text("", encoding="utf-8")
    (STAGE_DIR / "audio_cache" / "words").mkdir(parents=True, exist_ok=True)
    (STAGE_DIR / "audio_cache" / "sentences").mkdir(parents=True, exist_ok=True)
    (STAGE_DIR / "audio_cache" / ".keep").write_text("", encoding="utf-8")
    create_windows_scripts(STAGE_DIR)

    # Clean any accidental __pycache__ or .DS_Store inside stage
    for junk in list(STAGE_DIR.rglob(".DS_Store")) + list(STAGE_DIR.rglob("__pycache__")):
        if junk.is_dir():
            shutil.rmtree(junk)
        elif junk.exists():
            junk.unlink()

    print(f"6) Packaging {OUTPUT_ZIP} with strict UTF-8 ZIP headers ...")
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if OUTPUT_ZIP.exists():
        OUTPUT_ZIP.unlink()

    file_count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(STAGE_DIR.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(STAGE_DIR)
            arcname = f"{PACKAGE_NAME}/{rel.as_posix()}"
            comp = zipfile.ZIP_STORED if path.suffix.lower() in STORED_EXTS else zipfile.ZIP_DEFLATED
            zf.write(path, arcname=arcname, compress_type=comp)
            file_count += 1

    print(f"7) Auditing {OUTPUT_ZIP} ({file_count} files) ...")
    with zipfile.ZipFile(OUTPUT_ZIP, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP CRC error on: {bad}")
        names = zf.namelist()
        assert not any("user_progress.json" in n for n in names), "LEAKED user_progress.json!"
        assert not any("sync_identity.json" in n for n in names), "LEAKED sync_identity.json!"
        assert not any(".DS_Store" in n or "__MACOSX" in n for n in names), "Found macOS junk!"
        for info in zf.infolist():
            if not info.filename.isascii():
                assert (info.flag_bits & 0x800) != 0, f"Missing UTF-8 flag on {info.filename}"

    size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: {OUTPUT_ZIP} ({size_mb:.1f} MB, {file_count} files, CRC OK, UTF-8 OK)")


if __name__ == "__main__":
    main()
