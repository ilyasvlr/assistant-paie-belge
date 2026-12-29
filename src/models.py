"""Les deux petits modèles de recherche, multilingues et sous licence libre."""

from collections.abc import Iterable
from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding
from fastembed.common.model_description import ModelSource, PoolingType
from fastembed.rerank.cross_encoder import TextCrossEncoder

EMBED_MODEL = "intfloat/multilingual-e5-small"  # MIT
RERANK_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # Apache 2.0
THREADS = 4  # laisse des cœurs libres pour le reste de la machine


@lru_cache(maxsize=1)
def embedder() -> TextEmbedding:
    TextEmbedding.add_custom_model(
        model=EMBED_MODEL,
        pooling=PoolingType.MEAN,
        normalization=True,
        sources=ModelSource(hf=EMBED_MODEL),
        dim=384,
        model_file="onnx/model.onnx",
    )
    return TextEmbedding(EMBED_MODEL, threads=THREADS)


@lru_cache(maxsize=1)
def reranker() -> TextCrossEncoder:
    TextCrossEncoder.add_custom_model(
        model=RERANK_MODEL,
        sources=ModelSource(hf=RERANK_MODEL),
        model_file="onnx/model_qint8_arm64.onnx",
    )
    return TextCrossEncoder(RERANK_MODEL, threads=THREADS)


def embed(texts: Iterable[str], kind: str) -> np.ndarray:
    """E5 a été entraîné avec ces préfixes : `query` pour une question, `passage` pour un texte."""
    vectors = embedder().embed([f"{kind}: {text}" for text in texts], batch_size=16)
    return np.asarray(list(vectors), dtype=np.float32)
