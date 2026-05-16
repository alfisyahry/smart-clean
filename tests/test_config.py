from pathlib import Path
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
