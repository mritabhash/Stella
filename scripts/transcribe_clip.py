"""Transcribe recordings with faster-whisper small on the CPU. Runs in the AI environment.

    transcribe_clip.py < clip       one recording from stdin, one JSON line out
    transcribe_clip.py --serve      keep the model loaded; see backend/speech.py for the framing
"""
import io
import json
import struct
import sys

import av
import numpy as np
from faster_whisper import WhisperModel

LONGEST = 16000 * 90


def samples(raw):
    parts, count = [], 0
    with av.open(io.BytesIO(raw), options={"protocol_whitelist": "pipe,data"}) as media:
        resample = av.AudioResampler(format="s16", layout="mono", rate=16000)
        for frame in media.decode(audio=0):
            for sample in resample.resample(frame):
                count += sample.samples
                if count > LONGEST:
                    raise ValueError("Recording too long")
                parts.append(sample.to_ndarray().reshape(-1))
    return np.concatenate(parts).astype(np.float32) / 32768


def transcribe(model, raw):
    segments, info = model.transcribe(samples(raw), vad_filter=True, beam_size=1)
    return {"text": " ".join(s.text.strip() for s in segments), "language": info.language}


def read(stream, size):
    data = stream.read(size)
    return data if len(data) == size else None


def serve(model):
    """Each request is an id and a length, both 4-byte big-endian, then the recording. Stops at end of input."""
    while header := read(sys.stdin.buffer, 8):
        number, size = struct.unpack(">II", header)
        raw = read(sys.stdin.buffer, size)
        if raw is None:
            return
        try:
            reply = {"id": number} | transcribe(model, raw)
        except Exception as error:  # A bad recording must not stop the worker.
            reply = {"id": number, "error": type(error).__name__}
        sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()


def main():
    model = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
    if "--serve" in sys.argv:
        serve(model)
    else:
        print(json.dumps(transcribe(model, sys.stdin.buffer.read())))


if __name__ == "__main__":
    main()
