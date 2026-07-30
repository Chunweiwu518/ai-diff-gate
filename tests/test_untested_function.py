from ai_diff_gate.config import Config
from ai_diff_gate.engine import Context
from ai_diff_gate.models import Severity
from ai_diff_gate.rules import untested_function

WARN = Severity.WARN


def ctx_of(*changes):
    return Context(changes=list(changes), config=Config())


def test_flags_new_public_function_with_no_test(change):
    impl = change("src/orders.py", "def create_order(cart):\n    return cart\n")
    findings = untested_function.check(impl, WARN, ctx_of(impl))
    assert len(findings) == 1
    assert "create_order" in findings[0].message


def test_allows_function_named_in_a_staged_test(change):
    impl = change("src/orders.py", "def create_order(cart):\n    return cart\n")
    test = change(
        "tests/test_orders.py",
        "from src.orders import create_order\n\n\ndef test_create_order():\n    assert create_order([]) == []\n",
    )
    assert untested_function.check(impl, WARN, ctx_of(impl, test)) == []


def test_ignores_private_helpers(change):
    impl = change("src/orders.py", "def _normalise(cart):\n    return cart\n")
    assert untested_function.check(impl, WARN, ctx_of(impl)) == []


def test_ignores_test_files_themselves(change):
    test = change("tests/test_orders.py", "def test_something():\n    assert True\n")
    assert untested_function.check(test, WARN, ctx_of(test)) == []


def test_ignores_untouched_functions(change):
    source = "def old(cart):\n    return cart\n\n\nMAX = 3\n"
    impl = change("src/orders.py", source, added=[5])
    assert untested_function.check(impl, WARN, ctx_of(impl)) == []


def test_detects_async_functions(change):
    impl = change("src/orders.py", "async def fetch_order(oid):\n    return oid\n")
    findings = untested_function.check(impl, WARN, ctx_of(impl))
    assert len(findings) == 1


def test_non_python_is_skipped(change):
    impl = change("web/orders.ts", "export function createOrder() {}\n")
    assert untested_function.check(impl, WARN, ctx_of(impl)) == []
