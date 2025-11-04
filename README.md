# MarkdownSchema (Python)

Validate Markdown documents against a lightweight, heading-driven schema that you define in Markdown. No build step, zero dependencies. Pure Python 3.8+.

This is a complete Python port of the [JavaScript MarkdownSchema library](https://github.com/johnellliott/markdownschema) with 100% feature parity and behavior compatibility.

## Why

* Keep content authors in Markdown while enforcing structure and simple content rules.
* Schemas live next to docs and are themselves Markdown.
* Helpful, human-friendly validation messages (line numbers, path, and specific hints for common date-range mistakes).

## Features

* **Schema-as-Markdown**: headings define the expected document outline.
* **Reusable regex templates** via a fenced ```defs block and `{{TEMPLATE}}` expansion.
* **Exact, regex, or wildcard** header matching.
* **Optional `[Label]` prefix** on matchers for human-friendly error messages (e.g., "at level 2 (Skills List)").
* **Simple content rules** per section: `paragraphs`, `list`, `table`, `code(lang=/.../)`, `regex`.
* **Unicode-safe regex** (Python handles Unicode natively). Trailing HTML comments on headings are ignored for matching but preserved in messages.
* **Clear errors** with `path`, `line`, `expected`, `actual`, and targeted token hints (e.g., "Found `to` in date range").
* **Tiny, dependency-free** Python module.

---

## Installation

### From source

```bash
git clone https://github.com/johnellliott/markdownschema-py.git
cd markdownschema-py
pip install -e .
```

### From PyPI (when published)

```bash
pip install markdownschema
```

---

## Quick start

### 1) Basic usage

```python
from markdownschema import compile_schema, validate_markdown

# Load your schema
with open('examples/cv.schema.md', 'r') as f:
    schema_md = f.read()

# Compile the schema
compiled = compile_schema(schema_md)

# Validate a document
with open('examples/cv.valid.md', 'r') as f:
    doc_md = f.read()

result = validate_markdown(doc_md, compiled)

if result['ok']:
    print("✓ Document is valid!")
else:
    print("✗ Validation errors:")
    for err in result['errors']:
        print(f"  [{err.code}] {err.message}")
        if err.line:
            print(f"    Line {err.line}: {err.path}")
```

### 2) Run the test suite

```bash
python3 tests/test_validator.py
```

This will run comprehensive tests including validation of the CV examples (valid and invalid documents).

---

## Core concepts

### Schema-as-Markdown

Write a schema as a Markdown outline. Each schema heading defines a rule that corresponding document headings must match. Three matcher styles:

* **Exact text**: wrap in quotes
  `## "Overview"`
* **Regex**: wrap in slashes
  `### /^Role at Org \(\d{4} - \d{4}\)$/`
* **Wildcard**: a literal `*` matches any heading text

You may optionally prefix any matcher with a **label** in square brackets to provide human-friendly error messages:

```markdown
## [Skills List]"Skills" { content: list(>=1) }
### [Job Entry]/^{{ROLE}} at {{ORG}} \(\s*{{DATE_RANGE}}\s*\)$/i
```

When validation errors occur, the label appears in the error message (e.g., "Missing mandatory heading at level 2 (Skills List)" instead of just "at level 2").

You may append a rule object at the end of the line:

```markdown
## "Skills" { content: list(>=1) }
```

### `defs` block and `{{TEMPLATE}}` expansion

Define reusable regex fragments once, then reference them:

````markdown
```defs
MONTH=/January|February|March|April|May|June|July|August|September|October|November|December/
YEAR=/\d{4}/
EN_DASH=/–/     # use the actual en dash character here
DATE_RANGE=/(?:{{MONTH}}\s+{{YEAR}}\s*(?:-|{{EN_DASH}})\s*(?:Present|{{MONTH}}\s+{{YEAR}})|{{YEAR}}\s*(?:-|{{EN_DASH}})\s*{{YEAR}})/
ORG=/[A-Z][A-Za-z0-9 .&-]+/
ROLE=/[A-Za-z][A-Za-z0-9 .&/-]+/
DEGREE=/[A-Za-z0-9 .,&-]+/
UNIVERSITY=/[A-Za-z][A-Za-z0-9 .,&-]+/
```
````

Use them inside regex matchers:

```markdown
## "Experience"
### /^{{ROLE}} at {{ORG}} \(\s*{{DATE_RANGE}}\s*\)$/i { minOccurs: 1, content: list(>=1) }
```

> **Tips**
>
> * The parser ignores headings that appear inside fenced code blocks.
> * Python handles Unicode regex natively - no special flags needed.
> * If you see "Unresolved template(s) in regex", your ```defs fence is likely not closed or the name is misspelled.

### Content rules

Attach a `content:` rule to a schema heading:

* `any` - do not check the body
* `paragraphs(1..3)` - the section body must contain 1 to 3 paragraphs
* `list(>=n)` - at least `n` list items (`-`, `*`, `+`, or numbered)
* `table(>=rows,>=cols)` - at least `rows` data rows and `cols` columns
* `code(lang=/js|ts/)` - at least one fenced code block whose language matches the regex
* `regex(/.../i)` - the raw section body must match this regex

**Occurrence rules:**

* `minOccurs: 1` - at least one matching child heading is required (default is 1)
* `maxOccurs: 2` - no more than two matches
* A schema heading is considered optional if you add a trailing `?` before the rule block:
  `### /^Foo$/ ? { ... }`
  This automatically sets `minOccurs: 0` unless explicitly overridden.

---

## Example: CV schema and docs

**Schema** (excerpt from `examples/cv.schema.md`)

```markdown
# [Person's Name]/^{{NAME}}$/

## [Overview]"Overview" { content: paragraphs(1..3) }

## [Skills List]"Skills" { content: list(>=1) }

## [Work History]"Experience"
### [Job Entry]/^{{ROLE}} at {{ORG}} \(\s*{{DATE_RANGE}}\s*\)$/i { minOccurs: 1, content: list(>=1) }

## [Educational Background]"Education" ? { minOccurs: 0 }
### [Degree Entry]/^{{DEGREE}}, {{UNIVERSITY}} \(\s*{{DATE_RANGE}}\s*\)$/ { minOccurs: 1 }
### *? { content: any }   <!-- optional extra subsections allowed -->

## [Certifications List]"Certifications & Licenses" ? { minOccurs: 0, content: list(>=1) }
```

**Valid** (excerpt from `examples/cv.valid.md`)

```markdown
## Experience
### Senior PM at XYZ Corp (March 2019 – Present)
- Led the rollout of a $5M SaaS transformation...
```

**Invalid** (highlights from `examples/cv.invalid.md`)

```markdown
## Experience
### Senior PM at XYZ Corp (March 2019 to Present)   <!-- invalid: "to" -->
No bullets here, just text.

## Education
### MBA, University of Sydney (2012/2014)           <!-- invalid: slash -->
```

**Sample errors**

* `unexpected-heading` - the heading text does not match the regex for this level
* `date-range-token` - precise token hint, e.g. `Found "to" in date range; use "-" or "–" instead.`
* `list-items` - content rule failure, e.g. needs `>= 1` list item under an Experience entry
* `missing-heading` / `min-occurs` - schema demanded at least one item in the required format

---

## API

### `compile_schema(schema_markdown: str) -> SchemaNode`

Compile a schema markdown string into a normalized tree structure.

**Returns:** Root schema node with compiled tree

### `validate_markdown(doc_markdown: str, compiled_schema: SchemaNode) -> dict`

Validate a markdown document against a compiled schema.

**Returns:** Dict with:
- `ok` (bool): True if validation passed
- `errors` (list): List of ErrorObj instances

### `ErrorObj` structure

```python
@dataclass
class ErrorObj:
    code: str                 # e.g. 'unexpected-heading', 'list-items', ...
    message: str              # human-readable
    path: Optional[str]       # heading path using ' > ' separator
    line: Optional[int]       # line number in document
    column: Optional[int]     # column number
    expected: Optional[Any]   # schema expectation
    actual: Optional[Any]     # what was found
```

---

## Project structure

```
.
├── markdownschema/
│   ├── __init__.py
│   ├── validator.py          # core library (dependency-free)
│   └── py.typed              # PEP 561 type marker
├── examples/
│   ├── cv.schema.md          # example schema
│   ├── cv.valid.md           # valid doc
│   └── cv.invalid.md         # invalid doc
├── tests/
│   └── test_validator.py     # comprehensive test suite
├── pyproject.toml            # package metadata
├── setup.py                  # build configuration
└── README.md
```

---

## Development

### Running tests

```bash
# Run all tests
python3 tests/test_validator.py

# Run with pytest (if installed)
pytest tests/

# Run with verbose output
python3 tests/test_validator.py -v
```

### Type checking

```bash
# Install mypy
pip install mypy

# Run type checker
mypy markdownschema/
```

---

## Troubleshooting

* **Unresolved template(s) in regex**
  Your ```defs block is missing a closing fence, or a `{{NAME}}` has no matching definition. Close the fence and check template names.

* **Regex not matching en dash**
  Python handles Unicode natively. Make sure your schema includes the actual en dash character (–) in patterns, not a hyphen-minus (-).

* **Headings inside code blocks are ignored**
  The parser skips headings that appear between fenced code fences. Make sure your schema headings are not fenced accidentally.

* **Messages show truncated expected regex**
  Long regex patterns are ellipsized for readability. The full pattern is still on the `expected` field of the error object.

---

## Differences from JavaScript version

This Python port maintains 100% feature parity and behavior compatibility with the JavaScript version. Minor implementation differences:

1. **Regex flags**: Python uses different flag constants (`re.IGNORECASE`, `re.MULTILINE`, `re.DOTALL`) instead of string flags, but behavior is identical.
2. **Unicode handling**: Python 3 handles Unicode natively, so no special 'u' flag is needed.
3. **Type hints**: Python version includes full type annotations for better IDE support.
4. **Data classes**: Uses Python dataclasses for clean object definitions.

All tests verify exact parity with the JavaScript version's behavior using the same example files.

---

## Roadmap

* [ ] PyPI package publication
* [ ] CLI wrapper for CI use (`markdownschema validate schema.md doc.md`)
* [ ] Optional JSON Schema export of the compiled structure
* [ ] GitHub Actions integration examples
* [ ] Additional content validators (e.g., `image`, `link`)

---

## Contributing

Contributions welcome! Please:

1. Ensure all tests pass: `python3 tests/test_validator.py`
2. Add tests for new features
3. Follow existing code style
4. Update documentation

---

## License

MIT. Feel free to use in commercial and open projects.

---

## Acknowledgements

This is a faithful Python port of the [JavaScript MarkdownSchema library](https://github.com/johnellliott/markdownschema) by John Elliott.

Thanks to everyone who tests with real-world Markdown and sends back actionable error scenarios. The CV example is intentionally strict to demonstrate helpful messages for date-range tokens and list requirements.
