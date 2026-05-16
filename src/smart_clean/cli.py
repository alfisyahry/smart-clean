from __future__ import annotations
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from .config import AppConfig, load_config
from .core.workflow import VERSION, execute

app = typer.Typer(help="Clean messy data with transparent explanations.")
console = Console()

def version_callback(value: bool) -> None:
    if value:
        console.print("SmartClean 0.1.0")
        raise typer.Exit()

@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, input_path: Optional[str] = typer.Argument(None, help="Input file, folder, or URL."), question: Optional[str] = typer.Option(None, "--question"), target: Optional[str] = typer.Option(None, "--target"), one_hot: bool = typer.Option(False, "--one-hot"), overwrite: bool = typer.Option(False, "--overwrite"), version: bool = typer.Option(False, "--version", callback=version_callback, is_eager=True), config: Optional[Path] = typer.Option(None, "--config"), verbose: bool = typer.Option(False, "--verbose"), dry_run: bool = typer.Option(False, "--dry-run"), output: Optional[Path] = typer.Option(None, "--output"), format: str = typer.Option("text", "--format")) -> None:
    if ctx.invoked_subcommand is not None: return
    if input_path is None:
        console.print("Use --help for command options."); raise typer.Exit()
    settings = load_config(config) if config else AppConfig()
    try: result = execute(input_path, question, target, one_hot, overwrite, dry_run, output, format, settings)
    except Exception as exc:
        if verbose: console.print_exception()
        else: console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    if format == "json": console.print_json(data=result)
    else: console.print(result)

if __name__ == "__main__": app()
