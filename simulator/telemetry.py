from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter


def init_telemetry(service_name, extra_attributes=None):
    attrs = {"service.name": service_name}
    if extra_attributes:
        attrs.update(extra_attributes)

    # Resource = who is sending; all attributes here appear on every signal
    resource = Resource.create(attrs)

    # TracerProvider = factory for tracers; configured once per process
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint="localhost:4317", insecure=True))
    )
    # MeterProvider = factory for meters; configured once per process
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[
            PeriodicExportingMetricReader(
                OTLPMetricExporter(endpoint="localhost:4317", insecure=True),
                export_interval_millis=5000,
            )
        ],
    )

    # Get tracer/meter directly from their providers — not from the global.
    # The OTel SDK rejects set_tracer_provider / set_meter_provider after the
    # first call, so using the global getters would give every device the same
    # provider (device-001's). Going directly guarantees each device's signals
    # carry its own Resource attributes.
    return (
        tracer_provider.get_tracer(service_name),
        meter_provider.get_meter(service_name),
    )
