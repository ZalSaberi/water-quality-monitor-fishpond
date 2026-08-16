from pathlib import Path


def test_theme_contains_new_status_tokens():
    text = (
        Path(__file__).resolve().parents[2] / "src" / "aqualog" / "ui" / "theme" / "tokens.py"
    ).read_text(encoding="utf-8")
    for token in ("normal", "review", "alert", "preferred", "non_compliant"):
        assert token in text
