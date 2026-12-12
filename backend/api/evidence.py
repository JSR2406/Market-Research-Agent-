"""Private document evidence API; server-configured single-tenant bearer access."""
import os, secrets, uuid, zipfile, json, re, hashlib, time
from pathlib import Path
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from backend.core.portfolio_retrieval import Index
from backend.core.corrective_graph import build_graph
router = APIRouter(prefix='/api/evidence', tags=['evidence'])
bearer = HTTPBearer(auto_error=False)
MAX_BYTES = 5_000_000

def owner(auth: HTTPAuthorizationCredentials = Depends(bearer)):
    configured = os.getenv('SAARTHI_WORKSPACE_KEYS')
    if configured is not None:
        try:
            keys = json.loads(configured)
            if not isinstance(keys, dict) or not keys or len(keys)>1000: raise ValueError()
            records={}
            for k,v in keys.items():
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) or k=="private-workspace": raise ValueError()
                if isinstance(v,str):
                    if os.getenv("SAARTHI_REQUIRE_EXPIRING_KEYS")=="1": raise ValueError()
                    v={"sha256":v,"expires_at":None,"revoked":False}
                if not isinstance(v,dict) or not isinstance(v.get("sha256"),str) or not re.fullmatch(r"[a-f0-9]{64}",v["sha256"]): raise ValueError()
                expiry=v.get("expires_at")
                if expiry is not None and (type(expiry) is not int or expiry<=0): raise ValueError()
                if os.getenv("SAARTHI_REQUIRE_EXPIRING_KEYS")=="1" and expiry is None: raise ValueError()
                if type(v.get("revoked",False)) is not bool: raise ValueError()
                records[k]=v
            if len({v["sha256"] for v in records.values()})!=len(records): raise ValueError()
        except (ValueError,TypeError):
            raise HTTPException(503, 'Workspace configuration invalid')
        if not auth: raise HTTPException(401, 'Unauthorized')
        digest=hashlib.sha256(auth.credentials.encode()).hexdigest()
        matches=[k for k,v in records.items() if secrets.compare_digest(digest,v["sha256"]) and not v.get("revoked",False) and (v.get("expires_at") is None or v["expires_at"]>time.time())]
        if len(matches)!=1: raise HTTPException(401, 'Unauthorized')
        return matches[0]
    key = os.getenv('SAARTHI_EVIDENCE_TOKEN', '')
    if len(key) < 32:
        raise HTTPException(503, 'Evidence service not configured')
    if not auth or not secrets.compare_digest(auth.credentials.encode(), key.encode()):
        raise HTTPException(401, 'Unauthorized')
    return 'private-workspace'

def index():
    path = Path(os.getenv('SAARTHI_EVIDENCE_DB', 'data/private_evidence.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    return Index(path)

class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

@router.post('/upload')
def upload(file: UploadFile = File(...), tenant: str = Depends(owner)):
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, 'File too large')
    suffix = Path(file.filename or '').suffix.lower()
    try:
        if suffix in ('.docx','.xlsx'):
            with zipfile.ZipFile(BytesIO(raw)) as archive:
                entries=archive.infolist()
                if len(entries)>1000 or sum(e.file_size for e in entries)>25_000_000 or any(e.file_size>10_000_000 or e.flag_bits & 1 for e in entries):
                    raise ValueError('Office archive limits exceeded')
        if suffix == '.txt':
            pages = [raw.decode('utf-8')]
        elif suffix == '.pdf':
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(raw))
            if len(reader.pages) > 100: raise ValueError('page limit')
            pages = [p.extract_text() or '' for p in reader.pages]
        elif suffix == '.docx':
            from docx import Document
            d = Document(BytesIO(raw))
            pages = ['\n'.join(p.text for p in d.paragraphs)]
        elif suffix == '.xlsx':
            from openpyxl import load_workbook
            w = load_workbook(BytesIO(raw), read_only=True, data_only=True)
            try:
                if len(w.worksheets) > 20: raise ValueError('sheet limit')
                if any((sh.max_row or 0)>1000 or (sh.max_column or 0)>30 for sh in w.worksheets): raise ValueError('spreadsheet limits exceeded')
                pages = []
                for sh in w.worksheets:
                    sh.reset_dimensions()
                    lines=[]
                    for n,row in enumerate(sh.iter_rows(values_only=True),1):
                        if n>1000 or len(row)>30: raise ValueError('spreadsheet limits exceeded')
                        lines.append(' | '.join('' if v is None else str(v) for v in row))
                    pages.append('\n'.join(lines))
            finally: w.close()
        else:
            raise HTTPException(415, 'Only TXT, PDF, DOCX and XLSX supported')
        if sum(map(len, pages)) > 500000 or not any(p.strip() for p in pages):
            raise ValueError('empty or oversized extracted text')
    except HTTPException: raise
    except Exception: raise HTTPException(422, 'Document could not be parsed')
    doc = uuid.uuid4().hex
    db = index()
    try:
        db.put_document(tenant, doc, pages)
    finally: db.close()
    return {'document': doc, 'pages': len(pages)}

