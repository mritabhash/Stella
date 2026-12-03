$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'uv is required' }
if (-not (Test-Path '.ai-venv')) { uv venv --python 3.11 .ai-venv }
uv pip install --python .ai-venv\Scripts\python.exe -r ai\requirements-ai.txt
Write-Output 'AI environment ready. Existing .venv was not modified.'
