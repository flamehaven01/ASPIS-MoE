# ASPIS-MoE

**Sidecar-style control layer for CAR-MoE / MCU-like architectures — no model surgery, only better gates.**

## Mission

Provide a lightweight safety & reliability shell around MoE / multi-agent pipelines without touching core model code.

## Features

- **Pre-rollout Gate**: Block unsafe or low-quality deployments based on eval metrics, canary metrics, safety checks, and optional human approval
- **Cost-Performance Monitoring**: Track and alert on infrastructure cost, latency, and success rates
- **Multiple Integration Modes**: HTTP sidecar, gRPC filter, or log sink for offline evaluation
- **Research-Friendly**: Support for expert variants, ablation studies, and safety policy experiments
- **Zero Model Surgery**: Drop-in integration with existing inference pipelines
- **Stateless Design**: Easy to scale and deploy

## Quick Start

### Installation

```bash
# Python implementation
pip install -r requirements.txt

# Go implementation (optional)
cd go && go mod download
```

### Basic Usage

```python
from aspis_moe import GateEngine, GateConfig

# Load configuration
config = GateConfig.from_yaml("config/basic_gate.yaml")

# Initialize gate
gate = GateEngine(config)

# Check if deployment should proceed
result = gate.evaluate({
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
})

if result.status == "allow":
    print("✓ Deployment approved")
else:
    print(f"✗ Deployment blocked: {result.trace}")
```

### HTTP Sidecar Mode

```bash
# Start the sidecar server
python -m aspis_moe.sidecar --config config/basic_gate.yaml --port 8080

# Wrap your existing inference endpoint
curl -X POST http://localhost:8080/gate/check \
  -H "Content-Type: application/json" \
  -d @metrics.json
```

## Integration Modes

### 1. Sidecar HTTP
Wrap existing inference endpoints with a lightweight HTTP proxy:
```
[Client] → [ASPIS-MoE Sidecar] → [Your MoE Service]
```

### 2. gRPC Filter
Intercept calls inside your cluster:
```
[Service A] → [ASPIS-MoE Filter] → [Service B]
```

### 3. Log Sink Only
Offline evaluation on existing logs:
```
[Your Logs] → [ASPIS-MoE Analyzer] → [Reports]
```

## Configuration

ASPIS-MoE uses simple YAML configuration files:

```yaml
gate_rules:
  - name: "eval_quality_check"
    condition: "eval_fail_rate > 0.02"
    action: "block"

  - name: "safety_violations"
    condition: "safety_violations > 0"
    action: "block"

  - name: "high_latency_alert"
    condition: "p95_latency_ms > 200"
    action: "hold"
    message: "Latency exceeds threshold, review required"

cost_perf_thresholds:
  cost_per_1k_requests: 0.50
  max_p95_latency_ms: 200
  min_success_rate: 0.99
```

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   ASPIS-MoE Gate                    │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌──────────────┐  ┌──────────────┐               │
│  │ Eval Metrics │  │   Canary     │               │
│  │   Checker    │  │   Metrics    │               │
│  └──────────────┘  └──────────────┘               │
│         ↓                  ↓                        │
│  ┌──────────────┐  ┌──────────────┐               │
│  │   Safety     │  │    Human     │               │
│  │   Checker    │  │   Approval   │               │
│  └──────────────┘  └──────────────┘               │
│         ↓                  ↓                        │
│  ┌─────────────────────────────────────┐          │
│  │        Rule Engine                   │          │
│  │  (Evaluate conditions & compute      │          │
│  │   allow/hold/reject decision)        │          │
│  └─────────────────────────────────────┘          │
│                    ↓                                │
│  ┌─────────────────────────────────────┐          │
│  │     Decision: allow | hold | reject │          │
│  │     Trace: explanation              │          │
│  └─────────────────────────────────────┘          │
└─────────────────────────────────────────────────────┘
```

## Project Structure

```
aspis-moe/
├── python/
│   ├── aspis_moe/
│   │   ├── __init__.py
│   │   ├── gate.py              # Core gate engine
│   │   ├── rules.py             # Rule evaluation logic
│   │   ├── config.py            # Configuration management
│   │   ├── metrics.py           # Metrics collection
│   │   ├── sidecar.py           # HTTP sidecar server
│   │   └── grpc_filter.py       # gRPC filter implementation
│   ├── tests/
│   └── examples/
├── go/
│   ├── cmd/
│   ├── pkg/
│   └── go.mod
├── config/
│   ├── basic_gate.yaml
│   ├── research_gate.yaml
│   └── production_gate.yaml
└── docs/
```

## Use Cases

### 1. Pre-rollout Safety Gate
Block deployments that fail quality or safety checks:
```python
gate.evaluate({
    "eval_metrics": {"fail_rate": 0.03},  # Too high!
    "safety_checks": {"violations": 0}
})
# → Result: "reject", reason: "eval_fail_rate > 0.02"
```

### 2. Cost-Performance Monitoring
Alert when experimental branches degrade reliability:
```python
gate.evaluate({
    "cost_per_1k_requests": 0.75,  # Above threshold
    "p95_latency_ms": 250,         # Above threshold
    "success_rate": 0.97           # Below threshold
})
# → Result: "hold", reason: "Multiple thresholds exceeded"
```

### 3. Research Workflows
Test new expert variants safely:
```yaml
research_mode:
  enabled: true
  expert_variants:
    - name: "experimental_expert_v2"
      traffic_fraction: 0.05
      max_latency_ms: 150
```

## Design Principles

1. **No Model Surgery**: ASPIS-MoE never touches your core model code
2. **Stateless**: Easy to scale horizontally
3. **Drop-in**: Works with existing infrastructure and observability
4. **Simple Config**: Typical configs under ~50 lines, no complex DSL
5. **Pluggable**: Bring your own metrics sources and backends

## Contributing

This is a reference implementation designed to be forked and adapted locally. Feel free to customize for your specific needs.

## License

MIT License - See LICENSE file for details

## Citation

If you use ASPIS-MoE in your research, please cite:

```bibtex
@software{aspis_moe,
  title = {ASPIS-MoE: Sidecar-style Control Layer for MoE Architectures},
  year = {2025},
  url = {https://github.com/yourusername/aspis-moe}
}
```

<!-- asdp:status:start -->
### Investor-ASDP Status
- Ω: **0.8448** (Review)
- Integrity/Resonance/Stability: 1.0/0.4533/0.8472
- Coverage: 0.4533
- SAST High: 0 | Secrets: 0 | Vulns High: 0
<!-- asdp:status:end -->


