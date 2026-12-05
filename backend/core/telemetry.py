"""Opt-in local console telemetry for trusted CLI operators."""
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor,ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
import sys

def create_provider(exporter=None):
    provider=TracerProvider(resource=Resource.create({'service.name':'saarthi-delegation'}))
    provider.add_span_processor(SimpleSpanProcessor(exporter or ConsoleSpanExporter(out=sys.stderr)))
    return provider
