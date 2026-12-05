"""Trusted local MCP client with bounded invocation time."""
import asyncio, os, sys, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def find_evidence(question, *, owner='private-workspace'):
    env={k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','USERPROFILE','SAARTHI_EVIDENCE_DB','SAARTHI_EMBEDDING_MODEL_DIR')}
    env['SAARTHI_MCP_OWNER']=owner
    params=StdioServerParameters(command=sys.executable,args=['-m','backend.mcp_server'],env=env)
    async with asyncio.timeout(60):
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as session:
                await session.initialize()
                tools=await session.list_tools()
                if not any(t.name=='find_evidence' for t in tools.tools): raise RuntimeError('Evidence tool unavailable')
                result=await session.call_tool('find_evidence',arguments={'question':question})
                if result.isError: raise RuntimeError('Evidence tool failed')
                payload=result.structuredContent
                if payload is None:
                    blocks=[b.text for b in result.content if b.type=='text']
                    if len(blocks)!=1: raise RuntimeError('Unexpected tool response')
                    payload=json.loads(blocks[0])
                if not isinstance(payload,dict) or payload.get('status') not in ('evidence_found','insufficient_evidence') or not isinstance(payload.get('evidence'),list):
                    raise RuntimeError('Invalid evidence response')
                return payload
