"""
HTTP sidecar server for ASPIS-MoE.

Provides HTTP endpoints to wrap existing inference services with gate checks.
"""

import argparse
import json
import logging
from typing import Dict, Any
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from urllib.parse import urlparse

from .gate import GateEngine
from .config import GateConfig


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GateHandler(BaseHTTPRequestHandler):
    """HTTP request handler for gate checks."""

    gate_engine: GateEngine = None
    upstream_url: str = None

    def do_POST(self):
        """Handle POST requests."""
        if self.path == "/gate/check":
            self._handle_gate_check()
        elif self.path == "/gate/proxy":
            self._handle_proxy_request()
        elif self.path == "/health":
            self._handle_health()
        else:
            self._send_error(404, "Not found")

    def do_GET(self):
        """Handle GET requests."""
        if self.path == "/health":
            self._handle_health()
        elif self.path == "/status":
            self._handle_status()
        else:
            self._send_error(404, "Not found")

    def _handle_gate_check(self):
        """Handle gate check request."""
        try:
            # Parse request body
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            metrics = json.loads(body.decode('utf-8'))

            # Evaluate gate
            result = self.gate_engine.evaluate(metrics)

            # Send response
            self._send_json_response(200, result.to_dict())

        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error handling gate check: {e}", exc_info=True)
            self._send_error(500, str(e))

    def _handle_proxy_request(self):
        """Handle proxied inference request with gate check."""
        try:
            # Parse request body
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))

            # Extract metrics and request
            metrics = data.get("metrics", {})
            inference_request = data.get("request", {})

            # Evaluate gate
            result = self.gate_engine.evaluate(metrics)

            if result.status != "allow":
                # Gate blocked the request
                self._send_json_response(403, {
                    "error": "Request blocked by gate",
                    "gate_result": result.to_dict()
                })
                return

            # Forward to upstream service
            if self.upstream_url:
                try:
                    response = requests.post(
                        self.upstream_url,
                        json=inference_request,
                        headers={"Content-Type": "application/json"},
                        timeout=30
                    )

                    # Return upstream response
                    self._send_json_response(
                        response.status_code,
                        {
                            "gate_result": result.to_dict(),
                            "inference_result": response.json()
                        }
                    )
                except requests.RequestException as e:
                    logger.error(f"Error forwarding request: {e}")
                    self._send_error(502, f"Upstream error: {e}")
            else:
                # No upstream configured, just return gate result
                self._send_json_response(200, {
                    "gate_result": result.to_dict(),
                    "message": "Gate passed, but no upstream service configured"
                })

        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error handling proxy request: {e}", exc_info=True)
            self._send_error(500, str(e))

    def _handle_health(self):
        """Handle health check."""
        self._send_json_response(200, {"status": "healthy"})

    def _handle_status(self):
        """Handle status request."""
        self._send_json_response(200, {
            "status": "running",
            "config": {
                "rules_count": len(self.gate_engine.config.gate_rules),
                "default_action": self.gate_engine.config.default_action,
                "upstream_url": self.upstream_url
            }
        })

    def _send_json_response(self, status_code: int, data: Dict[str, Any]):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode('utf-8'))

    def _send_error(self, status_code: int, message: str):
        """Send error response."""
        self._send_json_response(status_code, {"error": message})

    def log_message(self, format, *args):
        """Override to use logger."""
        logger.info(format % args)


def run_sidecar(config_path: str, port: int = 8080, upstream_url: str = None):
    """
    Run the HTTP sidecar server.

    Args:
        config_path: Path to gate configuration YAML file
        port: Port to listen on
        upstream_url: Optional upstream service URL to proxy to
    """
    # Load configuration
    config = GateConfig.from_yaml(config_path)
    gate_engine = GateEngine(config)

    logger.info(f"Loaded gate configuration from {config_path}")
    logger.info(f"Configured {len(config.gate_rules)} rules")

    # Set up handler class variables
    GateHandler.gate_engine = gate_engine
    GateHandler.upstream_url = upstream_url

    # Start server
    server = HTTPServer(('0.0.0.0', port), GateHandler)
    logger.info(f"ASPIS-MoE sidecar listening on port {port}")

    if upstream_url:
        logger.info(f"Proxying to upstream service: {upstream_url}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down sidecar server")
        server.shutdown()


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="ASPIS-MoE HTTP Sidecar Server"
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to gate configuration YAML file"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port to listen on (default: 8080)"
    )
    parser.add_argument(
        "--upstream",
        help="Upstream service URL to proxy to (optional)"
    )

    args = parser.parse_args()

    run_sidecar(args.config, args.port, args.upstream)


if __name__ == "__main__":
    main()
