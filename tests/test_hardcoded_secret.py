# ai-diff-gate: ignore-file[hardcoded-secret] 本檔存放刻意寫死的假金鑰，作為規則的測試素材
import pytest

from ai_diff_gate.models import Severity
from ai_diff_gate.rules import hardcoded_secret

ERROR = Severity.ERROR


@pytest.mark.parametrize(
    "line",
    [
        'API_KEY = "9f2c81ba4d7e0356"',
        "password: 'Tr0ub4dor&3xyz'",
        'client_secret = "aG9sZG9udGlnaHQxMjM0"',
        'AWS_ID = "AKIAIOSFODNN7EXAMPLE"',
        'token = "ghp_16CharsAtLeast22CharsLong99"',
        'openai = "sk-abcdefghijklmnopqrstuvwxyz12"',
    ],
)
def test_flags_real_looking_secrets(change, line):
    findings = hardcoded_secret.check(change("src/config.py", line + "\n"), ERROR)
    assert len(findings) == 1, line
    assert findings[0].rule == "hardcoded-secret"


@pytest.mark.parametrize(
    "line",
    [
        'API_KEY = os.environ["API_KEY"]',
        "password = os.getenv('DB_PASSWORD')",
        'api_key = ""',
        'api_key = "xxxxxxxxxx"',
        'api_key = "your-key-here"',
        'api_key = "<replace-me>"',
        'secret = "${SECRET}"',
        'token = process.env.TOKEN',
        '# api_key = "9f2c81ba4d7e0356"',
        'API_KEY = "aaaaaaaaaaaa"',
    ],
)
def test_allows_safe_lines(change, line):
    assert hardcoded_secret.check(change("src/config.py", line + "\n"), ERROR) == []


def test_flags_private_key_header(change):
    source = 'KEY = """-----BEGIN RSA PRIVATE KEY-----\n'
    findings = hardcoded_secret.check(change("src/keys.py", source), ERROR)
    assert len(findings) == 1
    assert "私鑰" in findings[0].message


def test_reports_one_finding_per_line(change):
    source = 'A = "AKIAIOSFODNN7EXAMPLE"  # api_key = "9f2c81ba4d7e0356"\n'
    assert len(hardcoded_secret.check(change("src/c.py", source), ERROR)) == 1
