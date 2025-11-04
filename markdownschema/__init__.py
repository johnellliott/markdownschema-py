"""
MarkdownSchema - Validate Markdown using a Markdown-defined schema.

A lightweight, dependency-free schema validation library for Markdown documents.
"""

from .validator import (
    compile_schema,
    validate_markdown,
    compile_schema_md,
    ErrorObj,
    SchemaNode,
    DocNode,
    Matcher,
)

__version__ = "0.1.0"
__all__ = [
    "compile_schema",
    "validate_markdown",
    "compile_schema_md",
    "ErrorObj",
    "SchemaNode",
    "DocNode",
    "Matcher",
]
