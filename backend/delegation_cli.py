"""Run the combined MCP/A2A workflow against a separately started local A2A service."""
import argparse,asyncio,json
from opentelemetry import trace
from backend.core.telemetry import create_provider
from backend.core.delegation_graph import build_delegation_graph
from backend.mcp_client import find_evidence
from backend.a2a_client import delegate

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('question'); parser.add_argument('--trace',action='store_true'); args=parser.parse_args()
    provider=create_provider() if args.trace else None
    if provider: trace.set_tracer_provider(provider)
    try: print(json.dumps(asyncio.run(build_delegation_graph(find_evidence,delegate).ainvoke({'question':args.question})),ensure_ascii=True))
    finally:
        if provider: provider.shutdown()
if __name__=='__main__': main()
