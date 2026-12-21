"""An optional second opinion on whether a quote entails an answer."""

import json
from pathlib import Path

from .embeddings import setup, verify

MODEL = "cross-encoder/nli-deberta-v3-xsmall"
REVISION = "a150876415327c80daeff35ca6f68f5ed8cf5c24"
MANIFEST = Path(__file__).parent / "data" / "nli.json"
FILES = {row["file"]: row["sha256"] for row in json.loads(MANIFEST.read_text(encoding="utf-8"))}


def prepare(folder):
    setup(folder, MODEL, REVISION, FILES)


class Verifier:
    def __init__(self, folder):
        verify(folder, FILES)
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as exc:
            raise ValueError("Install the semantic extra to use --nli") from exc
        torch.set_num_threads(min(4, torch.get_num_threads()))
        options = dict(local_files_only=True, trust_remote_code=False)
        self.tokenizer = AutoTokenizer.from_pretrained(str(folder), **options)
        self.model = (
            AutoModelForSequenceClassification.from_pretrained(
                str(folder), use_safetensors=True, **options
            )
            .cpu()
            .eval()
        )
        self.label = self.model.config.label2id["entailment"]

    def score(self, quote, answer):
        import torch

        pair = self.tokenizer(quote, answer, return_tensors="pt", truncation=False)
        if pair["input_ids"].shape[1] > self.model.config.max_position_embeddings:
            return 0.0
        with torch.inference_mode():
            logits = self.model(**pair).logits
            return float(logits.softmax(-1)[0, self.label])
