"""Loopback-only A2A evidence service for trusted local development."""
import asyncio,json,os,secrets,re
from contextvars import ContextVar
request_owner=ContextVar('request_owner',default='private-workspace')
from starlette.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.agent_execution import AgentExecutor
from a2a.utils import new_agent_text_message
from backend.a2a_verifier import agent_card,verify
class Executor(AgentExecutor):
    async def execute(self,context,event_queue):
        question=context.get_user_input()
        owner=request_owner.get()
        result=await asyncio.to_thread(verify,question) if owner=='private-workspace' else await asyncio.to_thread(verify,question,owner)
        await event_queue.enqueue_event(new_agent_text_message(json.dumps(result),context_id=context.context_id))
    async def cancel(self,context,event_queue):
        raise NotImplementedError('Immediate message response; no cancellable task')
def create_app():
    handler=DefaultRequestHandler(agent_executor=Executor(),task_store=InMemoryTaskStore())
    app=A2AStarletteApplication(agent_card=agent_card(),http_handler=handler,max_content_length=16384).build()
    async def authorize(request,call_next):
        token=os.getenv('SAARTHI_A2A_TOKEN','')
        if len(token)<32: return JSONResponse({'error':'Service not configured'},status_code=503)
        if not secrets.compare_digest(request.headers.get('authorization','').encode(),('Bearer '+token).encode()):
            return JSONResponse({'error':'Unauthorized'},status_code=401)
        owner=request.headers.get('x-saarthi-owner','private-workspace')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',owner): return JSONResponse({'error':'Invalid workspace'},status_code=400)
        marker=request_owner.set(owner)
        try: return await call_next(request)
        finally: request_owner.reset(marker)
    app.add_middleware(BaseHTTPMiddleware,dispatch=authorize)
    return app
if __name__=='__main__':
    import uvicorn
    uvicorn.run(create_app(),host='127.0.0.1',port=8011)
