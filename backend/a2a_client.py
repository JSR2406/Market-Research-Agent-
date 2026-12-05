import json,uuid,httpx,os
async def delegate(question,transport=None,*,owner='private-workspace'):
    if not question.strip() or len(question)>2000: raise ValueError('Invalid question')
    token=os.getenv('SAARTHI_A2A_TOKEN','')
    if len(token)<32: raise ValueError('A2A credentials not configured')
    async with httpx.AsyncClient(headers={'Authorization':'Bearer '+token,'X-Saarthi-Owner':owner},base_url='http://127.0.0.1:8011',transport=transport,timeout=30,trust_env=False) as client:
        card=await client.get('/.well-known/agent-card.json'); card.raise_for_status()
        if not any(s['id']=='verify-evidence' for s in card.json()['skills']): raise RuntimeError('Verification skill missing')
        rid=uuid.uuid4().hex
        response=await client.post('/',json={'jsonrpc':'2.0','id':rid,'method':'message/send','params':{'message':{'kind':'message','messageId':rid,'role':'user','parts':[{'kind':'text','text':question}]}}}); response.raise_for_status()
        body=response.json()
        if body.get('id')!=rid or 'error' in body: raise RuntimeError('A2A request failed')
        result=json.loads(body['result']['parts'][0]['text'])
        if result.get('status') not in ('evidence_found','insufficient_evidence') or not isinstance(result.get('evidence'),list): raise RuntimeError('Invalid verification response')
        return result
