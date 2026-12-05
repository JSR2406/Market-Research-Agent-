from a2a.types import AgentCard, AgentSkill, AgentCapabilities
from backend.core.evidence_tools import search_evidence

def agent_card(url='http://127.0.0.1:8011/'):
    return AgentCard(name='Saarthi Evidence Verifier',description='Independent retrieval of supporting workspace evidence',url=url,version='0.1.0',capabilities=AgentCapabilities(streaming=False),default_input_modes=['text/plain'],default_output_modes=['application/json'],skills=[AgentSkill(id='verify-evidence',name='Evidence lookup',description='Find excerpts supporting a question; not a factual entailment judge',tags=['evidence','verification'])])

def verify(question, owner='private-workspace'):
    result=search_evidence(question) if owner=='private-workspace' else search_evidence(question,owner=owner)
    return {'status':result['status'],'evidence':result['evidence'],'method':'retrieval_only'}
