# Contributing to MarkdownSchema (Python)

Thank you for your interest in contributing to MarkdownSchema! This document provides guidelines for contributing to the project.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/markdownschema-py.git
   cd markdownschema-py
   ```
3. **Install in development mode**:
   ```bash
   pip install -e .
   ```

## Development Workflow

### Making Changes

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following the coding standards below

3. **Run the test suite**:
   ```bash
   python3 tests/test_validator.py
   ```

   All tests must pass before submitting a PR.

4. **Add tests** for new features:
   - Add test cases to `tests/test_validator.py`
   - Ensure new functionality has good test coverage
   - Test both success and failure cases

5. **Update documentation**:
   - Update README.md if adding new features
   - Add docstrings to new functions/classes
   - Update examples if applicable

### Coding Standards

- **Python version**: Support Python 3.8+
- **Style**: Follow PEP 8 guidelines
- **Type hints**: Use type annotations for all public APIs
- **Docstrings**: Use Google-style docstrings
- **Dependencies**: Keep the library dependency-free (standard library only)

Example function with proper style:

```python
def validate_content(
    schema_node: SchemaNode,
    doc_node: DocNode,
    errors: List[ErrorObj]
) -> None:
    """
    Validate document content against schema rules.

    Args:
        schema_node: Schema node with validation rules
        doc_node: Document node to validate
        errors: List to append errors to

    Raises:
        ValueError: If schema rules are malformed
    """
    # Implementation here
```

### Testing

- **Test all code paths**: Aim for comprehensive coverage
- **Test edge cases**: Empty strings, Unicode, special characters
- **Test error conditions**: Invalid schemas, malformed documents
- **Test compatibility**: Ensure behavior matches JavaScript version

Run tests with verbose output:
```bash
python3 tests/test_validator.py
```

### Committing Changes

- **Write clear commit messages**:
  - Use present tense ("Add feature" not "Added feature")
  - First line: concise summary (50 chars or less)
  - Detailed explanation in body if needed

- **Commit message format**:
  ```
  Brief summary of change

  More detailed explanation if needed. Explain what changed
  and why, not how (code shows how).

  Fixes #123
  ```

### Submitting a Pull Request

1. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

2. **Create a Pull Request** on GitHub:
   - Provide a clear description of the changes
   - Reference any related issues
   - Explain why the change is needed
   - Include before/after examples if applicable

3. **Respond to feedback**:
   - Address review comments promptly
   - Make requested changes in new commits
   - Keep discussion constructive and professional

## Feature Parity with JavaScript Version

This is a port of the JavaScript MarkdownSchema library. When adding features:

1. **Check the JS version** first - does it have this feature?
2. **Maintain compatibility** - behavior should match exactly
3. **Test against examples** - use the same example files
4. **Document differences** - if Python implementation differs, explain why

## Reporting Bugs

When reporting bugs, please include:

1. **Python version**: Output of `python3 --version`
2. **Minimal example**: Smallest schema and document that reproduces the issue
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Error messages**: Full traceback if applicable

Example bug report:

```markdown
## Bug: Optional headings not working

**Python version**: 3.11.5

**Schema**:
# "Test"
## "Optional" ?


**Document**:
# Test


**Expected**: Validation should pass
**Actual**: Gets error "Missing mandatory heading"

**Error**:
ErrorObj(code='missing-heading', message='Missing mandatory heading "Optional" at level 2', ...)
```

## Suggesting Features

Feature suggestions are welcome! Please:

1. **Check existing issues** to avoid duplicates
2. **Explain the use case** - why is this needed?
3. **Provide examples** - show how it would work
4. **Consider compatibility** - how does this fit with existing features?

## Questions?

- **Documentation**: Check README.md first
- **Issues**: Search existing issues on GitHub
- **Discussions**: Start a discussion for questions about usage

## Code of Conduct

- Be respectful and inclusive
- Welcome newcomers
- Focus on constructive feedback
- Assume good intentions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to MarkdownSchema!
