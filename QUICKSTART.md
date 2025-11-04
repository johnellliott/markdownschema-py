# Quick Start Guide

Get up and running with MarkdownSchema in 5 minutes.

## Installation

```bash
# Clone the repository
git clone https://github.com/johnellliott/markdownschema-py.git
cd markdownschema-py

# Install in development mode
pip install -e .
```

## Your First Schema

Create a simple schema file `my-schema.md`:

```markdown
# "My Document"

## "Introduction" { content: paragraphs(1..3) }

## "Main Points" { content: list(>=3) }
```

## Your First Document

Create a document to validate `my-doc.md`:

```markdown
# My Document

## Introduction

This is a brief introduction to my document.
It has two paragraphs.

## Main Points

- First point
- Second point
- Third point
```

## Validate It

Create a script `validate.py`:

```python
from markdownschema import compile_schema, validate_markdown

# Load schema
with open('my-schema.md', 'r') as f:
    schema = f.read()

# Load document
with open('my-doc.md', 'r') as f:
    document = f.read()

# Validate
compiled = compile_schema(schema)
result = validate_markdown(document, compiled)

# Check result
if result['ok']:
    print("✓ Document is valid!")
else:
    print("✗ Validation errors:")
    for err in result['errors']:
        print(f"  - {err.message} (line {err.line})")
```

Run it:

```bash
python validate.py
```

Output:
```
✓ Document is valid!
```

## Try the Examples

Run the included CV validation demo:

```bash
python examples/demo.py
```

Or run the full test suite:

```bash
python tests/test_validator.py
```

## Next Steps

1. **Read the README.md** for full documentation
2. **Check out examples/** for the CV schema and documents
3. **Explore advanced features**:
   - Regex matching with templates
   - Optional sections
   - Occurrence rules (minOccurs, maxOccurs)
   - Content validation (tables, code blocks)

## Common Patterns

### Optional Section

```markdown
## "Optional Section" ? { minOccurs: 0 }
```

### Repeating Sections

```markdown
### /^Chapter \d+$/ { minOccurs: 1, maxOccurs: 10 }
```

### Using Templates

```markdown
```defs
DATE=/\d{4}-\d{2}-\d{2}/
```

## /^Release Notes for {{DATE}}$/
```

### Table Validation

```markdown
## "Data" { content: table(>=5,>=3) }
```

### Code Block Validation

```markdown
## "Examples" { content: code(lang=/python|javascript/) }
```

## Need Help?

- Check the [README.md](README.md) for detailed documentation
- See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines
- Browse the [examples/](examples/) directory
- Open an issue on GitHub

Happy validating! 🎉
