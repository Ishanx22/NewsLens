"""Frozen, mean-pooled two-layer Google BERT."""

import urllib.request
from pathlib import Path

import numpy as np

REV = "30b0a37ccaaa32f332884b96992754e246e48c5f"


def embed(texts: list[str]) -> np.ndarray:
    import torch
    from transformers import BertModel, BertTokenizerFast

    path = Path("data/bert")
    path.mkdir(parents=True, exist_ok=True)
    for file in ("vocab.txt", "config.json", "model.safetensors"):
        if not (path / file).exists():
            urllib.request.urlretrieve(
                f"https://huggingface.co/google/bert_uncased_L-2_H-128_A-2/resolve/{REV}/{file}",
                path / file,
            )
    torch.set_num_threads(4)
    model = BertModel.from_pretrained(path, use_safetensors=True).eval()
    tokenizer = BertTokenizerFast.from_pretrained(path)
    result = []
    with torch.inference_mode():
        for i in range(0, len(texts), 64):
            batch = tokenizer(
                texts[i : i + 64],
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="pt",
            )
            mask = batch.attention_mask.unsqueeze(-1)
            result.append(
                ((model(**batch).last_hidden_state * mask).sum(1) / mask.sum(1)).numpy()
            )
    return np.vstack(result)
