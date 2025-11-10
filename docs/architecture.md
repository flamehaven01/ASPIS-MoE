# ASPIS-MoE Architecture

## Overview

ASPIS-MoE is designed as a lightweight, stateless gate that sits between your development/deployment pipeline and your MoE (Mixture of Experts) or multi-agent system. It provides safety and reliability checks without requiring any changes to your core model code.

## Core Components

### 1. Gate Engine (`gate.py`)

The main evaluation engine that:
- Takes metrics as input
- Evaluates rules against metrics
- Checks cost/performance thresholds
- Returns decision (allow/hold/reject) with explanation

**Key Features:**
- Stateless evaluation
- Nested metric support
- Priority-based rule execution
- Cost/performance monitoring

### 2. Rule Engine (`rules.py`)

Evaluates conditions against metrics:
- Supports simple comparison operators (`>`, `<`, `>=`, `<=`, `==`, `!=`)
- Handles nested metric paths (e.g., `eval_metrics.fail_rate`)
- Priority-based rule ordering
- Safe evaluation (no arbitrary code execution)

**Condition Syntax:**
```
<metric_path> <operator> <value>
```

Examples:
- `fail_rate > 0.02`
- `eval_metrics.accuracy < 0.95`
- `safety_violations > 0`

### 3. Configuration (`config.py`)

YAML-based configuration with three main sections:

#### Gate Rules
Define conditions that trigger actions:
```yaml
gate_rules:
  - name: "safety_check"
    condition: "safety_violations > 0"
    action: "block"
    message: "Safety violations detected"
    priority: 100
```

#### Cost/Performance Thresholds
Set acceptable ranges:
```yaml
cost_perf_thresholds:
  cost_per_1k_requests: 0.50
  max_p95_latency_ms: 200
  min_success_rate: 0.99
```

#### Research Mode
Configure experimental features:
```yaml
research:
  enabled: true
  allow_experimental: true
  expert_variants:
    - name: "experimental_v2"
      traffic_fraction: 0.05
```

## Integration Modes

### Mode 1: HTTP Sidecar

Wraps existing services with an HTTP proxy:

```
┌─────────┐      ┌─────────────────┐      ┌──────────────┐
│ Client  │─────>│ ASPIS-MoE       │─────>│ Your MoE     │
│         │      │ Sidecar (8080)  │      │ Service      │
└─────────┘      └─────────────────┘      └──────────────┘
```

**Endpoints:**
- `POST /gate/check` - Evaluate metrics only
- `POST /gate/proxy` - Evaluate and proxy to upstream
- `GET /health` - Health check
- `GET /status` - Service status

**Usage:**
```bash
python -m aspis_moe.sidecar \
  --config config/basic_gate.yaml \
  --port 8080 \
  --upstream http://your-moe-service:9000
```

### Mode 2: gRPC Filter

Intercepts gRPC calls inside your service mesh:

```python
from aspis_moe.grpc_filter import GateInterceptor
from aspis_moe import GateEngine, GateConfig

config = GateConfig.from_yaml("config/gate.yaml")
engine = GateEngine(config)
interceptor = GateInterceptor(engine)

server = grpc.server(
    futures.ThreadPoolExecutor(max_workers=10),
    interceptors=[interceptor]
)
```

Metrics are passed via gRPC metadata:
```
x-gate-metrics: {"eval_metrics": {"fail_rate": 0.01}}
```

### Mode 3: Log Sink / Offline Analysis

Analyze existing logs and metrics:

```python
from aspis_moe import GateEngine, GateConfig

config = GateConfig.from_yaml("config/gate.yaml")
engine = GateEngine(config)

# Process historical data
for log_entry in historical_logs:
    metrics = extract_metrics(log_entry)
    result = engine.evaluate(metrics)

    if result.status != "allow":
        print(f"Would have blocked: {result.trace}")
```

## Decision Flow

```
┌─────────────────────────────────────────────────────────┐
│                  Input: Metrics                         │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│         Human Approval Check (if required)              │
│         └─> Hold if not approved                        │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Evaluate All Rules                         │
│         Priority order: highest → lowest                │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│         Check Cost/Performance Thresholds               │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│            Determine Final Status                       │
│     Action precedence: Block > Hold > Allow             │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│   Output: GateResult (status, trace, warnings)          │
└─────────────────────────────────────────────────────────┘
```

## Metrics Format

### Expected Input Structure

```json
{
  "eval_metrics": {
    "accuracy": 0.95,
    "fail_rate": 0.01,
    "regression_tests_passed": 48,
    "regression_tests_failed": 2
  },
  "canary_metrics": {
    "p95_latency_ms": 120,
    "p99_latency_ms": 250,
    "error_rate": 0.005,
    "requests_per_second": 1000
  },
  "safety_checks": {
    "violations": 0,
    "red_team_pass_rate": 0.98
  },
  "cost_per_1k_requests": 0.35,
  "success_rate": 0.995,
  "human_approval": false
}
```

### Metric Flattening

The engine automatically flattens nested metrics:

```python
{
  "eval_metrics": {"fail_rate": 0.01}
}
```

Becomes accessible as:
- `eval_metrics.fail_rate` (full path)
- `fail_rate` (short form)

## Action Types

### Allow
- Deployment proceeds
- No intervention needed
- All checks passed

### Hold
- Deployment paused
- Manual review recommended
- Typically for threshold warnings

### Reject (Block)
- Deployment blocked
- Critical issues detected
- Must fix before retry

## Extension Points

### Custom Metrics Sources

```python
from aspis_moe.metrics import MetricsCollector

collector = MetricsCollector()

# Record custom metrics
collector.record_latency(latency_ms, labels={"model": "v2"})
collector.record_cost(cost, labels={"expert": "3"})

# Aggregate for gate
metrics = collector.aggregate_for_gate()
result = gate.evaluate(metrics)
```

### Custom Rule Evaluation

For complex rules beyond simple comparisons, extend the Rule class:

```python
from aspis_moe.rules import Rule

class CustomRule(Rule):
    def evaluate(self, context):
        # Custom evaluation logic
        return my_custom_check(context)
```

### Pluggable Backends

Integrate with existing observability:

```python
# Prometheus
from prometheus_client import Histogram
latency = Histogram('inference_latency', 'Inference latency')

# Datadog
from datadog import statsd
statsd.histogram('moe.latency', latency_ms)

# Use in gate
metrics = {
    "p95_latency_ms": get_p95_from_prometheus(),
    "cost_per_1k_requests": get_cost_from_datadog()
}
```

## Security Considerations

1. **No Code Execution**: Rules use safe comparison operators only
2. **Input Validation**: Metrics are validated before evaluation
3. **Rate Limiting**: Recommended for HTTP sidecar mode
4. **Authentication**: Add auth middleware in production
5. **Audit Logging**: Log all gate decisions for compliance

## Performance

- **Stateless**: No database or persistent storage required
- **Fast Evaluation**: Typical decision time < 1ms
- **Low Memory**: ~10-50MB depending on rule complexity
- **Horizontal Scaling**: Deploy multiple sidecar instances

## Best Practices

1. **Start Simple**: Begin with basic safety checks
2. **Iterate**: Add rules based on real incidents
3. **Test Configs**: Validate configs against historical data
4. **Monitor**: Track gate decision rates
5. **Document Rules**: Add clear messages to rules
6. **Version Control**: Store configs in git
7. **Review Regularly**: Update thresholds based on trends
