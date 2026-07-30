from ai_diff_gate.diff import parse_diff

SAMPLE = """\
diff --git a/src/app.py b/src/app.py
--- a/src/app.py
+++ b/src/app.py
@@ -10,0 +11,2 @@ def handler():
+    api_key = "abc"
+    return api_key
@@ -30 +32 @@ def other():
+    pass
diff --git a/gone.py b/gone.py
--- a/gone.py
+++ /dev/null
@@ -1 +0,0 @@
-print("bye")
"""


def test_collects_added_lines_with_numbers():
    changes = parse_diff(SAMPLE)
    assert [c.path for c in changes] == ["src/app.py"]
    assert changes[0].added == [
        (11, '    api_key = "abc"'),
        (12, "    return api_key"),
        (32, "    pass"),
    ]


def test_ignores_deleted_files():
    assert all(c.path != "gone.py" for c in parse_diff(SAMPLE))


def test_added_lines_property():
    assert parse_diff(SAMPLE)[0].added_lines == {11, 12, 32}


def test_empty_diff():
    assert parse_diff("") == []
