import json, os, platform, shutil, subprocess, time
from pathlib import Path
try:
    import psutil
    mem = psutil.virtual_memory()._asdict()
except Exception:
    mem = {}
root = Path(__file__).resolve().parents[1]
def cmd(args):
    try: return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT, timeout=10).strip()
    except Exception as e: return f' unavailable: {e}'
print(json.dumps({"platform": platform.platform(), "python": platform.python_version(), "cpu": platform.processor(), "ram": mem, "disk_free_bytes": shutil.disk_usage(root).free, "gpu": cmd(['nvidia-smi','--query-gpu=name,memory.total,memory.used','--format=csv,noheader']), "ffmpeg": cmd(['ffmpeg','-version']).splitlines()[0]}, indent=2))
