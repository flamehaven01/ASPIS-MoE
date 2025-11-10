# Contributing to ASPIS-MoE

Thank you for your interest in contributing to ASPIS-MoE! This is a reference implementation designed to be forked and adapted for specific use cases.

## Philosophy

ASPIS-MoE is intentionally:
- **Simple**: Easy to understand and modify
- **Lightweight**: Minimal dependencies
- **Flexible**: Designed to be forked and customized
- **Safe**: No arbitrary code execution

## Development Setup

### Python

```bash
cd python
pip install -r requirements.txt
pip install -e .  # Install in development mode
```

### Go

```bash
cd go
go mod download
```

## Running Tests

### Python Tests

```bash
cd python
pytest tests/ -v
```

With coverage:
```bash
pytest tests/ -v --cov=aspis_moe --cov-report=html
```

### Go Tests

```bash
cd go
go test ./pkg/... -v
```

## Code Style

### Python

We use:
- **black** for formatting
- **flake8** for linting

```bash
# Format code
black aspis_moe/

# Check linting
flake8 aspis_moe/ --max-line-length=100
```

### Go

We use standard Go formatting:

```bash
go fmt ./...
go vet ./...
```

## Adding New Features

### Adding a New Rule Operator

1. Update `rules.py` to handle new operator
2. Add tests in `tests/test_rules.py`
3. Document in `docs/architecture.md`

Example:
```python
# In rules.py
def _compare(self, left, operator, right):
    # ... existing operators ...
    elif operator == 'contains':
        return str(right) in str(left)
```

### Adding New Configuration Options

1. Update `config.py` data classes
2. Update YAML parsing in `from_dict()`
3. Add example in `config/` directory
4. Document in README and quick-start guide

### Adding New Integration Modes

1. Create new module (e.g., `kafka_consumer.py`)
2. Import and use `GateEngine`
3. Add example usage
4. Document integration pattern

## Testing Guidelines

1. **Unit Tests**: Test individual components in isolation
2. **Integration Tests**: Test components working together
3. **Example Tests**: Ensure examples run without errors
4. **Config Tests**: Validate configuration parsing

### Writing Good Tests

```python
def test_descriptive_name(self):
    """Test that [specific behavior] works correctly."""
    # Arrange
    config = create_test_config()
    gate = GateEngine(config)

    # Act
    result = gate.evaluate(test_metrics)

    # Assert
    assert result.status == "expected_status"
    assert "expected message" in result.trace
```

## Documentation

When adding features, update:

1. **README.md** - If it affects basic usage
2. **docs/architecture.md** - If it changes core design
3. **docs/quick-start.md** - If it adds new use cases
4. **Inline comments** - For complex logic
5. **Docstrings** - For all public functions/classes

## Submitting Changes

Since this is a reference implementation designed for forking:

1. **Fork the repository** for your specific use case
2. **Make changes** that fit your needs
3. **Share back** (optional) via issues or discussions if you've:
   - Found bugs in the reference implementation
   - Have suggestions for improvements
   - Built interesting extensions worth sharing

## Code Review Checklist

Before considering changes ready:

- [ ] Tests pass locally
- [ ] Code follows style guidelines
- [ ] New features have tests
- [ ] Documentation updated
- [ ] Examples still work
- [ ] No breaking changes to API (or documented)

## Common Customizations

Here are common ways people customize ASPIS-MoE:

### 1. Custom Metrics Sources

```python
# Integrate with your metrics backend
class PrometheusMetricsCollector(MetricsCollector):
    def aggregate_for_gate(self):
        # Query Prometheus
        return fetch_from_prometheus()
```

### 2. Custom Rule Types

```python
# Add domain-specific rules
class ModelQualityRule(Rule):
    def evaluate(self, context):
        # Custom ML model quality checks
        return check_model_quality(context)
```

### 3. Integration with Existing Systems

```python
# Integrate with your deployment system
def deploy_with_gate(version):
    metrics = collect_metrics(version)
    result = gate.evaluate(metrics)

    if result.status == "allow":
        your_deployment_system.deploy(version)
    else:
        your_alerting_system.notify(result.trace)
```

## Getting Help

- **Documentation**: Check the `docs/` directory
- **Examples**: Review `python/examples/` for usage patterns
- **Issues**: Create an issue for bugs or questions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
