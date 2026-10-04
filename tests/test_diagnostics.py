import json
from pathlib import Path
import pytest
from markdownschema import compile_schema, validate_markdown

FIXTURES = json.loads(Path(__file__).with_name("diagnostic-fixtures.json").read_text())

@pytest.mark.parametrize("fixture", FIXTURES, ids=lambda value: value["name"])
def test_heading_diagnostics(fixture):
    result = validate_markdown(fixture["document"], compile_schema(fixture["schema"]))
    assert result["ok"] == fixture["ok"]
    headings = [error for error in result["errors"] if error.code == "unexpected-heading"]
    assert [hint for error in headings for hint in (error.hints or [])] == fixture["hints"]
    if fixture.get("unexpected_count"):
        assert len(headings) == fixture["unexpected_count"]
    for error in headings:
        assert error.line > 0
        assert error.schema_line > 0
        assert error.expected
        assert error.actual
    assert validate_markdown(fixture["document"], compile_schema(fixture["schema"])) == result
