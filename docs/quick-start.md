# Quick Start Guide

## Installation

### Python

```bash
cd python
pip install -r requirements.txt
```

### Go (Optional)

```bash
cd go
go mod download
go build ./cmd/gate-cli
```

## Your First Gate

### 1. Create Configuration

Create `my-gate.yaml`:

```yaml
gate_rules:
  # Block deployments with high error rates
  - name: "error_rate_check"
    condition: "error_rate > 0.01"
    action: "block"
    message: "Error rate exceeds 1%"
    priority: 10

  # Block safety violations
  - name: "safety_check"
    condition: "safety_violations > 0"
    action: "block"
    message: "Safety violations detected"
    priority: 20

cost_perf_thresholds:
  cost_per_1k_requests: 0.50
  max_p95_latency_ms: 200
  min_success_rate: 0.99

default_action: "allow"
```

### 2. Basic Usage (Python)

```python
from aspis_moe import GateEngine, GateConfig

# Load configuration
config = GateConfig.from_yaml("my-gate.yaml")
gate = GateEngine(config)

# Evaluate metrics
metrics = {
    "error_rate": 0.005,
    "safety_violations": 0,
    "p95_latency_ms": 150,
    "cost_per_1k_requests": 0.35,
    "success_rate": 0.995
}

result = gate.evaluate(metrics)

if result.status == "allow":
    print("✓ Deployment approved!")
    # Proceed with deployment
else:
    print(f"✗ Deployment blocked: {result.trace}")
    # Handle rejection
```

### 3. Run HTTP Sidecar

```bash
# Start the sidecar
python -m aspis_moe.sidecar --config my-gate.yaml --port 8080

# In another terminal, test it
curl -X POST http://localhost:8080/gate/check \
  -H "Content-Type: application/json" \
  -d '{
    "error_rate": 0.005,
    "safety_violations": 0,
    "p95_latency_ms": 150
  }'
```

## Common Use Cases

### Use Case 1: Pre-Deployment Gate

Block deployments that fail quality checks:

```python
# In your CI/CD pipeline
def pre_deployment_gate(model_version):
    # Collect metrics from tests
    test_results = run_eval_suite(model_version)

    metrics = {
        "eval_metrics": {
            "accuracy": test_results.accuracy,
            "fail_rate": test_results.fail_rate
        },
        "safety_checks": {
            "violations": run_safety_tests(model_version)
        }
    }

    result = gate.evaluate(metrics)

    if result.status != "allow":
        raise DeploymentBlockedError(result.trace)

    # Proceed with deployment
    deploy(model_version)
```

### Use Case 2: Canary Analysis

Check canary metrics before full rollout:

```python
def analyze_canary(canary_endpoint):
    # Collect metrics from canary
    metrics = {
        "canary_metrics": {
            "p95_latency_ms": get_p95_latency(canary_endpoint),
            "error_rate": get_error_rate(canary_endpoint),
        },
        "cost_per_1k_requests": calculate_cost(canary_endpoint),
        "success_rate": get_success_rate(canary_endpoint)
    }

    result = gate.evaluate(metrics)

    if result.status == "allow":
        # Proceed with full rollout
        rollout_to_production()
    elif result.status == "hold":
        # Manual review needed
        notify_oncall(result.trace)
    else:
        # Roll back canary
        rollback_canary()
```

### Use Case 3: Research Experiments

Gate experimental model variants:

```yaml
# research-gate.yaml
gate_rules:
  - name: "safety_critical"
    condition: "safety_violations > 0"
    action: "block"
    priority: 100

  - name: "latency_warning"
    condition: "p95_latency_ms > 500"
    action: "hold"
    priority: 50

research:
  enabled: true
  allow_experimental: true
  expert_variants:
    - name: "experimental_expert"
      traffic_fraction: 0.05
      max_latency_ms: 400
```

