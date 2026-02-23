# Distributed Tracing Setup

## Overview
The chatbot service implements OpenTelemetry distributed tracing to monitor request flows, performance, and errors across the system.

## Features
- **Automatic instrumentation** for FastAPI, HTTPX, Redis, and SQLAlchemy
- **Custom spans** for business logic (chat processing, LLM calls, medical queries)
- **Flexible exporters** (Console, OTLP, Jaeger)
- **Performance metrics** (latency, request counts, error rates)
- **Error tracking** with exception recording

## Configuration

### Environment Variables
```bash
OTEL_ENABLED=true                              # Enable/disable tracing
OTEL_SERVICE_NAME=chatbot-service              # Service identifier
OTEL_EXPORTER_TYPE=console                     # Exporter type: console, otlp
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317  # OTLP endpoint
```

### Exporter Options

#### 1. Console (Development)
```bash
OTEL_EXPORTER_TYPE=console
```
Prints traces to console for local debugging.

#### 2. OTLP (Production)
```bash
OTEL_EXPORTER_TYPE=otlp
OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4317
```
Exports to OpenTelemetry Collector or Jaeger.

#### 3. Jaeger Setup (Docker)
```yaml
# docker-compose.yml
services:
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - "16686:16686"  # Jaeger UI
      - "4317:4317"    # OTLP gRPC
      - "4318:4318"    # OTLP HTTP
    environment:
      - COLLECTOR_OTLP_ENABLED=true
```

Access Jaeger UI: http://localhost:16686

## Instrumented Components

### Automatic Instrumentation
- **FastAPI**: All HTTP endpoints
- **HTTPX**: External service calls
- **Redis**: Cache operations
- **SQLAlchemy**: Database queries

### Custom Spans
- `chat.process_message` - Main chat processing
- `chat.check_user_auth` - User authentication
- `chat.save_user_message` - Database persistence
- `chat.handle_medical_question` - Medical query processing
- `llm.generate_completion` - LLM API calls

## Trace Attributes

### Chat Service
- `message.length` - Message character count
- `has_token` - Authentication status
- `user.id` - User identifier
- `intent` - Detected intent (appointment, medical_question, general)

### LLM Service
- `llm.model` - Model name
- `llm.prompt_length` - Prompt size
- `llm.response_length` - Response size
- `error` - Error flag

## Usage Examples

### View Traces in Console
```bash
# Set console exporter
export OTEL_EXPORTER_TYPE=console

# Run service
python -m uvicorn app.main:app --reload

# Make requests - traces print to console
```

### View Traces in Jaeger
```bash
# Start Jaeger
docker run -d --name jaeger \
  -p 16686:16686 \
  -p 4317:4317 \
  jaegertracing/all-in-one:latest

# Configure service
export OTEL_EXPORTER_TYPE=otlp
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317

# Run service and make requests
# View traces at http://localhost:16686
```

## Testing

Run tracing tests:
```bash
# Unit tests
pytest tests/unit/test_tracing.py -v

# Integration tests
pytest tests/integration/test_tracing_integration.py -v

# All tracing tests
pytest -k tracing -v
```

## Performance Impact
- Minimal overhead (~5-10ms per request)
- Async span processing (non-blocking)
- Batch export for efficiency
- Configurable sampling rates

## Troubleshooting

### No traces appearing
1. Check `OTEL_ENABLED=true`
2. Verify exporter endpoint is reachable
3. Check logs for instrumentation errors

### High memory usage
1. Reduce batch size in span processor
2. Implement sampling (not all requests traced)
3. Use remote exporter instead of console

### Missing spans
1. Ensure all services are instrumented
2. Check trace context propagation headers
3. Verify parent-child span relationships

## Production Recommendations

1. **Use OTLP exporter** with OpenTelemetry Collector
2. **Enable sampling** (e.g., 10% of requests)
3. **Set up alerting** on error rates and latency
4. **Monitor exporter health** and backpressure
5. **Secure endpoints** with authentication
6. **Configure retention** policies for trace data

## Integration with Other Services

### Trace Context Propagation
Traces automatically propagate across services via HTTP headers:
- `traceparent` - W3C Trace Context
- `tracestate` - Vendor-specific data

### Correlation with Logs
Link traces to logs using trace IDs:
```python
from opentelemetry import trace

span = trace.get_current_span()
trace_id = span.get_span_context().trace_id
logger.info("Processing request", trace_id=trace_id)
```

## Resources
- [OpenTelemetry Python Docs](https://opentelemetry.io/docs/instrumentation/python/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
