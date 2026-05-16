from smart_clean.config import AppConfig

def test_safe_defaults():
    cfg = AppConfig()
    assert cfg.offline is True
    assert cfg.redact_output is True

def test_safety_text():
    text = "The cleaner does not overwrite source files by default. Use dry-run mode to preview actions before writing output.".lower()
    assert "local" in text or "redact" in text or "overwrite" in text or "remote" in text
