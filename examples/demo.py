#!/usr/bin/env python3
"""
Demo script showing how to use the MarkdownSchema library.

This script validates both the valid and invalid CV examples and prints
detailed results.
"""

import sys
from pathlib import Path

# Add parent directory to path for local imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from markdownschema import compile_schema, validate_markdown


def print_section(title: str):
    """Print a section header."""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def print_result(result: dict, doc_name: str):
    """Print validation results."""
    print(f"\n{doc_name}:")
    if result['ok']:
        print("  ✓ Valid - no errors found")
    else:
        print(f"  ✗ Invalid - {len(result['errors'])} error(s) found:")
        for i, err in enumerate(result['errors'], 1):
            print(f"\n  Error {i}:")
            print(f"    Code: {err.code}")
            print(f"    Message: {err.message}")
            if err.path:
                print(f"    Path: {err.path}")
            if err.line:
                print(f"    Line: {err.line}")
            if err.expected is not None:
                expected_str = str(err.expected)
                if len(expected_str) > 100:
                    expected_str = expected_str[:97] + "..."
                print(f"    Expected: {expected_str}")
            if err.actual is not None:
                actual_str = str(err.actual)
                if len(actual_str) > 100:
                    actual_str = actual_str[:97] + "..."
                print(f"    Actual: {actual_str}")


def main():
    """Run the demo."""
    examples_dir = Path(__file__).parent

    # Load schema
    print_section("LOADING CV SCHEMA")
    with open(examples_dir / 'cv.schema.md', 'r', encoding='utf-8') as f:
        schema_md = f.read()

    print("Schema loaded from: cv.schema.md")

    # Compile schema
    print("\nCompiling schema...")
    compiled = compile_schema(schema_md)
    print(f"✓ Schema compiled successfully")
    print(f"  - Root has {len(compiled.children)} top-level sections")
    if compiled.defs:
        print(f"  - Definitions found: {', '.join(compiled.defs.keys())}")

    # Validate valid document
    print_section("VALIDATING VALID DOCUMENT")
    with open(examples_dir / 'cv.valid.md', 'r', encoding='utf-8') as f:
        valid_md = f.read()

    result_valid = validate_markdown(valid_md, compiled)
    print_result(result_valid, "cv.valid.md")

    # Validate invalid document
    print_section("VALIDATING INVALID DOCUMENT")
    with open(examples_dir / 'cv.invalid.md', 'r', encoding='utf-8') as f:
        invalid_md = f.read()

    result_invalid = validate_markdown(invalid_md, compiled)
    print_result(result_invalid, "cv.invalid.md")

    # Summary
    print_section("SUMMARY")
    print(f"Valid document passed: {result_valid['ok']}")
    print(f"Invalid document failed: {not result_invalid['ok']}")
    print("\nDemo completed successfully!")
    print("=" * 70 + "\n")


if __name__ == '__main__':
    main()
