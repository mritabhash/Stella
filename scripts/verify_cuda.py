import json, subprocess, sys
try:
    import torch
    result = {"torch": torch.__version__, "cuda_runtime": torch.version.cuda, "cuda_available": torch.cuda.is_available(), "device_count": torch.cuda.device_count()}
    if torch.cuda.is_available():
        result["device"] = torch.cuda.get_device_name(0)
        x = torch.ones((256, 256), device="cuda")
        result["gpu_checksum"] = float((x @ x).sum().item())
except Exception as exc:
    result = {"error": repr(exc)}
print(json.dumps(result, indent=2))
sys.exit(0 if result.get("cuda_available") else 1)
