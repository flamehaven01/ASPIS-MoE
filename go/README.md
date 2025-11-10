# ASPIS-MoE Go Implementation

This is a reference implementation of ASPIS-MoE in Go, demonstrating the core gate logic.

## Building

```bash
cd go
go build ./cmd/gate-cli
```

## Usage

```bash
# Use default example metrics
./gate-cli --config ../config/basic_gate.yaml

# Use metrics from file
./gate-cli --config ../config/basic_gate.yaml --metrics metrics.json
```

## Example Metrics File

Create a `metrics.json` file:

```json
{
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
```

## Package Structure

- `pkg/gate/` - Core gate engine and configuration
- `cmd/gate-cli/` - CLI tool for gate evaluation

## Integration

```go
import "github.com/aspis-moe/gate/pkg/gate"

// Load configuration
config, err := gate.LoadConfig("config/basic_gate.yaml")
if err != nil {
    log.Fatal(err)
}

// Create engine
engine := gate.NewEngine(config)

// Evaluate metrics
metrics := map[string]interface{}{
    "eval_metrics": map[string]interface{}{
        "fail_rate": 0.01,
    },
    "safety_checks": map[string]interface{}{
        "violations": 0,
    },
}

result := engine.Evaluate(metrics)

if result.Status == "allow" {
    // Proceed with deployment
} else {
    // Block or hold
    log.Printf("Deployment blocked: %s", result.Trace)
}
```
