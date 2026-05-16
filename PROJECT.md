# SmartClean Project Notes

## Problem Statement

The cleaner does not overwrite source files by default. Use dry-run mode to preview actions before writing output.

## Target Users

Developers, data analysts, system administrators, DevOps engineers, and security learners who want transparent local tools.

## Core Workflow

1. Provide an input file, folder, or URL depending on the tool.
2. Run `smart-clean` with the desired output options.
3. Review terminal output or exported JSON/HTML reports.
4. Apply any recommended action manually after review.

## Main Command

```bash
smart-clean --help
```

## Architecture Overview

- `cli.py` defines the Typer command surface.
- `config.py` validates runtime settings.
- `core/analyzer.py` contains workflow logic.
- `core/workflow.py` handles output routing.

## Folder Structure

The repository follows a standard `src/` package layout with documentation, examples, tests, and assets placeholders.

## Important Files

- `README.md`: user-facing overview and examples.
- `SECURITY.md`: safety policy and reporting guidance.
- `docs/usage.md`: practical usage notes.
- `.env.example`: safe dummy environment file.

## Data Handling

Processing is local by default. Output files are written only when the user supplies an output path or selects a workflow that explicitly creates a safe copy.

## Security Model

The cleaner does not overwrite source files by default. Use dry-run mode to preview actions before writing output.

## Known Limitations

- MVP scope favors simple, inspectable behavior.
- Optional dependencies may be needed for non-CSV formats.
- Reports should be reviewed before operational use.

## Future Development Ideas

See `docs/roadmap.md`.

## Maintenance Notes

Keep dependencies current, preserve safe defaults, and add tests when new workflow behavior is introduced.
