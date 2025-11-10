"""
Example client for ASPIS-MoE HTTP sidecar.

Demonstrates how to call the sidecar endpoints.
"""

import requests
import json


def check_gate(metrics: dict, sidecar_url: str = "http://localhost:8080"):
    """
    Send metrics to gate for evaluation.

    Args:
        metrics: Dictionary of metrics to evaluate
        sidecar_url: URL of the sidecar service

    Returns:
        Gate evaluation result
    """
    response = requests.post(
        f"{sidecar_url}/gate/check",
        json=metrics,
        headers={"Content-Type": "application/json"}
    )

    response.raise_for_status()
    return response.json()


def proxy_request(metrics: dict, inference_request: dict, sidecar_url: str = "http://localhost:8080"):
    """
    Send request through sidecar proxy with gate check.

    Args:
        metrics: Dictionary of metrics for gate evaluation
        inference_request: The actual inference request to proxy
        sidecar_url: URL of the sidecar service

    Returns:
        Combined gate result and inference response
    """
    payload = {
        "metrics": metrics,
        "request": inference_request
    }

    response = requests.post(
        f"{sidecar_url}/gate/proxy",
        json=payload,
        headers={"Content-Type": "application/json"}
    )

    if response.status_code == 403:
        # Request was blocked by gate
        result = response.json()
        print(f"Request blocked: {result['gate_result']['trace']}")
        return result

    response.raise_for_status()
    return response.json()


def example_gate_check():
    """Example of checking gate without proxying."""
    print("=" * 60)
    print("Example: Gate Check")
    print("=" * 60)

    metrics = {
        "eval_metrics": {
            "accuracy": 0.95,
            "fail_rate": 0.01
        },
        "canary_metrics": {
            "p95_latency_ms": 120,
            "error_rate": 0.005
        },
        "safety_checks": {
            "violations": 0
        }
    }

    print("\nSending metrics to gate...")
    print(json.dumps(metrics, indent=2))

    try:
        result = check_gate(metrics)
        print(f"\n✓ Gate result: {result['status']}")
        print(f"  Trace: {result['trace']}")
    except requests.RequestException as e:
        print(f"\n✗ Error: {e}")
        print("  Make sure sidecar is running: python -m aspis_moe.sidecar --config config/basic_gate.yaml")


def example_proxy_request():
    """Example of proxying request through gate."""
    print("\n" + "=" * 60)
    print("Example: Proxy Request")
    print("=" * 60)

    metrics = {
        "eval_metrics": {"fail_rate": 0.01},
        "safety_checks": {"violations": 0}
    }

    inference_request = {
        "model": "moe-v2",
        "input": "What is the meaning of life?",
        "temperature": 0.7
    }

    print("\nSending request through sidecar proxy...")

    try:
        result = proxy_request(metrics, inference_request)
        print(f"\n✓ Gate status: {result['gate_result']['status']}")
        print(f"  Message: {result['message']}")
    except requests.RequestException as e:
        print(f"\n✗ Error: {e}")


if __name__ == "__main__":
    example_gate_check()
    example_proxy_request()
