"""Text -> 384 numbers that represent its meaning. Similar meanings get similar numbers."""

from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from .clauses import Chunk
from .settings import EMBEDDING_MODEL, MODEL_CACHE, MODEL_COPY


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    # Loaded once and reused. The first run downloads the model, unless build.py already did.
    if MODEL_COPY.is_dir():
        # cache_dir too: otherwise a cache folder is created, which Vercel does not allow.
        folder = str(MODEL_COPY)
        return TextEmbedding(EMBEDDING_MODEL, cache_dir=folder, specific_model_path=folder)
    return TextEmbedding(EMBEDDING_MODEL, cache_dir=str(MODEL_CACHE))


@lru_cache(maxsize=1)
def known_words() -> set[str]:
    """The common English words that the model knows."""
    return {w for w in _model().model.tokenizer.get_vocab() if len(w) > 2 and w.isalpha()}


def embed_chunks(chunks: list[Chunk]) -> list[np.ndarray]:
    # The heading goes in too: "Excl. 04" alone says little, "Waiting periods" says a lot.
    # Small batches: a batch is as slow as its longest text, so big ones waste time.
    return list(_model().embed([f"{c.heading}\n{c.text}" for c in chunks], batch_size=8))


def embed_query(text: str) -> np.ndarray:
    return next(iter(_model().query_embed(text)))
