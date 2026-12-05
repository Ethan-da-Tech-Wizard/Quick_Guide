# ==============================================================================
# Program: test_security.py
# Purpose: Security regression tests for QuickGuide input validation, path
#          traversal prevention, and frontend XSS defenses.
# ==============================================================================

import os
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

from models import HighlightCreate, HighlightUpdate, SearchRequest
from pydantic import ValidationError


def test_highlight_color_rejects_xss_payloads():
    """Highlight color fields must only accept 6-digit hex colors (#RRGGBB)."""
    valid = HighlightCreate(
        document_id=1,
        page_number=1,
        text_content="Sample passage",
        color="#FFE066",
    )
    assert valid.color == "#FFE066"

    valid_update = HighlightUpdate(color="#a8e6cf")
    assert valid_update.color == "#a8e6cf"

    malicious_colors = [
        'red" onmouseover="alert(1)',
        'red"><img src=x onerror=alert(1)>',
        "javascript:alert(1)",
        "#FFF",
        "#GGGGGG",
        "",
    ]
    for bad_color in malicious_colors:
        with pytest.raises(ValidationError):
            HighlightCreate(
                document_id=1,
                page_number=1,
                text_content="Sample",
                color=bad_color,
            )
        with pytest.raises(ValidationError):
            HighlightUpdate(color=bad_color)


def test_highlight_page_number_and_text_bounds():
    """Page number must be >= 1 and text_content must be non-empty."""
    with pytest.raises(ValidationError):
        HighlightCreate(document_id=1, page_number=0, text_content="ok")
    with pytest.raises(ValidationError):
        HighlightCreate(document_id=1, page_number=1, text_content="")


def test_search_request_bounds():
    """Search query length and top_k bounds are enforced."""
    req = SearchRequest(document_id=1, query="compaction", top_k=10)
    assert req.top_k == 10

    with pytest.raises(ValidationError):
        SearchRequest(document_id=1, query="ab", top_k=10)
    with pytest.raises(ValidationError):
        SearchRequest(document_id=1, query="valid query", top_k=51)


def test_safe_filename_blocks_path_traversal():
    """Filename sanitization must strip directory traversal and invalid names."""
    # Import _safe_filename directly without triggering heavy optional deps
    import ast

    docs_src = (SRC / "services" / "documents.py").read_text(encoding="utf-8")
    tree = ast.parse(docs_src)
    fn_node = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_safe_filename"
    )
    ns = {"Path": Path}
    exec(compile(ast.Module(body=[fn_node], type_ignores=[]), "documents.py", "exec"), ns)
    safe_filename = ns["_safe_filename"]

    assert safe_filename("../../etc/passwd") == "passwd.pdf"
    assert safe_filename("..\\..\\secret.pdf") == "secret.pdf"
    assert safe_filename("..") == "document.pdf"
    assert safe_filename("...pdf") == "document.pdf"
    assert safe_filename(".pdf") == "document.pdf"
    assert safe_filename("   ") == "document.pdf"
    assert safe_filename("my manual v2.pdf") == "my manual v2.pdf"
    assert "/" not in safe_filename("a/b/c.pdf")
    assert "\\" not in safe_filename("a\\b\\c.pdf")
    assert ".." not in safe_filename("a..b..c.pdf")


def test_frontend_sanitizes_highlight_color():
    """Verify app.js validates highlight colors before inserting into HTML."""
    js = (SRC / "static" / "js" / "app.js").read_text(encoding="utf-8")
    assert "/^#[0-9A-Fa-f]{6}$/" in js
    assert "escapeHtml(h.text_content)" in js
