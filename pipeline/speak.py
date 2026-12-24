"""Isolated optional Kokoro ONNX worker. No network downloads at runtime."""

import sys
import wave
from pathlib import Path


def synthesize(folder: Path, dest: Path):
    import numpy as np
    from kokoro_onnx import Kokoro
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(folder / "kokoro-v1.0.int8.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    engine = Kokoro.from_session(session, str(folder / "voices-v1.0.bin"))
    audio, rate = engine.create(
        (dest.parent / "speech.txt").read_text(encoding="utf-8"),
        voice="af_heart",
        speed=1.0,
        lang="en-us",
    )
    with wave.open(str(dest), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    synthesize(Path(sys.argv[1]), Path(sys.argv[2]))
