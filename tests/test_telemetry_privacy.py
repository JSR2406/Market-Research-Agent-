import asyncio
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from backend.core.telemetry import create_provider
from backend.core import agent_execution

def test_trace_privacy(monkeypatch):
    # Test the privacy of emitted spans independently of production sampling.
    monkeypatch.setenv('OTEL_TRACES_SAMPLER', 'always_on')
    exporter=InMemorySpanExporter(); provider=create_provider(exporter)
    monkeypatch.setattr(agent_execution,'tracer',provider.get_tracer('test'))
    async def fail(q): raise RuntimeError('secret document contents')
    try:
        asyncio.run(agent_execution.bounded_call('a2a.verify',fail,'private question'))
        spans=exporter.get_finished_spans(); assert len(spans)==1
        span=spans[0]; assert span.attributes['agent.outcome']=='failed'
        assert span.attributes['agent.duration_ms']>=0
        assert 'private question' not in span.to_json(); assert 'secret document contents' not in span.to_json()
    finally: provider.shutdown()
