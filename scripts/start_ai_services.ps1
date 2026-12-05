$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$modelDir = 'models/qwen3-vl-4b-instruct-gguf'
$runtime = '.runtime/llama-b12939'
if (!(Test-Path "$runtime/llama-server.exe")) {
    $archive = '.runtime/llama-b12939.zip'
    Invoke-WebRequest 'https://github.com/ggml-org/llama.cpp/releases/download/b12939/llama-b12939-bin-win-vulkan-x64.zip' -OutFile $archive
    if ((Get-FileHash $archive).Hash -ne 'c12b1deb323c3ec7158d6c16184fcd701b7da2ec5ad1c7d929c50931d3c14edf') { throw 'Runtime digest mismatch' }
    Expand-Archive $archive $runtime -Force
}
if (!(Test-Path '.runtime/stella-api-token')) { & .venv/Scripts/python.exe -c 'import backend.app' }
if (!(Get-NetTCPConnection -State Listen -LocalPort 8099 -ErrorAction SilentlyContinue)) {
    Start-Process "$runtime/llama-server.exe" -WindowStyle Hidden -ArgumentList @('-m',"$modelDir/Qwen3VL-4B-Instruct-Q4_K_M.gguf",'--mmproj',"$modelDir/mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",'--port','8099','--host','127.0.0.1','-c','8192','-np','2','--api-key-file','.runtime/stella-api-token','--no-webui','--log-disable')
}
if (!(Get-NetTCPConnection -State Listen -LocalPort 8100 -ErrorAction SilentlyContinue)) {
    Start-Process '.venv/Scripts/python.exe' -WindowStyle Hidden -ArgumentList '-m uvicorn backend.conversation:app --host 127.0.0.1 --port 8100 --no-access-log'
}
