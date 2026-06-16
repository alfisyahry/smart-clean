from __future__ import annotations
from pathlib import Path
import pytest
from smart_clean.core.analyzer import (
    auto_profile,
    clean_data,
    infer_columns,
    iter_files,
    luhn,
    numeric_values,
    profile,
    redact,
)

CSV_CONTENT = "name,age\nAlice,30\n Alice ,30\nBob,25\nAlice,30\n"


# --- redact ---

def test_redact_short_value():
    # len("hello") = 5, keep*2 = 8 → redacted
    assert redact("hello") == "[redacted]"

def test_redact_at_boundary():
    # len = keep*2 = 8 → still redacted
    assert redact("12345678") == "[redacted]"

def test_redact_long_value():
    result = redact("abcdefghijklmnop")
    assert result.startswith("abcd")
    assert result.endswith("mnop")
    assert "[redacted]" in result


# --- luhn ---

def test_luhn_valid_visa():
    assert luhn("4111111111111111") is True

def test_luhn_invalid_number():
    assert luhn("1234567890123456") is False

def test_luhn_too_short():
    assert luhn("123456789012") is False  # 12 digits, below minimum of 13

def test_luhn_with_dashes():
    assert luhn("4111-1111-1111-1111") is True


# --- infer_columns ---

def test_infer_columns_all_numeric():
    rows = [{"val": "1"}, {"val": "2"}, {"val": "3"}]
    assert infer_columns(rows)["val"] == "numeric"

def test_infer_columns_all_text():
    rows = [{"name": "Alice"}, {"name": "Bob"}]
    assert infer_columns(rows)["name"] == "text"

def test_infer_columns_above_threshold():
    # 8 numeric, 2 text → 80% → numeric
    rows = [{"x": str(i)} for i in range(8)] + [{"x": "foo"}, {"x": "bar"}]
    assert infer_columns(rows)["x"] == "numeric"

def test_infer_columns_below_threshold():
    # 7 numeric, 3 text → 70% → text
    rows = [{"x": str(i)} for i in range(7)] + [{"x": "foo"}, {"x": "bar"}, {"x": "baz"}]
    assert infer_columns(rows)["x"] == "text"

def test_infer_columns_empty_rows():
    assert infer_columns([]) == {}


# --- numeric_values ---

def test_numeric_values_mixed():
    rows = [{"n": "1.5"}, {"n": "abc"}, {"n": "3.0"}, {"n": ""}]
    assert numeric_values(rows, "n") == [1.5, 3.0]

def test_numeric_values_all_invalid():
    rows = [{"n": "abc"}, {"n": ""}]
    assert numeric_values(rows, "n") == []


# --- profile ---

def test_profile_row_count():
    rows = [{"a": "1"}, {"a": "2"}, {"a": "3"}]
    assert profile(rows)["row_count"] == 3

def test_profile_missing_values():
    rows = [
        {"a": ""},
        {"a": "NA"},
        {"a": "null"},
        {"a": "None"},
        {"a": "real"},
    ]
    assert profile(rows)["missing_values"]["a"] == 4

def test_profile_numeric_summary():
    rows = [{"n": "1"}, {"n": "2"}, {"n": "3"}]
    summary = profile(rows)["summary"]["n"]
    assert summary["min"] == 1.0
    assert summary["max"] == 3.0
    assert summary["mean"] == 2.0

def test_profile_text_summary():
    rows = [{"name": "Alice"}, {"name": "Bob"}, {"name": "Alice"}]
    assert "top_values" in profile(rows)["summary"]["name"]


# --- clean_data ---

def test_clean_data_drops_duplicates(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text(CSV_CONTENT, encoding="utf-8")
    result = clean_data(f, None, False)
    assert result["source_rows"] == 4
    # " Alice ,30" strips to "Alice,30" (dup of row 1) and "Alice,30" repeats again
    assert result["cleaned_rows"] == 2
    dup_actions = [a for a in result["actions"] if a["type"] == "duplicate_row"]
    assert len(dup_actions) == 2

def test_clean_data_whitespace_action(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text(CSV_CONTENT, encoding="utf-8")
    result = clean_data(f, None, False)
    ws_actions = [a for a in result["actions"] if a["type"] == "whitespace"]
    assert any(a["column"] == "name" for a in ws_actions)

def test_clean_data_dry_run_no_file(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name\nAlice\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    result = clean_data(f, out, False)
    assert result["output_written"] is False
    assert not out.exists()

def test_clean_data_write_creates_file(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name\nAlice\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    result = clean_data(f, out, True)
    assert result["output_written"] is True
    assert out.exists()


# --- iter_files ---

def test_iter_files_single_file(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("x")
    assert iter_files(f) == [f]

def test_iter_files_directory(tmp_path):
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    assert len(iter_files(tmp_path)) == 2

def test_iter_files_suffix_filter(tmp_path):
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    result = iter_files(tmp_path, (".csv",))
    assert len(result) == 1
    assert result[0].name == "a.csv"

def test_iter_files_excludes_git(tmp_path):
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "config").write_text("x")
    (tmp_path / "real.csv").write_text("y")
    result = iter_files(tmp_path)
    assert all(".git" not in str(f) for f in result)


# --- auto_profile ---

def test_auto_profile_duplicate_count(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text(CSV_CONTENT, encoding="utf-8")
    result = auto_profile(f)
    assert result["duplicate_rows"] == 1

def test_auto_profile_has_insights(tmp_path):
    f = tmp_path / "data.csv"
    f.write_text("name\nAlice\n", encoding="utf-8")
    result = auto_profile(f)
    assert isinstance(result["insights"], list)
    assert len(result["insights"]) > 0
