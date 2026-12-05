"""Optional local embedding model. No automatic downloads or external document transmission."""
import os
from functools import lru_cache
from pathlib import Path
@lru_cache(maxsize=1)
def load_model(path):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(path,device='cpu',local_files_only=True,trust_remote_code=False)
def configured_encoder():
    path=os.getenv('SAARTHI_EMBEDDING_MODEL_DIR')
    if not path: return None
    if not Path(path).is_dir(): raise ValueError('Local embedding model directory missing')
    model=load_model(path)
    return lambda texts: model.encode(texts,batch_size=8,normalize_embeddings=True,show_progress_bar=False)
