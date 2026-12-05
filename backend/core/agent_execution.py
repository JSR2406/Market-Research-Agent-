import asyncio,time
from opentelemetry import trace
tracer=trace.get_tracer('saarthi.delegation')
async def bounded_call(name,fn,question,timeout=30):
    start=time.monotonic()
    with tracer.start_as_current_span(name,record_exception=False,set_status_on_exception=False) as span:
        try:
            result=await asyncio.wait_for(fn(question),timeout=timeout)
            span.set_attribute('agent.outcome','success')
            return result
        except Exception as exc:
            span.set_attribute('agent.outcome','failed')
            span.set_attribute('error.type',type(exc).__name__)
            span.set_status(trace.Status(trace.StatusCode.ERROR))
            return {'status':'unavailable','evidence':[]}
        finally: span.set_attribute('agent.duration_ms',(time.monotonic()-start)*1000)
