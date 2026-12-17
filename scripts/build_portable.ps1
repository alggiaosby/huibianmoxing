# scripts/build_portable.ps1
# 组装可直接拷入 10GB U 盘并在 16GB 纯 CPU 断网 Windows 电脑运行的完整便携目录
param(
    [string]$OutRoot = "dist_usb\Asm8086Assistant"
)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$ModelFile = "work_models\gguf\qwen3-4b-asm8086-q4_k_m.gguf"
$LlamaBinDir = "tools\llama-bin"

if (-not (Test-Path $ModelFile)) { throw "未找到量化模型: $ModelFile" }
if (-not (Test-Path "$LlamaBinDir\llama-server.exe")) { throw "未找到 llama-server.exe: $LlamaBinDir" }
if (-not (Test-Path "tools\JWASM.EXE")) { throw "未找到 tools\JWASM.EXE" }

Write-Host "1/5 检查并构建离线 8086 RAG 索引..."
if (Test-Path "data\extracted\rag_chunks.jsonl") {
    python app\rag_engine.py
    if ($LASTEXITCODE -ne 0) { throw "RAG 索引构建失败" }
} elseif (Test-Path "rag_data\rag_index.db") {
    Write-Warning "未找到 data\extracted\rag_chunks.jsonl，保留现有 rag_data\rag_index.db（避免覆盖丢失课件切块）。"
} else {
    throw "缺少 data\extracted\rag_chunks.jsonl 与 rag_data\rag_index.db，请先运行 python scripts\01_extract_asm_materials.py"
}

Write-Host "2/5 使用 PyInstaller (--onedir) 打包桌面界面..."
if (Test-Path "build\Asm8086Assistant") { Remove-Item -Recurse -Force "build\Asm8086Assistant" }
if (Test-Path "dist\Asm8086Assistant") { Remove-Item -Recurse -Force "dist\Asm8086Assistant" }
pyinstaller --noconfirm --onedir --windowed `
    --name "Asm8086Assistant" `
    --paths "app" `
    app\main_gui.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller 打包失败" }

Write-Host "3/5 组装 U 盘便携目录到 $OutRoot ..."
if (Test-Path $OutRoot) { Remove-Item -Recurse -Force $OutRoot }
New-Item -ItemType Directory -Force -Path $OutRoot | Out-Null
Copy-Item -Recurse -Force "dist\Asm8086Assistant\*" $OutRoot

New-Item -ItemType Directory -Force -Path "$OutRoot\runtime", "$OutRoot\models", "$OutRoot\rag_data", "$OutRoot\tools" | Out-Null
Copy-Item -Force "$LlamaBinDir\llama-server.exe" "$OutRoot\runtime\"
Get-ChildItem -LiteralPath $LlamaBinDir -Filter '*.dll' | Where-Object {
    $_.Name -match '^(ggml|llama\.dll|llama-common|llama-server-impl|mtmd|libomp)'
} | ForEach-Object { Copy-Item -Force $_.FullName "$OutRoot\runtime\" }
foreach ($vcDll in @('vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll')) {
    $srcDll = Join-Path $env:WINDIR "System32\$vcDll"
    if (Test-Path $srcDll) { Copy-Item -Force $srcDll "$OutRoot\runtime\" }
}
Copy-Item -Force "tools\JWASM.EXE" "$OutRoot\tools\"
Copy-Item -Force $ModelFile "$OutRoot\models\"
Copy-Item -Force "rag_data\rag_index.db" "$OutRoot\rag_data\"

Write-Host "4/5 同步 app_config.json 与双击启动入口..."
$ModelName = Split-Path $ModelFile -Leaf
if (Test-Path "app_config.json") {
    $CfgObj = Get-Content -Raw -Encoding UTF8 "app_config.json" | ConvertFrom-Json
    $CfgObj.model_rel_path = "models/$ModelName"
    $Cfg = $CfgObj | ConvertTo-Json
} else {
    $Cfg = @{
        model_rel_path  = "models/$ModelName"
        server_rel_path = "runtime/llama-server.exe"
        rag_db_rel_path = "rag_data/rag_index.db"
        jwasm_rel_path  = "tools/JWASM.EXE"
        ctx_size        = 12288
        threads         = 4
        gpu_layers      = 0
        temperature     = 0.15
        max_tokens      = 5120
    } | ConvertTo-Json
}
[System.IO.File]::WriteAllText((Join-Path (Resolve-Path $OutRoot) "app_config.json"), $Cfg, (New-Object System.Text.UTF8Encoding($false)))

$BatContent = @"
@echo off
cd /d "%~dp0"
start "" "Asm8086Assistant.exe"
"@
[System.IO.File]::WriteAllText((Join-Path (Resolve-Path $OutRoot) "启动8086汇编助手.bat"), $BatContent, [System.Text.Encoding]::GetEncoding("GBK"))

$TotalMB = [math]::Round(((Get-ChildItem -Recurse $OutRoot | Measure-Object -Property Length -Sum).Sum / 1MB), 1)
Write-Host "5/5 完成！U 盘便携目录大小约 $TotalMB MB，路径："
Write-Host (Resolve-Path $OutRoot)
