# One-time setup for offline symptom detection on Windows.
# Downloads llama.cpp (the program that runs the model) and the fine-tuned Clario diary model (GGUF, 5.3 GB).
#
#   .\scripts\setup-local-model.ps1              # CPU build (works on any x64 PC)
#   .\scripts\setup-local-model.ps1 -Build vulkan  # use a GPU (NVIDIA, AMD or Intel) through Vulkan
#
# Files go to tools\llama.cpp\ and models\ inside the project; both folders are in .gitignore.
# Safe to run again: finished downloads are skipped, a broken model download resumes.

param(
    [ValidateSet("cpu", "vulkan")]
    [string]$Build = "cpu",
    [string]$ModelUrl = "https://huggingface.co/m0rtyddd/clario-gemma4-e4b-v3-gguf/resolve/main/clario-e4b-v3-q4_k_m.gguf"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$tools = Join-Path $root "tools\llama.cpp"
$models = Join-Path $root "models"
$gguf = Join-Path $models "clario-e4b-v3-q4_k_m.gguf"
New-Item -ItemType Directory -Force $tools, $models | Out-Null

# 1. llama.cpp: latest official Windows release from github.com/ggml-org/llama.cpp
$server = Get-ChildItem $tools -Recurse -Filter "llama-server.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($server) {
    Write-Host "llama.cpp already installed: $($server.FullName)"
} else {
    Write-Host "Finding the latest llama.cpp release ($Build build)..."
    $release = Invoke-RestMethod "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"
    $asset = $release.assets | Where-Object { $_.name -match "^llama-.*-bin-win-$Build-x64\.zip$" } | Select-Object -First 1
    if (-not $asset) { throw "No win-$Build-x64 zip in llama.cpp release $($release.tag_name)" }
    $zip = Join-Path $tools $asset.name
    Write-Host "Downloading $($asset.name) ($([math]::Round($asset.size / 1MB)) MB)..."
    curl.exe -L --fail -o $zip $asset.browser_download_url
    if ($LASTEXITCODE -ne 0) { throw "llama.cpp download failed" }
    Expand-Archive -Path $zip -DestinationPath $tools -Force
    Remove-Item $zip
    $server = Get-ChildItem $tools -Recurse -Filter "llama-server.exe" | Select-Object -First 1
    if (-not $server) { throw "llama-server.exe not found after unzipping" }
    Write-Host "Installed: $($server.FullName)"
}

# 2. The model: Clario's fine-tuned Gemma 4 E4B, merged and quantised to GGUF Q4_K_M
if ((Test-Path $gguf) -and ((Get-Item $gguf).Length -gt 5GB)) {
    Write-Host "Model already downloaded: $gguf"
} else {
    Write-Host "Downloading the model (5.3 GB) to $gguf ..."
    curl.exe -L --fail -C - -o $gguf $ModelUrl
    if ($LASTEXITCODE -ne 0) { throw "Model download failed. Run this script again to resume." }
}

Write-Host ""
Write-Host "Setup done. Next, in two terminals:"
Write-Host "  .\scripts\start-model.ps1     # the model server, http://127.0.0.1:8093"
Write-Host "  .\run-patient.ps1             # the patient app, http://127.0.0.1:8765"