```python
def test_experimental_variant(variant_name):
    metrics = run_experiment(variant_name)

    result = gate.evaluate(metrics)

    if result.status == "allow":
        print(f"Variant {variant_name} passed gate checks")
        # Increase traffic fraction
    else:
        print(f"Variant {variant_name} failed: {result.trace}")
        # Keep at low traffic or disable
```

## Testing Your Configuration

### Validate Against Historical Data

```python
import json

# Load historical deployment metrics
with open("historical_metrics.json") as f:
    historical_data = json.load(f)

# Test gate against historical data
for deployment in historical_data:
    result = gate.evaluate(deployment["metrics"])

    # Check if gate would have caught known issues
    if deployment["had_incident"] and result.status == "allow":
        print(f"⚠ Gate would have missed incident: {deployment['id']}")
    elif not deployment["had_incident"] and result.status != "allow":
        print(f"⚠ Gate would have blocked good deployment: {deployment['id']}")
```

### Dry Run Mode

```python
# Test new rules without blocking
def dry_run_evaluate(metrics):
    result = gate.evaluate(metrics)

    # Log decision but don't block
    logger.info(f"Gate decision: {result.status} - {result.trace}")

    # Always return allow for dry run
    return "allow"
```

## Integration Patterns

### Pattern 1: CI/CD Integration

```bash
# In your CI pipeline (e.g., GitHub Actions, Jenkins)

# Run tests and collect metrics
pytest tests/ --json=test-results.json

# Evaluate gate
python scripts/check_gate.py \
  --config config/production_gate.yaml \
  --metrics test-results.json

# Exit code 0 = pass, 1 = fail
```

### Pattern 2: Kubernetes Admission Controller

```python
# Validate deployments before admission
from kubernetes import client, config
from flask import Flask, request

app = Flask(__name__)

@app.route('/validate', methods=['POST'])
def validate_deployment():
    deployment = request.json

    # Extract metrics from deployment annotations
    metrics = extract_metrics_from_annotations(deployment)

    result = gate.evaluate(metrics)

    if result.status == "allow":
        return {"allowed": True}
    else:
        return {
            "allowed": False,
            "status": {"message": result.trace}
        }
```

### Pattern 3: Gradual Rollout

```python
def gradual_rollout(new_version):
    traffic_fractions = [0.01, 0.05, 0.25, 0.50, 1.0]

    for fraction in traffic_fractions:
        # Deploy at this traffic level
        set_traffic_fraction(new_version, fraction)

        # Wait for metrics
        time.sleep(300)  # 5 minutes

        # Check gate
        metrics = collect_metrics(new_version)
        result = gate.evaluate(metrics)

        if result.status != "allow":
            # Rollback
            set_traffic_fraction(new_version, 0)
            raise RolloutFailedError(result.trace)

    print("✓ Rollout complete!")
```

## Next Steps

1. **Read the [Architecture](architecture.md)** to understand how ASPIS-MoE works
2. **Review [example configs](../config/)** for different scenarios
3. **Try the [examples](../python/examples/)** to see it in action
4. **Adapt for your use case** - fork and customize!

## Troubleshooting

### Issue: Rules not triggering

**Check:**
- Metric names match exactly (case-sensitive)
- Conditions use correct operators
- Metrics are in the correct format

**Debug:**
```python
# Print flattened metrics to see what's available
result = gate.evaluate(metrics)
print("Available metrics:", result.metrics)
```

### Issue: Cost/performance warnings

**Check:**
- Thresholds are appropriate for your use case
- Metrics are in the correct units (ms for latency, 0-1 for rates)

**Adjust:**
```yaml
cost_perf_thresholds:
  # Increase thresholds if too strict
  max_p95_latency_ms: 300  # was 200
  min_success_rate: 0.95   # was 0.99
```

### Issue: Too many false positives

**Solutions:**
1. Adjust rule priorities
2. Add more specific conditions
3. Use "hold" instead of "block" for warnings
4. Add human approval for critical rules

## Getting Help

- **Documentation**: [docs/](../docs/)
- **Examples**: [python/examples/](../python/examples/)
- **Issues**: Create an issue in your fork
