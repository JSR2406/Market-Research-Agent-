from io import BytesIO
from openpyxl import Workbook
from fastapi.testclient import TestClient
from backend.main import app

def test_spreadsheet_limits_and_zero(tmp_path,monkeypatch):
    monkeypatch.setenv('SAARTHI_EVIDENCE_TOKEN','a'*40); monkeypatch.setenv('SAARTHI_EVIDENCE_DB',str(tmp_path/'db.sqlite')); monkeypatch.delenv('SAARTHI_EMBEDDING_MODEL_DIR',raising=False)
    client=TestClient(app); headers={'Authorization':'Bearer '+'a'*40}
    def upload(w):
        buf=BytesIO(); w.save(buf); return client.post('/api/evidence/upload',headers=headers,files={'file':('test.xlsx',buf.getvalue())})
    w=Workbook(); w.active.append(['Monthly revenue',0]); assert upload(w).status_code==200
    result=client.post('/api/evidence/ask',headers=headers,json={'question':'monthly revenue'}).json(); assert 'Monthly revenue | 0' in result['evidence'][0]['excerpt']
    w.active.cell(1001,1,'overflow'); assert upload(w).status_code==422
    assert client.post('/api/evidence/upload',headers=headers,files={'file':('fake.docx',b'not a zip')}).status_code==422
