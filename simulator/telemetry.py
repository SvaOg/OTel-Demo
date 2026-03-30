from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter


def init_telemetry(service_name):
    # Resource = who is sending; attached to every span and metric from this process
    resource = Resource.create({"service.name": service_name})

    # TracerProvider = factory for tracers; configured once per process
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        # BatchSpanProcessor buffers spans and sends them in bulk
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint="localhost:4317", insecure=True)
        )
    )
    trace.set_tracer_provider(tracer_provider)

    # MeterProvider = factory for meters; configured once per process
    meter_provider = MeterProvider(
        resource=resource,
        metric_readers=[
            # PeriodicExportingMetricReader pushes metrics every N milliseconds
            PeriodicExportingMetricReader(
                OTLPMetricExporter(endpoint="localhost:4317", insecure=True),
                export_interval_millis=5000,
            )
        ],
    )
    metrics.set_meter_provider(meter_provider)

    return (
        trace.get_tracer(service_name),
        metrics.get_meter(service_name),
    )