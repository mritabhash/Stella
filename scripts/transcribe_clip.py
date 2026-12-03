import io
import sys
import json
import av
import numpy as np
from faster_whisper import WhisperModel

raw = sys.stdin.buffer.read()
parts = []
count = 0
with av.open(io.BytesIO(raw), options={"protocol_whitelist":"pipe,data"}) as media:
    resample = av.AudioResampler(format="s16",layout="mono",rate=16000)
    for frame in media.decode(audio=0):
        for sample in resample.resample(frame):
            count += sample.samples
            if count > 16000 * 90:
                raise ValueError("Recording too long")
            parts.append(sample.to_ndarray().reshape(-1))
model = WhisperModel("small",device="cpu",compute_type="int8",local_files_only=True)
segments, info = model.transcribe(np.concatenate(parts).astype(np.float32)/32768, vad_filter=True,beam_size=1)
print(json.dumps({"text":" ".join(s.text.strip() for s in segments),"language":info.language}))
