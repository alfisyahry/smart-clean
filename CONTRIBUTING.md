# Contributing

## How to Contribute

Open an issue for bugs or focused improvements. Keep changes small, documented, and covered by tests where practical.

## Development Setup

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Code Style

Prefer clear typed Python functions, practical terminal output, no hidden network behavior, and safe defaults.

## Testing

```bash
python -m compileall src
python -m pytest
```

## Pull Request Checklist

- Tests pass locally.
- Documentation is updated.
- No credentials or local configuration files are included.
- Security-sensitive behavior is defensive and explicit.

## Security Contribution Rules

Do not add offensive workflows, exploit payloads, credential collection, persistence, evasion, brute force, or unauthorized scanning behavior.
