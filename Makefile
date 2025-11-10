.PHONY: help install test lint clean build-go run-sidecar docker-build

help: ## Show this help message
	@echo "ASPIS-MoE - Make targets"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Python targets
install: ## Install Python dependencies
	cd python && pip install -r requirements.txt

install-dev: ## Install Python dev dependencies
	cd python && pip install -r requirements.txt && pip install -e .

test: ## Run Python tests
	cd python && pytest tests/ -v

test-cov: ## Run Python tests with coverage
	cd python && pytest tests/ --cov=aspis_moe --cov-report=html --cov-report=term

lint: ## Lint Python code
	cd python && flake8 aspis_moe/ --max-line-length=100 --ignore=E203,W503
	cd python && black --check aspis_moe/

format: ## Format Python code
	cd python && black aspis_moe/ tests/

# Go targets
build-go: ## Build Go CLI
	cd go && go build -o bin/gate-cli ./cmd/gate-cli

test-go: ## Run Go tests
	cd go && go test ./pkg/... -v

# Run targets
run-sidecar: ## Run HTTP sidecar (requires config file)
	python -m aspis_moe.sidecar --config config/basic_gate.yaml --port 8080

run-example: ## Run basic usage example
	cd python && python examples/basic_usage.py

# Docker targets
docker-build: ## Build Docker image
	docker build -t aspis-moe:latest -f Dockerfile .

docker-run: ## Run Docker container
	docker run -p 8080:8080 -v $(PWD)/config:/config aspis-moe:latest

# Clean targets
clean: ## Clean build artifacts
	rm -rf python/build python/dist python/*.egg-info
	rm -rf python/.pytest_cache python/htmlcov python/.coverage
	rm -rf go/bin
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# All-in-one targets
all: install build-go test test-go ## Install, build, and test everything

check: lint test test-go ## Run all checks (lint and test)
