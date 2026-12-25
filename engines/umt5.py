"""Encode a pair of prompts on CPU from the pinned Q8 GGUF, one block at a time."""

import struct

import gguf
import numpy as np
import torch
from transformers import T5TokenizerFast, UMT5Config, UMT5EncoderModel

from engines.weights import GGUF

NAMES = {
    "layer.0.SelfAttention.q": "attn_q",
    "layer.0.SelfAttention.k": "attn_k",
    "layer.0.SelfAttention.v": "attn_v",
    "layer.0.SelfAttention.o": "attn_o",
    "layer.0.SelfAttention.relative_attention_bias": "attn_rel_b",
    "layer.0.layer_norm": "attn_norm",
    "layer.1.DenseReluDense.wi_0": "ffn_gate",
    "layer.1.DenseReluDense.wi_1": "ffn_up",
    "layer.1.DenseReluDense.wo": "ffn_down",
    "layer.1.layer_norm": "ffn_norm",
}


class TensorReader(gguf.GGUFReader):
    """Avoid materializing the duplicate tokenizer metadata as a million Python objects."""

    def _get_field_parts(self, orig_offs, raw_type):
        if raw_type != gguf.GGUFValueType.ARRAY:
            return super()._get_field_parts(orig_offs, raw_type)
        kind, count = struct.unpack_from("<IQ", self.data, orig_offs)
        offset = orig_offs + 12
        if kind == gguf.GGUFValueType.STRING:
            for _ in range(count):
                offset += 8 + struct.unpack_from("<Q", self.data, offset)[0]
        elif kind in self.gguf_scalar_to_np:
            offset += np.dtype(self.gguf_scalar_to_np[kind]).itemsize * count
        else:
            return super()._get_field_parts(orig_offs, raw_type)
        if offset > self.data.nbytes:
            raise ValueError("Invalid GGUF metadata")
        return offset - orig_offs, [], [], [gguf.GGUFValueType.ARRAY]


def unpack(tensor, indices=None):
    data = tensor.data if indices is None else tensor.data[indices]
    return torch.from_numpy(gguf.dequantize(data, tensor.tensor_type)).float()


def attach(block, i, table):
    def before(module, inputs):
        for path, name in NAMES.items():
            part = module.get_submodule(path)
            weight = unpack(table[f"enc.blk.{i}.{name}.weight"])
            if weight.shape != part.weight.shape:
                raise ValueError(f"Unexpected UMT5 tensor shape at {name}")
            part.weight = torch.nn.Parameter(weight, requires_grad=False)

    def after(module, inputs, output):
        module.to("meta")

    block.register_forward_pre_hook(before)
    block.register_forward_hook(after)


@torch.no_grad()
def encode(root, prompt):
    tokenizer = T5TokenizerFast.from_pretrained(
        root / "tokenizer", local_files_only=True
    )
    tokens = tokenizer(
        [prompt, "blurry, distorted, still frame, watermark"],
        padding=True,
        truncation=True,
        max_length=512,
        return_tensors="pt",
    )
    config = UMT5Config.from_pretrained(root / "text_encoder", local_files_only=True)
    with torch.device("meta"):
        encoder = UMT5EncoderModel(config).encoder.eval()
    reader = TensorReader(root / GGUF, mode="c")
    table = {t.name: t for t in reader.tensors}
    if len(table) != 2 + len(NAMES) * len(encoder.block):
        raise ValueError("Unexpected UMT5 tensor count")
    for i, block in enumerate(encoder.block):
        attach(block, i, table)
    norm = unpack(table["enc.output_norm.weight"])
    encoder.final_layer_norm.weight = torch.nn.Parameter(norm, requires_grad=False)
    inputs = unpack(table["token_embd.weight"], tokens.input_ids.numpy())
    hidden = encoder(
        inputs_embeds=inputs, attention_mask=tokens.attention_mask
    ).last_hidden_state
    if not torch.isfinite(hidden).all():
        raise ValueError("Non-finite text conditioning")
    hidden = hidden * tokens.attention_mask.unsqueeze(-1)
    return torch.nn.functional.pad(hidden, (0, 0, 0, 512 - hidden.size(1)))
