"""Offline importer: use the official public PDF, no network calls."""
import sys, json, hashlib, re
from pathlib import Path
from collections import Counter
import pdfplumber
path=Path(sys.argv[1])
raw=path.read_bytes()
rows=[]
with pdfplumber.open(path) as pdf:
    for page_no,p in enumerate(pdf.pages,1):
        for table in p.extract_tables():
            for row in table:
                if len(row)!=6 or not row[0] or not re.fullmatch(r'\d+',row[0].strip()): continue
                clean=lambda s: " ".join((s or "").split())
                n,state,district,product,category,sector=map(clean,row)
                rows.append(dict(row=int(n),page=page_no,state=state,district=district,product=product,category=category,sector=sector))
    pages=len(pdf.pages)
assert [r["row"] for r in rows]==list(range(1,1244)), "Unexpected missing/duplicate source rows"
assert all(all(r[k] for k in ("state","district","product","category","sector")) for r in rows)
meta={"title":"V33 - ODOP Product List - 31st December, 2025","source":"https://static.investindia.gov.in/s3fs-public/2026-02/odop_product_list.pdf","publisher":"DPIIT / Invest India","asOf":"2025-12-31","sha256":hashlib.sha256(raw).hexdigest(),"sourcePages":pages,"records":len(rows),"districtKeys":len({(r["state"],r["district"]) for r in rows}),"states":len({r["state"] for r in rows}),"categories":dict(Counter(r["category"] for r in rows)),"sectors":dict(Counter(r["sector"] for r in rows))}
print(json.dumps(meta,indent=2))
Path("lib/data/odop-v33.json").write_text(json.dumps({"meta":meta,"rows":rows},ensure_ascii=False,separators=(",",":"))+"\n")
