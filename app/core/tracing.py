from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter, BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from fastapi import FastAPI
import logging
import sys
import os

from app.core.config import settings

logger = logging.getLogger(__name__)

def setup_tracing(app: FastAPI):
    """Setup OpenTelemetry tracing for the application."""
    if not settings.OTEL_ENABLED:
        logger.info("OpenTelemetry tracing is disabled")
        return
    
    try:
        # Create resource
        resource = Resource.create({
            "service.name": settings.PROJECT_NAME,
            "service.version": settings.VERSION,
        })
        
        # Create tracer provider
        provider = TracerProvider(resource=resource)
        
        # Configure exporter
        if settings.OTEL_EXPORTER_TYPE == "console":
            exporter = ConsoleSpanExporter(out=sys.stdout)
            provider.add_span_processor(SimpleSpanProcessor(exporter))
        elif settings.OTEL_EXPORTER_TYPE == "file":
            # Create logs directory if it doesn't exist
            log_dir = os.path.dirname(settings.OTEL_LOG_FILE)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            # Export to file
            log_file = open(settings.OTEL_LOG_FILE, 'a')
            exporter = ConsoleSpanExporter(out=log_file)
            provider.add_span_processor(SimpleSpanProcessor(exporter))
        elif settings.OTEL_EXPORTER_TYPE == "otlp":
            exporter = OTLPSpanExporter(
                endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
                insecure=True
            )
            provider.add_span_processor(BatchSpanProcessor(exporter))
        else:
            logger.warning(f"Unknown exporter type: {settings.OTEL_EXPORTER_TYPE}")
            return
        
        # Set global tracer provider
        trace.set_tracer_provider(provider)
        
        # Instrument FastAPI
        FastAPIInstrumentor.instrument_app(app)
        
        logger.info(f"OpenTelemetry tracing enabled with {settings.OTEL_EXPORTER_TYPE} exporter")
    except Exception as e:
        logger.error(f"Failed to setup tracing: {e}")

def get_tracer():
    """Get tracer instance."""
    return trace.get_tracer(__name__)
