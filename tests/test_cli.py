from typer.testing import CliRunner
from smart_clean.cli import app

def test_help():
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Usage" in result.output

def test_version():
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output

def test_no_input_exits_cleanly():
    result = CliRunner().invoke(app, [])
    assert result.exit_code == 0

def test_valid_csv_dry_run(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name,age\nAlice,30\n", encoding="utf-8")
    result = CliRunner().invoke(app, ["--dry-run", str(f)])
    assert result.exit_code == 0

def test_nonexistent_file_exits_error():
    result = CliRunner().invoke(app, ["/nonexistent/path.csv"])
    assert result.exit_code == 1

def test_format_json(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name,age\nAlice,30\n", encoding="utf-8")
    result = CliRunner().invoke(app, ["--dry-run", "--format", "json", str(f)])
    assert result.exit_code == 0

def test_dry_run_does_not_write_file(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name,age\nAlice,30\n", encoding="utf-8")
    CliRunner().invoke(app, ["--dry-run", str(f)])
    assert not (tmp_path / "data_cleaned.csv").exists()

def test_verbose_on_error():
    result = CliRunner().invoke(app, ["--verbose", "/nonexistent.csv"])
    assert result.exit_code == 1
