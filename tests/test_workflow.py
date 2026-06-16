from __future__ import annotations
import json
from pathlib import Path
import pytest
from smart_clean.config import AppConfig
from smart_clean.core.workflow import execute

CSV_CONTENT = "name,age\nAlice,30\nBob,25\nAlice,30\n"


def _settings() -> AppConfig:
    return AppConfig()


def test_execute_happy_path(tmp_path):
    src = tmp_path / "data.csv"
    src.write_text(CSV_CONTENT, encoding="utf-8")
    result = execute(str(src), None, None, False, False, True, None, "text", _settings())
    assert result["source_rows"] == 3
    assert "cleaned_rows" in result
    assert "actions" in result


def test_execute_overwrite_protection(tmp_path):
    src = tmp_path / "data.csv"
    src.write_text(CSV_CONTENT, encoding="utf-8")
    # Pre-create the default output path
    (tmp_path / "data_cleaned.csv").write_text("existing")
    with pytest.raises(RuntimeError, match="Output exists"):
        execute(str(src), None, None, False, False, False, None, "text", _settings())


def test_execute_dry_run_no_file_written(tmp_path):
    src = tmp_path / "data.csv"
    src.write_text(CSV_CONTENT, encoding="utf-8")
    result = execute(str(src), None, None, False, False, True, None, "text", _settings())
    assert result["output_written"] is False
    assert not (tmp_path / "data_cleaned.csv").exists()


def test_execute_json_output(tmp_path):
    src = tmp_path / "data.csv"
    src.write_text(CSV_CONTENT, encoding="utf-8")
    out = tmp_path / "report.json"
    # dry_run=True so clean_data skips CSV write, then write_json is called
    execute(str(src), None, None, False, False, True, out, "json", _settings())
    assert out.exists()
    parsed = json.loads(out.read_text())
    assert "source_rows" in parsed


def test_execute_html_output(tmp_path):
    src = tmp_path / "data.csv"
    src.write_text(CSV_CONTENT, encoding="utf-8")
    out = tmp_path / "report.html"
    execute(str(src), None, None, False, False, True, out, "html", _settings())
    assert out.exists()
    assert "<html" in out.read_text().lower()
