from pathlib import Path
import pytest
from pydantic import ValidationError
from smart_clean.config import AppConfig, load_config

def test_default_config():
    cfg = AppConfig()
    assert cfg.offline is True
    assert cfg.redact_output is True

def test_load_json_config(tmp_path: Path):
    path = tmp_path / "config.json"
    path.write_text('{"default_format": "json", "max_file_mb": 10}', encoding="utf-8")
    cfg = load_config(path)
    assert cfg.default_format == "json"
    assert cfg.max_file_mb == 10

def test_load_plain_text_config(tmp_path: Path):
    path = tmp_path / "config.ini"
    path.write_text("offline=false\nredact_output=true\n", encoding="utf-8")
    cfg = load_config(path)
    assert cfg.offline is False
    assert cfg.redact_output is True

def test_load_config_boolean_coercion(tmp_path: Path):
    path = tmp_path / "config.ini"
    path.write_text("offline=true\nredact_output=false\n", encoding="utf-8")
    cfg = load_config(path)
    assert cfg.offline is True
    assert cfg.redact_output is False

def test_config_invalid_max_file_mb():
    with pytest.raises(ValidationError):
        AppConfig(max_file_mb=0)
