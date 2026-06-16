from __future__ import annotations
from pathlib import Path
import pytest
from smart_clean.core.analyzer import phish_analyze, privacy_scan, python_audit, secret_scan


# --- secret_scan ---

def test_secret_scan_private_key(tmp_path):
    (tmp_path / "key.txt").write_text(
        "-----BEGIN RSA PRIVATE KEY-----\nABC123\n-----END RSA PRIVATE KEY-----\n"
    )
    result = secret_scan(tmp_path)
    finding = next(x for x in result["findings"] if x["type"] == "private_key")
    assert finding["risk"] == "Critical"

def test_secret_scan_token(tmp_path):
    (tmp_path / "config.env").write_text('token = "abcdefghijklmnopqr"\n')
    result = secret_scan(tmp_path)
    finding = next(x for x in result["findings"] if x["type"] == "token")
    assert finding["risk"] == "High"

def test_secret_scan_database_url(tmp_path):
    (tmp_path / "settings.txt").write_text("postgres://user:password@localhost/mydb\n")
    result = secret_scan(tmp_path)
    types = [x["type"] for x in result["findings"]]
    assert "database_url" in types

def test_secret_scan_no_secrets(tmp_path):
    (tmp_path / "clean.txt").write_text("Hello, world! No secrets here.\n")
    result = secret_scan(tmp_path)
    assert result["finding_count"] == 0

def test_secret_scan_values_are_redacted(tmp_path):
    raw = "SUPERSECRETTOKENABCDEFGH"
    (tmp_path / "config.env").write_text(f'token = "{raw}"\n')
    result = secret_scan(tmp_path)
    for finding in result["findings"]:
        assert raw not in finding["value"]


# --- privacy_scan ---

def test_privacy_scan_email(tmp_path):
    (tmp_path / "data.txt").write_text("Contact: user@example.com\n")
    result = privacy_scan(tmp_path, None)
    assert "email" in [x["type"] for x in result["findings"]]

def test_privacy_scan_phone(tmp_path):
    (tmp_path / "data.txt").write_text("Phone: 081234567890\n")
    result = privacy_scan(tmp_path, None)
    assert "phone" in [x["type"] for x in result["findings"]]

def test_privacy_scan_nik(tmp_path):
    (tmp_path / "data.txt").write_text("NIK: 3273010101900001\n")
    result = privacy_scan(tmp_path, None)
    assert "nik_like" in [x["type"] for x in result["findings"]]

def test_privacy_scan_credit_card(tmp_path):
    # 4111111111111111 is a well-known Luhn-valid test card number
    (tmp_path / "data.txt").write_text("Card: 4111111111111111\n")
    result = privacy_scan(tmp_path, None)
    assert "credit_card_like" in [x["type"] for x in result["findings"]]

def test_privacy_scan_mask_output(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "data.txt").write_text("Email: user@example.com\n")
    mask_dir = tmp_path / "masked"
    result = privacy_scan(src, mask_dir)
    assert len(result["masked_files"]) == 1
    assert "user@example.com" not in (mask_dir / "data.txt").read_text()

def test_privacy_scan_no_pii(tmp_path):
    (tmp_path / "clean.txt").write_text("Nothing sensitive here.\n")
    result = privacy_scan(tmp_path, None)
    assert result["finding_count"] == 0


# --- python_audit ---

def test_python_audit_eval(tmp_path):
    (tmp_path / "bad.py").write_text("result = eval(user_input)\n")
    result = python_audit(tmp_path)
    assert "unsafe_eval" in [x["rule"] for x in result["findings"]]

def test_python_audit_exec(tmp_path):
    (tmp_path / "bad.py").write_text("exec(code)\n")
    result = python_audit(tmp_path)
    assert "unsafe_exec" in [x["rule"] for x in result["findings"]]

def test_python_audit_subprocess_shell(tmp_path):
    (tmp_path / "bad.py").write_text(
        "import subprocess\nsubprocess.run(cmd, shell=True)\n"
    )
    result = python_audit(tmp_path)
    assert "subprocess_shell_true" in [x["rule"] for x in result["findings"]]

def test_python_audit_clean_file(tmp_path):
    (tmp_path / "clean.py").write_text("def add(a, b):\n    return a + b\n")
    result = python_audit(tmp_path)
    assert result["finding_count"] == 0

def test_python_audit_syntax_error(tmp_path):
    (tmp_path / "broken.py").write_text("def broken(\n")
    result = python_audit(tmp_path)
    assert "syntax_error" in [x["rule"] for x in result["findings"]]


# --- phish_analyze ---

def test_phish_analyze_long_url():
    long_url = "http://example.com/" + "a" * 120
    result = phish_analyze(long_url)
    assert "long_url" in [i["type"] for i in result["indicators"]]

def test_phish_analyze_punycode():
    result = phish_analyze("http://xn--pple-43d.com/login")
    assert "punycode" in [i["type"] for i in result["indicators"]]

def test_phish_analyze_brand_impersonation():
    result = phish_analyze("http://login.paypal.verify-secure.example.com/")
    assert "brand_impersonation_hint" in [i["type"] for i in result["indicators"]]

def test_phish_analyze_urgent_language():
    result = phish_analyze("Your account locked. Urgent action required.")
    assert "urgent_language" in [i["type"] for i in result["indicators"]]

def test_phish_analyze_clean_text():
    result = phish_analyze("Hello, how are you today?")
    assert result["risk_score"] == 0
    assert result["indicators"] == []
