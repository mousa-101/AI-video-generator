"""One-shot offline Wan VACE worker. Input and output stay in the private job folder."""

import gc
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from engines import weights
from pipeline import media


def settings(profile, ratio, ms):
    width, height, cap, steps = {
        "cpu-check": (128, 80, 5, 4),
        "cpu": (256, 144, 13, 20),
        "low": (432, 240, 33, 25),
        "cuda": (832, 480, 81, 40),
    }[profile]
    if ratio == "9:16":
        width, height = height, width
    elif ratio == "1:1":
        width = height
    frames = min(cap, 1 + 4 * max(1, round(ms * 4 / 1000)))
    return width, height, frames, steps


def condition(kind, path, width, height, frames):
    import numpy as np

    if kind == "text":
        return {}
    first = kind == "first_frame"
    count = 1 if first else frames
    filters = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    if not first:
        filters += ",fps=16,tpad=stop_mode=clone:stop_duration=6,hue=s=0"
    raw = media.command(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "2",
            "-filter_threads",
            "2",
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "png_pipe,jpeg_pipe" if first else "mov",
            "-i",
            str(path),
            "-an",
            "-vf",
            filters,
            "-frames:v",
            str(count),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
    )
    rgb = np.frombuffer(raw, np.uint8).reshape(count, height, width, 3)
    # The first frame is preserved for I2V. Grayscale V2V conditions the entire generated sequence.
    clip = np.full((frames, height, width, 3), 0.5, dtype=np.float32)
    clip[:count] = rgb / np.float32(255)
    mask = np.ones_like(clip)
    if first:
        mask[0] = 0
    return {"video": clip[None, ...], "mask": mask[None, ...]}


def write_video(path, pixels, ms):
    frames, height, width, _ = pixels.shape
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            f"{frames * 1000}/{ms}",
            "-i",
            "pipe:0",
            "-an",
            "-vf",
            "fps=24,format=yuv420p",
            "-c:v",
            "mpeg4",
            "-q:v",
            "2",
            "-threads",
            "2",
            str(path),
        ],
        input=pixels.tobytes(),
        timeout=120,
        check=True,
    )


def run(task, folder):
    start = time.monotonic()
    import numpy as np
    import torch
    from diffusers import (
        AutoencoderKLWan,
        UniPCMultistepScheduler,
        WanVACEPipeline,
        WanVACETransformer3DModel,
    )

    from engines.umt5 import encode

    torch.set_num_threads(min(os.cpu_count() or 1, 6))
    profile, ms = task["profile"], task["duration_ms"]
    device = "cpu" if profile.startswith("cpu") else "cuda"
    if device == "cpu":
        # BF16 emulation can be slower than FP32. Use BF16 only on explicit request.
        dtype = (
            torch.bfloat16 if os.getenv("VIDEOAI_CPU_BF16") == "1" else torch.float32
        )
    else:
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    root = weights.ROOT
    payload = task["payload"]
    width, height, count, steps = settings(profile, task["aspect_ratio"], ms)
    prompt = (
        payload["prompt"]
        + {
            "static": "",
            "pan": ", slow horizontal camera pan",
            "zoom": ", slow camera push in",
        }[payload["camera"]]
    )
    print("Encoding prompt", flush=True)
    embeddings = encode(root, prompt)
    gc.collect()
    encoded = time.monotonic()
    print("Loading Wan VACE", flush=True)
    options = {
        "local_files_only": True,
        "use_safetensors": True,
        "low_cpu_mem_usage": True,
    }
    net = WanVACETransformer3DModel.from_pretrained(
        root / "transformer", torch_dtype=dtype, **options
    )
    vae = AutoencoderKLWan.from_pretrained(
        root / "vae", torch_dtype=torch.float32, **options
    )
    scheduler = UniPCMultistepScheduler.from_pretrained(
        root / "scheduler", local_files_only=True
    )
    pipe = WanVACEPipeline(
        tokenizer=None, text_encoder=None, transformer=net, vae=vae, scheduler=scheduler
    )
    pipe.set_progress_bar_config(disable=True)
    if profile == "low":
        pipe.vae.enable_tiling()
        pipe.enable_sequential_cpu_offload(device="cuda")
    elif device == "cuda":
        pipe.vae.enable_tiling()
        pipe.to("cuda")
    inputs = condition(
        payload["conditioning"], task.get("source"), width, height, count
    )
    embeddings = embeddings.to(device=device, dtype=dtype)
    loaded = time.monotonic()

    def progress(pipeline, index, timestep, kwargs):
        print(f"Denoising {index + 1}/{steps}", flush=True)
        return kwargs

    result = pipe(
        prompt_embeds=embeddings[:1],
        negative_prompt_embeds=embeddings[1:],
        height=height,
        width=width,
        num_frames=count,
        num_inference_steps=steps,
        guidance_scale=5.0,
        generator=torch.Generator(device="cpu").manual_seed(payload["seed"]),
        callback_on_step_end=progress,
        output_type="np",
        **inputs,
    ).frames[0]
    inferred = time.monotonic()
    if result.shape != (count, height, width, 3) or not np.isfinite(result).all():
        raise ValueError("Invalid neural output")
    pixels = (result.clip(0, 1) * 255).round().astype(np.uint8)
    change = float(np.abs(pixels[1:].astype(np.int16) - pixels[:-1]).mean())
    if change == 0 or pixels.std() < 1:
        raise ValueError("Empty or frozen neural output")
    reference_stats = {}
    if inputs:
        anchor = inputs["video"][0, 0]
        reference_stats["first_frame_mae_255"] = round(
            float(np.abs(anchor * 255 - pixels[0]).mean()), 3
        )
        if payload["conditioning"] == "source_video":
            reference_stats["control_delta_255"] = round(
                float(np.abs(np.diff(inputs["video"][0], axis=0)).mean() * 255), 3
            )
    write_video(folder / "raw.mp4", pixels, ms)
    return {
        **reference_stats,
        "profile": profile,
        "device": device,
        "transformer_dtype": str(dtype),
        "model": weights.WAN,
        "model_revision": weights.IDENTITY,
        "encoder": "UMT5-XXL Q8_0",
        "seed": payload["seed"],
        "conditioning": payload["conditioning"],
        "frames": count,
        "size": [width, height],
        "steps": steps,
        "mean_frame_delta": round(change, 3),
        "startup_and_text_s": round(encoded - start, 3),
        "load_s": round(loaded - encoded, 3),
        "inference_s": round(inferred - loaded, 3),
        "elapsed_s": round(time.monotonic() - start, 3),
        "peak_vram_mib": torch.cuda.max_memory_allocated() // 2**20
        if device == "cuda"
        else 0,
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    request = json.loads((folder / "request.json").read_text(encoding="utf-8"))
    try:
        result = run(request, folder)
        (folder / "metrics.json").write_text(json.dumps(result), encoding="utf-8")
    except Exception as exc:
        if (
            isinstance(exc, MemoryError)
            or "out of memory" in str(exc).lower()
            or "allocate memory" in str(exc).lower()
        ):
            sys.exit(75)
        raise
