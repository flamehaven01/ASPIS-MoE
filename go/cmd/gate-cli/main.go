// Command gate-cli provides a CLI for ASPIS-MoE gate evaluation
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"os"

	"github.com/aspis-moe/gate/pkg/gate"
)

func main() {
	configPath := flag.String("config", "config/basic_gate.yaml", "Path to gate configuration")
	metricsPath := flag.String("metrics", "", "Path to metrics JSON file")
	flag.Parse()

	// Load configuration
	config, err := gate.LoadConfig(*configPath)
	if err != nil {
		log.Fatalf("Failed to load config: %v", err)
	}

	fmt.Printf("Loaded configuration from %s\n", *configPath)
	fmt.Printf("Rules: %d\n\n", len(config.GateRules))

	// Create gate engine
	engine := gate.NewEngine(config)

	// Load metrics
	var metrics map[string]interface{}
	if *metricsPath != "" {
		data, err := os.ReadFile(*metricsPath)
		if err != nil {
			log.Fatalf("Failed to read metrics file: %v", err)
		}

		if err := json.Unmarshal(data, &metrics); err != nil {
			log.Fatalf("Failed to parse metrics JSON: %v", err)
		}
	} else {
		// Use example metrics
		metrics = map[string]interface{}{
			"eval_metrics": map[string]interface{}{
				"accuracy":  0.95,
				"fail_rate": 0.01,
			},
			"canary_metrics": map[string]interface{}{
				"p95_latency_ms": 120.0,
				"error_rate":     0.005,
			},
			"safety_checks": map[string]interface{}{
				"violations": 0,
			},
		}
	}

	// Evaluate gate
	result := engine.Evaluate(metrics)

	// Print result
	fmt.Println("Gate Evaluation Result")
	fmt.Println("======================")
	fmt.Printf("Status: %s\n", result.Status)
	fmt.Printf("Trace: %s\n", result.Trace)

	if len(result.TriggeredRules) > 0 {
		fmt.Println("\nTriggered Rules:")
		for _, rule := range result.TriggeredRules {
			fmt.Printf("  - %s\n", rule)
		}
	}

	if len(result.CostPerfWarnings) > 0 {
		fmt.Println("\nCost/Performance Warnings:")
		for _, warning := range result.CostPerfWarnings {
			fmt.Printf("  ⚠ %s\n", warning)
		}
	}

	// Output as JSON
	fmt.Println("\nJSON Output:")
	jsonBytes, _ := json.MarshalIndent(result, "", "  ")
	fmt.Println(string(jsonBytes))

	// Exit with appropriate code
	if result.Status == "reject" {
		os.Exit(1)
	}
}
