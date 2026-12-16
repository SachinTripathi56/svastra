# Start the offline diary model (llama.cpp server) on http://127.0.0.1:8093/v1
# Run .\scripts\setup-local-model.ps1 once first.
#
#   .\scripts\start-model.ps1            # CPU only (the original team's tested setup)
#   .\scripts\start-model.ps1 -Gpu       # offload layers to the GPU (needs the vulkan build)
#   .\scripts\start-model.ps1 -Threads 16
#
# Leave this terminal open while you use the app. Ctrl+C stops the model.

param(
    [switch]$Gpu,
    [int]$Threads = 0,
    [int]$Port = 8093
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$gguf = Join-Path $root "models\clario-e4b-v3-q4_k_m.gguf"
$server = Get-ChildItem (Join-Path $root "tools\llama.cpp") -Recurse -Filter "llama-server.exe" -ErrorAction SilentlyContinue | Select-Object -First 1

if (-not $server) { throw "llama-server.exe not found. Run .\scripts\setup-local-model.ps1 first." }
if (-not (Test-Path $gguf)) { throw "Model not found at $gguf. Run .\scripts\setup-local-model.ps1 first." }

$llamaArgs = @("-m", $gguf, "--alias", "clario-e4b", "-c", "8192", "--port", "$Port", "--host", "127.0.0.1", "--jinja")
if ($Gpu) { $llamaArgs += @("-ngl", "99") } else { $llamaArgs += @("--device", "none", "-ngl", "0") }
if ($Threads -gt 0) { $llamaArgs += @("-t", "$Threads") }

Write-Host "Starting $($server.Name) on http://127.0.0.1:$Port/v1 (model: clario-e4b, $(if ($Gpu) {'GPU'} else {'CPU'}))"
& $server.FullName @llamaArgs
