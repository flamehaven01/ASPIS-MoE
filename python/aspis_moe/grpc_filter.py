"""
gRPC filter implementation for ASPIS-MoE.

Provides gRPC interceptor for gate checks in service-to-service communication.
"""

import grpc
from typing import Callable, Any
import json
import logging

from .gate import GateEngine
from .config import GateConfig


logger = logging.getLogger(__name__)


class GateInterceptor(grpc.ServerInterceptor):
    """
    gRPC server interceptor that applies gate checks.

    This interceptor extracts metrics from request metadata and
    evaluates them against the gate before allowing the request to proceed.
    """

    def __init__(self, gate_engine: GateEngine):
        """
        Initialize the interceptor.

        Args:
            gate_engine: Configured gate engine instance
        """
        self.gate_engine = gate_engine

    def intercept_service(self, continuation: Callable, handler_call_details) -> grpc.RpcMethodHandler:
        """Intercept incoming gRPC call."""

        def gate_check_wrapper(behavior):
            """Wrap the RPC handler with gate check."""

            def wrapper(request, context):
                # Extract metrics from metadata
                metadata = dict(context.invocation_metadata())
                metrics = self._extract_metrics(metadata)

                # Evaluate gate
                result = self.gate_engine.evaluate(metrics)

                if result.status != "allow":
                    # Block the request
                    context.abort(
                        grpc.StatusCode.PERMISSION_DENIED,
                        f"Request blocked by gate: {result.trace}"
                    )
                    return

                # Add gate result to response metadata
                context.set_trailing_metadata([
                    ("x-gate-status", result.status),
                    ("x-gate-trace", result.trace)
                ])

                # Continue with original handler
                return behavior(request, context)

            return wrapper

        handler = continuation(handler_call_details)

        if handler and handler.unary_unary:
            return grpc.unary_unary_rpc_method_handler(
                gate_check_wrapper(handler.unary_unary),
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer
            )

        return handler

    def _extract_metrics(self, metadata: dict) -> dict:
        """
        Extract metrics from gRPC metadata.

        Expected metadata format:
            x-gate-metrics: JSON-encoded metrics dictionary

        Args:
            metadata: gRPC metadata dictionary

        Returns:
            Metrics dictionary
        """
        metrics_json = metadata.get("x-gate-metrics")

        if not metrics_json:
            logger.warning("No gate metrics in request metadata")
            return {}

        try:
            return json.loads(metrics_json)
        except json.JSONDecodeError:
            logger.error("Failed to parse gate metrics from metadata")
            return {}


class GateClientInterceptor(grpc.UnaryUnaryClientInterceptor):
    """
    gRPC client interceptor that adds metrics to outgoing requests.

    This allows clients to attach metrics to requests for downstream gate checks.
    """

    def __init__(self, metrics_provider: Callable[[], dict]):
        """
        Initialize the client interceptor.

        Args:
            metrics_provider: Function that returns current metrics dictionary
        """
        self.metrics_provider = metrics_provider

    def intercept_unary_unary(self, continuation, client_call_details, request):
        """Intercept outgoing unary-unary call."""

        # Get current metrics
        metrics = self.metrics_provider()

        # Add metrics to metadata
        metadata = list(client_call_details.metadata or [])
        metadata.append(("x-gate-metrics", json.dumps(metrics)))

        # Create new call details with updated metadata
        new_details = grpc.aio._call.ClientCallDetails(
            client_call_details.method,
            client_call_details.timeout,
            tuple(metadata),
            client_call_details.credentials,
            client_call_details.wait_for_ready,
            client_call_details.compression
        )

        return continuation(new_details, request)


def create_server_with_gate(
    gate_config_path: str,
    servicer,
    port: int = 50051
) -> grpc.Server:
    """
    Create a gRPC server with gate interceptor.

    Args:
        gate_config_path: Path to gate configuration YAML
        servicer: gRPC servicer instance
        port: Port to listen on

    Returns:
        Configured gRPC server
    """
    # Load gate configuration
    config = GateConfig.from_yaml(gate_config_path)
    gate_engine = GateEngine(config)

    # Create interceptor
    interceptor = GateInterceptor(gate_engine)

    # Create server
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=[interceptor]
    )

    # Add servicer
    # Note: This is generic - you'll need to add your specific servicer
    # Example: your_pb2_grpc.add_YourServiceServicer_to_server(servicer, server)

    server.add_insecure_port(f'[::]:{port}')

    logger.info(f"gRPC server with gate filter listening on port {port}")

    return server


# Example usage helper
def example_grpc_setup():
    """
    Example of how to set up gRPC server with gate.

    This is a template - adapt for your specific service.
    """
    # Server side
    config = GateConfig.from_yaml("config/gate.yaml")
    gate_engine = GateEngine(config)
    interceptor = GateInterceptor(gate_engine)

    # Create server with interceptor
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=[interceptor]
    )

    # Add your servicer
    # your_pb2_grpc.add_YourServiceServicer_to_server(
    #     YourServicer(), server
    # )

    server.add_insecure_port('[::]:50051')
    server.start()

    # Client side
    def get_current_metrics():
        """Provide current metrics for client requests."""
        return {
            "eval_metrics": {"fail_rate": 0.01},
            "canary_metrics": {"p95_latency_ms": 100}
        }

    client_interceptor = GateClientInterceptor(get_current_metrics)

    channel = grpc.insecure_channel(
        'localhost:50051',
        interceptors=[client_interceptor]
    )

    # Use channel for your client stub
    # stub = your_pb2_grpc.YourServiceStub(channel)
