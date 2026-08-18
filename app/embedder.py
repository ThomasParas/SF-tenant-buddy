"""Local ONNX query/document embedder for BAAI/bge-small-en-v1.5 (design §6.4).

Uses CLS pooling + L2 normalize — matching BGE English model convention.
No network at encode time; model files must already be on disk.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.loader import EXPECTED_EMBEDDING_DIM, EXPECTED_EMBEDDING_MODEL_ID

DEFAULT_MODEL_DIR = Path(__file__).resolve().parent.parent / "data" / "models" / "bge-small-en-v1.5"
MAX_LENGTH = 512


class EmbedderError(Exception):
    """Raised when the ONNX model cannot be loaded or run."""


class QueryEmbedder:
    """Encode text to float32 (dim,) or (n, dim) L2-normalized vectors."""

    def __init__(self, model_dir: Path | None = None) -> None:
        self.model_dir = (model_dir or DEFAULT_MODEL_DIR).resolve()
        self.model_id = EXPECTED_EMBEDDING_MODEL_ID
        tokenizer_path = self.model_dir / "tokenizer.json"
        onnx_path = self._resolve_onnx_path(self.model_dir)
        if not tokenizer_path.is_file():
            raise EmbedderError(
                f"Missing tokenizer at {tokenizer_path}. "
                "Run: python -m ingest.download_model"
            )
        if onnx_path is None:
            raise EmbedderError(
                f"Missing ONNX model under {self.model_dir}. "
                "Run: python -m ingest.download_model"
            )

        self._tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self._tokenizer.enable_truncation(max_length=MAX_LENGTH)
        self._tokenizer.enable_padding(length=MAX_LENGTH)
        self._session = ort.InferenceSession(
            str(onnx_path),
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {inp.name for inp in self._session.get_inputs()}

    @staticmethod
    def _resolve_onnx_path(model_dir: Path) -> Path | None:
        candidates = [
            model_dir / "model.onnx",
            model_dir / "onnx" / "model.onnx",
            model_dir / "onnx" / "model_fp16.onnx",
            model_dir / "onnx" / "model_quantized.onnx",
        ]
        for path in candidates:
            if path.is_file():
                return path
        return None

    def encode(self, texts: list[str] | str) -> np.ndarray:
        """Return float32 array shaped (dim,) for one string or (n, dim) for a list."""
        single = isinstance(texts, str)
        batch = [texts] if single else list(texts)
        if not batch:
            return np.zeros((0, EXPECTED_EMBEDDING_DIM), dtype=np.float32)

        encoded = self._tokenizer.encode_batch(batch)
        input_ids = np.asarray([e.ids for e in encoded], dtype=np.int64)
        attention_mask = np.asarray([e.attention_mask for e in encoded], dtype=np.int64)

        ort_inputs: dict[str, np.ndarray] = {}
        if "input_ids" in self._input_names:
            ort_inputs["input_ids"] = input_ids
        if "attention_mask" in self._input_names:
            ort_inputs["attention_mask"] = attention_mask
        if "token_type_ids" in self._input_names:
            ort_inputs["token_type_ids"] = np.zeros_like(input_ids)

        outputs = self._session.run(None, ort_inputs)
        last_hidden = outputs[0]
        # BGE English: CLS pooling
        cls = last_hidden[:, 0, :].astype(np.float32)
        norms = np.linalg.norm(cls, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-12)
        vectors = cls / norms
        if vectors.shape[1] != EXPECTED_EMBEDDING_DIM:
            raise EmbedderError(
                f"Embedder produced dim {vectors.shape[1]}, "
                f"expected {EXPECTED_EMBEDDING_DIM}"
            )
        if single:
            return vectors[0]
        return vectors
