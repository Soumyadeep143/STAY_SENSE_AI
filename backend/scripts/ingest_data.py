"""Build the optional offline FAISS file from real generated embeddings.

The checked-in placeholders are not a usable corpus. Generate embeddings first;
failed or interrupted builds must leave the previous file intact.
"""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import faiss
import numpy as np

from app.core.config import settings


def build_index_file(embeddings_path: Path, index_path: Path):
    if not embeddings_path.is_file() or not embeddings_path.stat().st_size:
        raise ValueError('No generated embeddings. Run preprocessing and embedding generation first.')
    matrix = np.load(embeddings_path, allow_pickle=False)
    if matrix.ndim != 2 or not matrix.shape[0] or not matrix.shape[1] or not np.isfinite(matrix).all():
        raise ValueError('Embeddings must be a nonempty finite matrix.')
    index = faiss.IndexFlatL2(matrix.shape[1])
    index.add(np.ascontiguousarray(matrix, dtype=np.float32))
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=index_path.parent, prefix=f'.{index_path.name}.', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        faiss.write_index(index, str(temporary))
        check = faiss.read_index(str(temporary))
        if check.d != matrix.shape[1] or check.ntotal != matrix.shape[0]:
            raise ValueError('FAISS artifact failed verification.')
        os.replace(temporary, index_path)
    finally:
        temporary.unlink(missing_ok=True)
    return index.ntotal


def ingest():
    source = Path(settings.DATA_PROCESSED_DIR) / 'embeddings.npy'
    total = build_index_file(source, Path(settings.FAISS_INDEX_PATH))
    print(f'FAISS index built and verified: {total} records')


if __name__ == '__main__':
    ingest()
