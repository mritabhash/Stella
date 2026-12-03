import json, os, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
files = [root / 'models/qwen3-vl-4b-instruct-gguf/Qwen3VL-4B-Instruct-Q4_K_M.gguf', root / 'models/qwen3-vl-4b-instruct-gguf/mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf']
out = {"qwen3_vl_files": [{"path": str(p), "exists": p.exists(), "bytes": p.stat().st_size if p.exists() else 0} for p in files]}
try:
    from faster_whisper import WhisperModel
    out["faster_whisper_import"] = True
except Exception as exc:
    out["faster_whisper_import"] = False; out["faster_whisper_error"] = repr(exc)
print(json.dumps(out, indent=2))
sys.exit(0 if all(x['exists'] for x in out['qwen3_vl_files']) else 1)
