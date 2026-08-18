"""Download BGE-small ONNX + tokenizer for offline embedding (maintainer step)."""

from __future__ import annotations

from pathlib import Path

from huggingface_hub import hf_hub_download

# Xenova ships a ready ONNX export of BAAI/bge-small-en-v1.5 (same embedding space).
HF_REPO = "Xenova/bge-small-en-v1.5"
MODEL_DIR = Path(__file__).resolve().parent.parent / "data" / "models" / "bge-small-en-v1.5"

FILES = [
    "tokenizer.json",
    "tokenizer_config.json",
    "config.json",
    "onnx/model.onnx",
]


def download_model(model_dir: Path | None = None) -> Path:
    """Fetch tokenizer + ONNX weights into data/models/bge-small-en-v1.5/."""
    target = (model_dir or MODEL_DIR).resolve()
    target.mkdir(parents=True, exist_ok=True)
    (target / "onnx").mkdir(parents=True, exist_ok=True)

    for relative in FILES:
        path = hf_hub_download(
            repo_id=HF_REPO,
            filename=relative,
            local_dir=str(target),
        )
        print(f"downloaded {relative} -> {path}")

    # Record provenance for humans
    (target / "SOURCE.txt").write_text(
        f"ONNX export downloaded from Hugging Face repo {HF_REPO}\n"
        f"Embedding model identity for manifests: BAAI/bge-small-en-v1.5\n",
        encoding="utf-8",
    )
    return target


def main() -> None:
    download_model()
    print(f"Model ready at {MODEL_DIR}")


if __name__ == "__main__":
    main()