@router.post('/ask')
def ask(req: Question, tenant: str = Depends(owner)):
    db = index()
    try:
        from backend.core.local_embeddings import configured_encoder
        from backend.core.hybrid_retrieval import HybridIndex
        try:
            encoder = configured_encoder()
            retrieval = HybridIndex(db, encoder) if encoder else db
            from backend.core.corrective_rag import rewrite_keywords
            result = build_graph(retrieval, rewrite=rewrite_keywords).invoke({'owner': tenant, 'question': req.question})
        except (ValueError, ImportError, OSError):
            raise HTTPException(503, 'Retrieval configuration unavailable')
        return {k: result[k] for k in ('status','evidence','trace')}
    finally: db.close()

@router.post('/delegate')
async def delegate_evidence(req: Question, tenant: str = Depends(owner)):
    if tenant != 'private-workspace' and os.getenv('SAARTHI_ENABLE_TENANT_DELEGATION')!='1': raise HTTPException(503, 'Tenant-scoped delegation not enabled')
    from backend.core.delegation_graph import build_delegation_graph
    from backend.mcp_client import find_evidence
    from backend.a2a_client import delegate
    result=await build_delegation_graph(find_evidence if tenant=='private-workspace' else lambda q: find_evidence(q,owner=tenant),delegate if tenant=='private-workspace' else lambda q: delegate(q,owner=tenant)).ainvoke({'question':req.question})
    return {'status':result['status'],'evidence':result['primary']['evidence'],'verification_status':result['verification']['status']}

@router.post('/advisory')
async def advisory_evidence(req: Question, tenant: str = Depends(owner)):
    if tenant != 'private-workspace' and os.getenv('SAARTHI_ENABLE_TENANT_DELEGATION')!='1': raise HTTPException(503, 'Tenant-scoped delegation not enabled')
    if os.getenv('SAARTHI_ENABLE_CREW')!='1': raise HTTPException(503,'Advisory not enabled')
    from backend.core.delegation_graph import build_delegation_graph
    from backend.core.crew_graph import build_advisory_graph
    from backend.mcp_client import find_evidence
    from backend.a2a_client import delegate
    state=await build_delegation_graph(find_evidence if tenant=='private-workspace' else lambda q: find_evidence(q,owner=tenant),delegate if tenant=='private-workspace' else lambda q: delegate(q,owner=tenant)).ainvoke({'question':req.question})
    result=await build_advisory_graph().ainvoke(state)
    return {'status':result['advisory']['status'],'evidence':state['primary']['evidence'],'advisory':result['advisory']}


@router.post('/grounded')
def grounded(req: Question, tenant: str = Depends(owner)):
    """Opt-in local model; quotations only, never an eligibility decision."""
    if os.getenv('SAARTHI_ENABLE_LOCAL_GROUNDING') != '1':
        raise HTTPException(503, 'Local grounding not enabled')
    from backend.core.local_quote_model import grounded_answer
    retrieved = ask(req, tenant)
    result = grounded_answer(req.question, retrieved['evidence'])
    return {**result, 'review_required': True}

class BedrockQuestion(Question):
    allow_provider_processing: bool = False

@router.post('/bedrock/select')
def bedrock_select(req: BedrockQuestion, tenant: str = Depends(owner)):
    """Explicit consent for provider processing of retrieved workspace excerpts."""
    if not req.allow_provider_processing:
        raise HTTPException(403,'Explicit provider processing consent required')
    if os.getenv('SAARTHI_ENABLE_BEDROCK_SELECTION')!='1':
        raise HTTPException(503,'Bedrock selection not enabled')
    from backend.core.bedrock_grounded import select_evidence
    retrieved=ask(req,tenant)
    rows=retrieved['evidence'][:20]
    known={str(i):row for i,row in enumerate(rows)}
    result=select_evidence(req.question,[{'id':i,'summary':row['excerpt']} for i,row in known.items()])
    ids=result['evidence_ids']
    if any(i not in known for i in ids):raise HTTPException(503,'Invalid provider selection')
    return {'mode':result['mode'],'evidence':[known[i] for i in ids],'human_approval_required':True,'status':retrieved['status']}
