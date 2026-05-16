# Security Policy

## Security Policy

This project accepts responsible vulnerability reports for issues that affect local processing, report safety, or dependency handling.

## Defensive-Use Statement

SmartClean is intended for authorized, defensive, and local workflows only.

## Data Handling

The default workflow processes local inputs and writes reports only when requested.

## Secrets Handling

Do not place real credentials in examples, tests, or issue reports. Redact values before sharing diagnostics.

## Reporting Vulnerabilities

Open a private security advisory or contact the maintainer with a minimal, redacted reproduction.

## Safe Usage Guidelines

- Run on authorized files only.
- Prefer `--dry-run` before producing changed outputs.
- Do not paste sensitive report contents into public issue trackers.

## Known Risks

Pattern-based checks can produce false positives and false negatives. Large files may require tuning.
