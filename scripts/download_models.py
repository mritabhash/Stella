from pathlib import Path
from huggingface_hub import snapshot_download
root=Path(__file__).resolve().parents[1]
snapshot_download('Qwen/Qwen3-VL-4B-Instruct-GGUF', revision='1cd86afb9a95c410a6038ab3b40d8b578c892266', local_dir=root/'models/qwen3-vl-4b-instruct-gguf', allow_patterns=['Qwen3VL-4B-Instruct-Q4_K_M.gguf','mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf','README.md','LICENSE'])
print('Qwen3-VL GGUF files are present.')
