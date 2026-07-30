from ai_diff_gate.models import Severity
from ai_diff_gate.rules import silent_except

ERROR = Severity.ERROR


def test_flags_except_pass(change):
    source = "def charge(order):\n    try:\n        pay(order)\n    except Exception:\n        pass\n"
    findings = silent_except.check(change("src/billing.py", source), ERROR)
    assert len(findings) == 1
    assert findings[0].line == 4
    assert findings[0].rule == "silent-except"


def test_flags_ellipsis_body(change):
    source = "try:\n    load()\nexcept OSError:\n    ...\n"
    assert len(silent_except.check(change("src/io.py", source), ERROR)) == 1


def test_allows_logged_handler(change):
    source = (
        "import logging\n"
        "log = logging.getLogger(__name__)\n"
        "try:\n"
        "    pay()\n"
        "except Exception as exc:\n"
        "    log.warning('pay failed: %s', exc)\n"
    )
    assert silent_except.check(change("src/billing.py", source), ERROR) == []


def test_allows_handler_with_reraise(change):
    source = "try:\n    pay()\nexcept ValueError:\n    raise\n"
    assert silent_except.check(change("src/billing.py", source), ERROR) == []


def test_ignores_untouched_handler(change):
    """An old silent handler is not this commit's problem."""
    source = "try:\n    pay()\nexcept Exception:\n    pass\n\nMAX_RETRY = 3\n"
    only_last_line = change("src/billing.py", source, added=[6])
    assert silent_except.check(only_last_line, ERROR) == []


def test_survives_syntax_error(change):
    findings = silent_except.check(change("src/broken.py", "def f(:\n"), ERROR)
    assert findings == []


def test_flags_empty_js_catch(change):
    source = "try {\n  await send();\n} catch (err) {}\n"
    findings = silent_except.check(change("web/send.ts", source), ERROR)
    assert len(findings) == 1
    assert findings[0].line == 3


def test_allows_js_catch_with_body(change):
    source = "try {\n  await send();\n} catch (err) { console.error(err); }\n"
    assert silent_except.check(change("web/send.ts", source), ERROR) == []
