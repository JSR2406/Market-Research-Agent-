"""Local trusted-operator evidence tools, shared by CLI and MCP."""
import os
from pathlib import Path
from backend.core.portfolio_retrieval import Index
from backend.core.corrective_graph import build_graph
from backend.core.local_embeddings import configured_encoder
from backend.core.hybrid_retrieval import HybridIndex

def search_evidence(question: str, owner='private-workspace'):
    if not question.strip() or len(question)>2000: raise ValueError('Invalid question')
    path=Path(os.environ['SAARTHI_EVIDENCE_DB'])
    if not path.is_file(): raise ValueError('Existing evidence database required')
    db=Index(path)
    try:
        encoder=configured_encoder()
        result=build_graph(HybridIndex(db,encoder) if encoder else db).invoke({'owner':owner,'question':question})
        return {k:result[k] for k in ('status','evidence','trace')}
    finally: db.close()
