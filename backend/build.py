"""Runs once while Vercel builds the API: puts the search model next to the code.

A running Vercel function cannot save files, so it could not download the model itself.
"""

import shutil
import tempfile
from pathlib import Path

from fastembed import TextEmbedding

from policypadho.settings import EMBEDDING_MODEL, MODEL_COPY

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    TextEmbedding(EMBEDDING_MODEL, cache_dir=folder)
    model = next(Path(folder).glob("models--*/snapshots/*"))
    shutil.rmtree(MODEL_COPY, ignore_errors=True)
    shutil.copytree(model, MODEL_COPY)  # real files instead of links
print("Search model saved:", sorted(f.name for f in MODEL_COPY.iterdir()))
