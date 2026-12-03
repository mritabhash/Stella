import json, time
from pathlib import Path
try:
    import torch
    t=time.perf_counter(); x=torch.ones((512,512)); y=x@x; cpu_ms=(time.perf_counter()-t)*1000
    out={"torch_cpu_matmul_ms":round(cpu_ms,2)}
    if torch.cuda.is_available():
        torch.cuda.synchronize(); t=time.perf_counter(); x=x.cuda(); y=x@x; torch.cuda.synchronize(); out["torch_cuda_matmul_ms"]=round((time.perf_counter()-t)*1000,2); out["vram_allocated_mb"]=round(torch.cuda.memory_allocated()/1048576,1)
except Exception as e: out={"error":repr(e)}
print(json.dumps(out, indent=2))
