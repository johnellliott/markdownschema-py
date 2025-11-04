"""
Comprehensive test suite for markdownschema validator.

Tests feature parity with the JavaScript version using the CV examples.
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from markdownschema import compile_schema, validate_markdown


def read_file(filename):
    """Read a file from the examples directory."""
    examples_dir = Path(__file__).parent.parent / "examples"
    file_path = examples_dir / filename
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()


class TestCVValidation:
    """Test suite for CV schema validation."""

    def setup_method(self):
        """Set up test fixtures."""
        self.schema_md = read_file('cv.schema.md')
        self.compiled = compile_schema(self.schema_md)

    def test_compile_schema(self):
        """Test that schema compiles without errors."""
        assert self.compiled is not None
        assert self.compiled.depth == 0
        assert len(self.compiled.children) > 0

    def test_compile_schema_has_defs(self):
        """Test that compiled schema includes defs."""
        assert self.compiled.defs is not None
        assert 'NAME' in self.compiled.defs
        assert 'DATE_RANGE' in self.compiled.defs
        assert 'ORG' in self.compiled.defs
        assert 'ROLE' in self.compiled.defs

    def test_valid_document_passes(self):
        """Test that valid CV document passes validation."""
        valid_md = read_file('cv.valid.md')
        result = validate_markdown(valid_md, self.compiled)

        print("\n=== VALID DOCUMENT VALIDATION ===")
        print(f"Result: {'PASS' if result['ok'] else 'FAIL'}")
        if result['errors']:
            print("Errors found:")
            for err in result['errors']:
                print(f"  [{err.code}] {err.message}")
                if err.path:
                    print(f"    Path: {err.path}")
                if err.line:
                    print(f"    Line: {err.line}")
        else:
            print("No errors found.")

        assert result['ok'] is True
        assert len(result['errors']) == 0

    def test_invalid_document_fails(self):
        """Test that invalid CV document fails validation with expected errors."""
        invalid_md = read_file('cv.invalid.md')
        result = validate_markdown(invalid_md, self.compiled)

        print("\n=== INVALID DOCUMENT VALIDATION ===")
        print(f"Result: {'PASS' if result['ok'] else 'FAIL'}")
        print(f"Number of errors: {len(result['errors'])}")

        if result['errors']:
            print("\nErrors found:")
            for err in result['errors']:
                print(f"\n  [{err.code}] {err.message}")
                if err.path:
                    print(f"    Path: {err.path}")
                if err.line:
                    print(f"    Line: {err.line}")
                if err.expected is not None:
                    print(f"    Expected: {err.expected}")
                if err.actual is not None:
                    print(f"    Actual: {err.actual}")

        assert result['ok'] is False
        assert len(result['errors']) > 0

        # Check for specific expected errors
        error_codes = [e.code for e in result['errors']]

        # Should have unexpected-heading or date-range-token error for "to" usage
        assert any(code in ['unexpected-heading', 'date-range-token'] for code in error_codes), \
            "Should detect 'to' in date range"

        # Should have list-items error for missing bullets
        assert 'list-items' in error_codes, "Should detect missing list items"

    def test_date_range_token_detection(self):
        """Test that date range token errors are detected."""
        invalid_md = read_file('cv.invalid.md')
        result = validate_markdown(invalid_md, self.compiled)

        # Find date-range-token errors
        date_errors = [e for e in result['errors'] if e.code == 'date-range-token']

        print("\n=== DATE RANGE TOKEN ERRORS ===")
        for err in date_errors:
            print(f"  {err.message} (line {err.line})")

        # Should detect "to" in date range
        to_error = any('to' in e.message.lower() for e in date_errors)
        assert to_error, "Should detect 'to' in date range"

        # Should detect "/" in date range
        slash_error = any('/' in e.message for e in date_errors)
        assert slash_error, "Should detect '/' between years"

    def test_list_content_validation(self):
        """Test that list content validation works."""
        invalid_md = read_file('cv.invalid.md')
        result = validate_markdown(invalid_md, self.compiled)

        # Find list-items errors
        list_errors = [e for e in result['errors'] if e.code == 'list-items']

        print("\n=== LIST VALIDATION ERRORS ===")
        for err in list_errors:
            print(f"  {err.message}")
            print(f"    Path: {err.path}")

        assert len(list_errors) > 0, "Should detect missing list items"


class TestBasicFeatures:
    """Test basic schema features."""

    def test_exact_match(self):
        """Test exact heading match."""
        schema = '# "Test Heading"\n'
        compiled = compile_schema(schema)

        # Should pass
        doc = '# Test Heading\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail
        doc = '# Different Heading\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

    def test_regex_match(self):
        """Test regex heading match."""
        schema = '# /^Test \\d+$/\n'
        compiled = compile_schema(schema)

        # Should pass
        doc = '# Test 123\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail
        doc = '# Test ABC\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

    def test_wildcard_match(self):
        """Test wildcard heading match."""
        schema = '# *\n'
        compiled = compile_schema(schema)

        # Should pass with any heading
        doc = '# Any Heading\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        doc = '# Another One\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

    def test_optional_heading(self):
        """Test optional heading with ? marker."""
        schema = '''# "Required"
## "Optional" ?
'''
        compiled = compile_schema(schema)

        # Should pass without optional section
        doc = '# Required\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should pass with optional section
        doc = '''# Required
## Optional
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

    def test_content_paragraphs(self):
        """Test paragraph content validation."""
        schema = '# "Test" { content: paragraphs(1..2) }\n'
        compiled = compile_schema(schema)

        # Should pass with 1 paragraph
        doc = '''# Test
This is one paragraph.
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should pass with 2 paragraphs
        doc = '''# Test
First paragraph.

Second paragraph.
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail with 0 paragraphs
        doc = '# Test\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

        # Should fail with 3 paragraphs
        doc = '''# Test
First.

Second.

Third.
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

    def test_content_list(self):
        """Test list content validation."""
        schema = '# "Test" { content: list(>=2) }\n'
        compiled = compile_schema(schema)

        # Should pass with bullet list
        doc = '''# Test
- Item 1
- Item 2
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should pass with numbered list
        doc = '''# Test
1. Item 1
2. Item 2
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail with only 1 item
        doc = '''# Test
- Item 1
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

    def test_min_max_occurs(self):
        """Test minOccurs and maxOccurs."""
        schema = '''# "Parent"
## /^Item \\d+$/ { minOccurs: 2, maxOccurs: 3 }
'''
        compiled = compile_schema(schema)

        # Should fail with 1 item
        doc = '''# Parent
## Item 1
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

        # Should pass with 2 items
        doc = '''# Parent
## Item 1
## Item 2
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should pass with 3 items
        doc = '''# Parent
## Item 1
## Item 2
## Item 3
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail with 4 items
        doc = '''# Parent
## Item 1
## Item 2
## Item 3
## Item 4
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False


class TestTemplateExpansion:
    """Test template expansion features."""

    def test_simple_template(self):
        """Test simple template expansion."""
        schema = '''```defs
NUM=/\\d+/
```

# /^Test {{NUM}}$/
'''
        compiled = compile_schema(schema)

        # Should pass
        doc = '# Test 123\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

        # Should fail
        doc = '# Test ABC\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False

    def test_nested_templates(self):
        """Test nested template expansion."""
        schema = '''```defs
DIGIT=/\\d/
NUM=/{{DIGIT}}+/
```

# /^Test {{NUM}}$/
'''
        compiled = compile_schema(schema)

        # Should pass
        doc = '# Test 123\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

    def test_unresolved_template_error(self):
        """Test that unresolved templates raise an error."""
        schema = '# /^Test {{UNKNOWN}}$/\n'

        try:
            compile_schema(schema)
            assert False, "Should raise ValueError for unresolved template"
        except ValueError as e:
            assert 'Unresolved template' in str(e)


class TestEdgeCases:
    """Test edge cases and special scenarios."""

    def test_headings_in_code_blocks_ignored(self):
        """Test that headings inside code blocks are ignored."""
        schema = '# "Test"\n'
        compiled = compile_schema(schema)

        # Heading in code block should be ignored
        doc = '''# Test

```
# This is not a real heading
```
'''
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

    def test_trailing_html_comments_ignored(self):
        """Test that trailing HTML comments are ignored in matching."""
        schema = '# "Test"\n'
        compiled = compile_schema(schema)

        # HTML comment should be ignored for matching
        doc = '# Test <!-- this is a comment -->\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is True

    def test_case_insensitive_regex(self):
        """Test case-insensitive regex matching."""
        schema = '# /^test$/i\n'
        compiled = compile_schema(schema)

        # Should match different cases
        for text in ['# test', '# TEST', '# Test', '# TeSt']:
            doc = f'{text}\n'
            result = validate_markdown(doc, compiled)
            assert result['ok'] is True, f"Should match: {text}"

    def test_label_in_error_messages(self):
        """Test that labels appear in error messages."""
        schema = '# [My Label]"Test"\n'
        compiled = compile_schema(schema)

        # Missing heading should mention label
        doc = '# Wrong\n'
        result = validate_markdown(doc, compiled)
        assert result['ok'] is False
        assert any('My Label' in str(e.message) for e in result['errors'])


def run_all_tests():
    """Run all tests and report results."""
    import traceback

    test_classes = [
        TestCVValidation,
        TestBasicFeatures,
        TestTemplateExpansion,
        TestEdgeCases,
    ]

    total = 0
    passed = 0
    failed = 0

    print("\n" + "=" * 70)
    print("RUNNING MARKDOWNSCHEMA PYTHON TEST SUITE")
    print("=" * 70)

    for test_class in test_classes:
        print(f"\n{test_class.__name__}")
        print("-" * 70)

        test_instance = test_class()
        test_methods = [m for m in dir(test_instance) if m.startswith('test_')]

        for method_name in test_methods:
            total += 1
            try:
                # Run setup if it exists
                if hasattr(test_instance, 'setup_method'):
                    test_instance.setup_method()

                # Run test
                method = getattr(test_instance, method_name)
                method()

                passed += 1
                print(f"  ✓ {method_name}")

            except AssertionError as e:
                failed += 1
                print(f"  ✗ {method_name}")
                print(f"    AssertionError: {e}")
            except Exception as e:
                failed += 1
                print(f"  ✗ {method_name}")
                print(f"    {type(e).__name__}: {e}")
                traceback.print_exc()

    print("\n" + "=" * 70)
    print(f"RESULTS: {passed}/{total} tests passed")
    if failed > 0:
        print(f"  {failed} tests failed")
    print("=" * 70 + "\n")

    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
