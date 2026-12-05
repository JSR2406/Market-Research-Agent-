from io import BytesIO
from fastapi.testclient import TestClient
from backend.main import app
from docx import Document
from openpyxl import Workbook

def test_office_uploads(monkeypatch,tmp_path):
    monkeypatch.setenv('SAARTHI_EVIDENCE_TOKEN','t'*40)
    monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'office.db'))
    c=TestClient(app); h={'Authorization':'Bearer '+'t'*40}
    d=Document(); d.add_paragraph('Working capital requirement 25000 rupees'); b=BytesIO(); d.save(b)
    r=c.post('/api/evidence/upload',headers=h,files={'file':('plan.docx',b.getvalue())}); assert r.status_code==200,r.text
    w=Workbook(); w.active.append(['Monthly revenue',45000]); b=BytesIO(); w.save(b); w.close()
    r=c.post('/api/evidence/upload',headers=h,files={'file':('sales.xlsx',b.getvalue())}); assert r.status_code==200,r.text
    r=c.post('/api/evidence/ask',headers=h,json={'question':'monthly revenue'}); assert r.status_code==200; assert any('45000' in e['excerpt'] for e in r.json()['evidence'])
