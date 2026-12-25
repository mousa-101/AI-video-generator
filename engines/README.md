# Local video engines

The worker dispatches only approved scene commands. See [the Phase 3 runbook](../docs/PHASE3.md) for host policy, limits, setup and evidence.

| Module | Responsibility |
|---|---|
| [hardware.py](hardware.py) | Estimate available RAM, scratch space, CUDA device 0 and free VRAM without importing PyTorch into the queue. |
| [dispatch.py](dispatch.py) | Resolve the requested route, enforce explicit fallback permission and supervise the local Wan process. |
| [motion.py](motion.py) | Compile a typed, escaped timeline. FFmpeg and libass render directly to silent MP4. |
| [weights.py](weights.py), [wan.json](wan.json) | Download on explicit invocation only. Check exact sizes and SHA-256 before model use. |
| [umt5.py](umt5.py) | Apply a quantized CPU text encoder with block-wise loading. The tokenizer comes from the pinned VACE checkpoint. |
| [wan.py](wan.py) | Run Wan VACE with text, a masked first frame or grayscale video guidance. Pipe decoded RGB directly to FFmpeg. |

Each normalized scene records the requested and actual track, fallback reason, timing, source and cache state. Neural results also record the weight revisions, seed, native frame count, native resolution, sampled memory and inference time. A held frame is never counted as a new neural frame. Windowed CPU checks measure integration only.
