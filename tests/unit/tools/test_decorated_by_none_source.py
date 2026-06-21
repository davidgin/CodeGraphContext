"""Regression: decorator resolution must tolerate imports with source=None.

Real-world trigger: ``from unittest.mock import patch`` is recorded as an import
whose ``source`` is ``None``, and ``@patch(...)`` decorators reference it by bare
name. ``build_decorated_by_links`` used to raise
``AttributeError: 'NoneType' object has no attribute 'split'`` while indexing any
project that used unittest.mock ``@patch`` decorators, aborting the whole index.
"""

from codegraphcontext.tools.indexing.resolution.inheritance import (
    build_decorated_by_links,
)


def test_decorated_by_handles_import_with_none_source():
    file_data = {
        "path": "/proj/tests/test_thing.py",
        "functions": [
            {
                "name": "test_it",
                "line_number": 12,
                "class_context": None,
                "decorators": ["@patch('mod.obj')"],
            }
        ],
        "classes": [],
        "imports": [
            # `from unittest.mock import patch` -> source recorded as None
            {"name": "patch", "alias": None, "source": None},
        ],
    }

    rows = build_decorated_by_links([file_data], imports_map={})

    assert len(rows) == 1
    row = rows[0]
    assert row["decorator_name"] == "patch"
    assert row["decorated_name"] == "test_it"
    # Unresolved external decorator falls back to the caller file path.
    assert row["decorator_path"].endswith("/proj/tests/test_thing.py")


def test_decorated_by_handles_none_source_via_alias():
    # Edge: aliased import (`import x as y`) with source=None must also be safe.
    file_data = {
        "path": "/proj/a.py",
        "functions": [
            {
                "name": "f",
                "line_number": 1,
                "class_context": None,
                "decorators": ["@deco"],
            }
        ],
        "classes": [],
        "imports": [{"name": "deco_real", "alias": "deco", "source": None}],
    }

    rows = build_decorated_by_links([file_data], imports_map={})

    assert len(rows) == 1
    assert rows[0]["decorator_name"] == "deco"


def test_decorated_by_still_resolves_real_source():
    # Non-regression: a decorator imported from a known module still resolves to
    # that module's file when the source is present and uniquely in imports_map.
    file_data = {
        "path": "/proj/app.py",
        "functions": [
            {
                "name": "view",
                "line_number": 5,
                "class_context": None,
                "decorators": ["@login_required"],
            }
        ],
        "classes": [],
        "imports": [
            {"name": "login_required", "alias": None, "source": "auth.decorators"},
        ],
    }
    imports_map = {"login_required": ["/proj/auth/decorators.py"]}

    rows = build_decorated_by_links([file_data], imports_map=imports_map)

    assert len(rows) == 1
    assert rows[0]["decorator_path"].endswith("/proj/auth/decorators.py")
