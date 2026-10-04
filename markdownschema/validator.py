"""
markdownschema-validator.py (dependency-free Python module)

Public API:
  compile_schema(schema_markdown: str) -> CompiledSchema
  validate_markdown(doc_markdown: str, compiled_schema: CompiledSchema) -> dict
Back-compat aliases: compile_schema_md()
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Type definitions
# ---------------------------------------------------------------------------

@dataclass
class ErrorObj:
    """Validation error object"""
    code: str
    message: str
    path: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None
    expected: Optional[Any] = None
    actual: Optional[Any] = None
    schema_line: Optional[int] = None
    hints: Optional[List[str]] = None


@dataclass
class Matcher:
    """Heading matcher"""
    type: str  # 'exact', 'regex', 'wildcard', 'root'
    value: Optional[str] = None
    pattern: Optional[re.Pattern] = None


@dataclass
class SchemaNode:
    """Schema tree node"""
    depth: int
    matcher: Matcher
    header_raw: str = ""
    optional: bool = True
    explicitly_optional: bool = False
    rules: Dict[str, Any] = field(default_factory=dict)
    children: List['SchemaNode'] = field(default_factory=list)
    pos: Optional[Dict[str, int]] = None
    label: Optional[str] = None
    defs: Optional[Dict[str, Dict[str, str]]] = None


@dataclass
class DocNode:
    """Document tree node"""
    depth: int
    text: str = ""
    raw_text: str = ""
    pos: Optional[Dict[str, int]] = None
    children: List['DocNode'] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Compile schema
# ---------------------------------------------------------------------------

def compile_schema(schema_md: str) -> SchemaNode:
    """
    Compile a schema markdown string into a normalized tree structure.

    Args:
        schema_md: The schema markdown string

    Returns:
        Root schema node with compiled tree
    """
    defs = parse_defs(schema_md)
    schema_headings = parse_headings(schema_md)

    nodes = []
    for h in schema_headings:
        header, rule_text, label = split_rule(h['text'])
        optional = bool(re.search(r'\?\s*(?:{|\s*$)', header))
        core = re.sub(r'\?\s*$', '', header).strip()
        matcher = make_matcher(core, defs)
        rules = parse_rules(rule_text)

        nodes.append(SchemaNode(
            depth=h['level'],
            matcher=matcher,
            header_raw=core,
            optional=optional,
            explicitly_optional=optional,
            rules=rules,
            children=[],
            pos=h['pos'],
            label=label
        ))

    # Build tree using depth-based stack
    root = SchemaNode(
        depth=0,
        matcher=Matcher(type='root'),
        optional=True,
        rules={},
        children=[],
        defs=defs
    )
    stack = [root]

    for n in nodes:
        while stack and stack[-1].depth >= n.depth:
            stack.pop()
        stack[-1].children.append(n)
        stack.append(n)

    # Propagate mandatory status
    def propagate(node: SchemaNode):
        for child in node.children:
            propagate(child)
        # Only propagate mandatory status if parent wasn't explicitly marked optional
        if not node.explicitly_optional and any(not c.optional for c in node.children):
            node.optional = False

    propagate(root)
    return root


# ---------------------------------------------------------------------------
# Validate document
# ---------------------------------------------------------------------------

def validate_markdown(doc_md: str, compiled_schema: SchemaNode) -> dict:
    """
    Validate a markdown document against a compiled schema.

    Args:
        doc_md: The document markdown string
        compiled_schema: Compiled schema from compile_schema()

    Returns:
        Dict with 'ok' (bool) and 'errors' (list of ErrorObj)
    """
    doc_headings = parse_headings(doc_md)
    doc_tree = build_doc_tree(doc_headings)
    errors: List[ErrorObj] = []
    compare_siblings(compiled_schema.children, doc_tree.children, 1, doc_md, errors, [])
    return {'ok': len(errors) == 0, 'errors': errors}


# ---------------------------------------------------------------------------
# Defs parsing
# ---------------------------------------------------------------------------

def parse_defs(md: str) -> Dict[str, Dict[str, str]]:
    """
    Parse defs block from schema markdown.

    Extracts regex template definitions from ```defs fenced code blocks.

    Args:
        md: Schema markdown string

    Returns:
        Dict mapping template names to {body, flags}
    """
    lines = md.split('\n')
    defs = {}
    in_defs = False

    for line in lines:
        # Open fence: ```defs (allow trailing spaces or language junk)
        if not in_defs:
            if re.match(r'^(?: {0,3})```defs(?:\s+.*)?\s*$', line):
                in_defs = True
                continue
            continue

        # Close fence: ``` (exactly three or more backticks, optional spaces)
        if re.match(r'^(?: {0,3})```+\s*$', line):
            in_defs = False
            continue

        # Inside defs: NAME=/.../flags, allow comments and blanks
        trimmed = line.strip()
        if not trimmed or trimmed.startswith('#'):
            continue

        eq = trimmed.find('=')
        if eq == -1:
            continue

        name = trimmed[:eq].strip()
        rhs = trimmed[eq + 1:].strip()
        rm = re.match(r'^/([\s\S]+?)/([a-z]*)$', rhs)
        if name and rm:
            defs[name] = {'body': rm.group(1), 'flags': rm.group(2) or ''}

    return defs


def expand_regex_templates(src: str, defs: Optional[Dict[str, Dict[str, str]]]) -> str:
    """
    Expand {{TEMPLATE}} placeholders in regex patterns.

    Runs multiple passes to support nested templates.

    Args:
        src: Source regex pattern string
        defs: Template definitions

    Returns:
        Expanded regex pattern string
    """
    if not defs:
        return src

    prev = None
    # Limit to a few iterations to avoid infinite loops
    for _ in range(5):
        prev = src

        def replacer(match):
            name = match.group(1)
            d = defs.get(name)
            if not d or 'body' not in d:
                return match.group(0)  # keep unresolved for error report
            # Ignore per-def flags here; rely on outer regex flags
            return f"(?:{d['body']})"

        src = re.sub(r'\{\{([A-Z_][A-Z0-9_]*)\}\}', replacer, src)
        if src == prev:
            break

    return src


# ---------------------------------------------------------------------------
# Heading parsing (schema & doc)
# ---------------------------------------------------------------------------

def parse_headings(md: str) -> List[Dict[str, Any]]:
    """
    Parse all markdown headings from a document.

    Skips headings inside fenced code blocks.

    Args:
        md: Markdown text

    Returns:
        List of heading dicts with level, text, and pos
    """
    lines = md.split('\n')
    out = []
    fenced = False
    fence_char = None
    fence_len = 0

    for i, line in enumerate(lines):
        # Detect fences with optional indent and optional language/comments
        open_match = re.match(r'^(?: {0,3})([`~]{3,})([^\r\n]*)$', line)
        if open_match:
            seq = open_match.group(1)
            ch = seq[0]
            if not fenced:
                fenced = True
                fence_char = ch
                fence_len = len(seq)
                continue

        # Detect closing fence (must be same char and >= length, allow trailing spaces)
        if fenced and fence_char:
            close_pattern = rf'^(?: {{0,3}})[{re.escape(fence_char)}]{{{fence_len},}}\s*$'
            if re.match(close_pattern, line):
                fenced = False
                fence_char = None
                fence_len = 0
                continue

        if fenced:
            continue

        # Parse heading
        m = re.match(r'^(#{1,6})\s+(.*)$', line)
        if m:
            out.append({
                'level': len(m.group(1)),
                'text': m.group(2).strip(),
                'pos': {'line': i + 1, 'column': 1}
            })

    return out


def build_doc_tree(headings: List[Dict[str, Any]]) -> DocNode:
    """
    Build a tree structure from a flat list of headings.

    Args:
        headings: List of heading dicts

    Returns:
        Root doc node
    """
    root = DocNode(depth=0, children=[])
    stack = [root]

    for h in headings:
        node = DocNode(
            depth=h['level'],
            text=strip_trailing_html_comment(h['text']),
            raw_text=h['text'],
            pos=h['pos'],
            children=[]
        )
        while stack and stack[-1].depth >= node.depth:
            stack.pop()
        stack[-1].children.append(node)
        stack.append(node)

    return root


# ---------------------------------------------------------------------------
# Schema parsing helpers
# ---------------------------------------------------------------------------

def split_rule(txt: str) -> Tuple[str, str, Optional[str]]:
    """
    Split a schema heading line into header, rule text, and optional label.

    Args:
        txt: Schema heading text

    Returns:
        Tuple of (header, rule_text, label)
    """
    # Extract optional [Label] prefix
    label = None
    remaining = txt
    label_match = re.match(r'^\[([^\]]+)\](.*)$', txt)
    if label_match:
        label = label_match.group(1).strip()
        remaining = label_match.group(2).strip()

    # Extract rules {...}
    m = re.search(r'\{([^}]*)\}(?:\s*<!--[\s\S]*?-->)?\s*$', remaining)
    if not m:
        return remaining.strip(), '', label
    return remaining[:m.start()].strip(), m.group(1).strip(), label


def make_matcher(core: str, defs: Optional[Dict[str, Dict[str, str]]]) -> Matcher:
    """
    Create a matcher object from a schema heading core.

    Args:
        core: Core heading pattern (exact, regex, or wildcard)
        defs: Template definitions

    Returns:
        Matcher object
    """
    if core == '*':
        return Matcher(type='wildcard')

    # Exact match with quotes
    q = re.match(r'^"([\s\S]+)"$', core)
    if q:
        return Matcher(type='exact', value=q.group(1))

    # Regex match
    r = re.match(r'^/([\s\S]+)/([a-z]*)$', core)
    if r:
        src = r.group(1)
        flags = r.group(2) or ''

        # Expand {{TEMPLATES}}
        src = expand_regex_templates(src, defs)

        # If any {{...}} remain, fail fast with clear schema error
        if re.search(r'\{\{[^}]+\}\}', src):
            raise ValueError(
                f"Unresolved template(s) in regex: /{src}/{flags}. "
                f"Check your ```defs block and closing fence."
            )

        # Convert flags to Python re flags
        re_flags = 0
        if 'i' in flags:
            re_flags |= re.IGNORECASE
        if 'm' in flags:
            re_flags |= re.MULTILINE
        if 's' in flags:
            re_flags |= re.DOTALL
        # Python re module handles Unicode by default in Python 3

        return Matcher(type='regex', pattern=re.compile(src, re_flags))

    # Bare text = exact
    return Matcher(type='exact', value=core)


def parse_rules(rule_text: str) -> Dict[str, Any]:
    """
    Parse rule object text into a dict.

    Args:
        rule_text: Text inside {...}

    Returns:
        Dict of rules
    """
    if not rule_text:
        return {}

    out = {}
    for part in split_top_level(rule_text, ','):
        if ':' not in part:
            continue
        k, v_raw = part.split(':', 1)
        k = k.strip()
        v_raw = v_raw.strip()
        if k:
            out[k] = parse_rule_value(v_raw)

    return out


def split_top_level(s: str, sep: str) -> List[str]:
    """
    Split a string by separator, respecting parenthesis depth.

    Args:
        s: String to split
        sep: Separator character

    Returns:
        List of parts
    """
    cur = ''
    depth = 0
    out = []

    for ch in s:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1

        if ch == sep and depth == 0:
            if cur.strip():
                out.append(cur.strip())
            cur = ''
        else:
            cur += ch

    if cur.strip():
        out.append(cur.strip())

    return out


def parse_rule_value(v: str) -> Any:
    """
    Parse a single rule value.

    Args:
        v: Value string

    Returns:
        Parsed value (bool, int, dict, or string)
    """
    if not v:
        return True
    if v == 'true':
        return True
    if v == 'false':
        return False
    if re.match(r'^\d+$', v):
        return int(v)
    if v == 'any':
        return {'kind': 'any'}

    # regex wrapper: regex(/.../flags)
    m = re.match(r'^regex\(\s*(\/.*\/[a-z]*)\s*\)$', v)
    if m:
        r = re.match(r'^/([\s\S]+)/([a-z]*)$', m.group(1))
        if r:
            flags = 0
            if 'i' in r.group(2):
                flags |= re.IGNORECASE
            if 'm' in r.group(2):
                flags |= re.MULTILINE
            if 's' in r.group(2):
                flags |= re.DOTALL
            return {'kind': 'regex', 're': re.compile(r.group(1), flags)}

    # paragraphs(1..3)
    m = re.match(r'^paragraphs\((\d+)\.\.(\d+)\)$', v)
    if m:
        return {'kind': 'paragraphs', 'min': int(m.group(1)), 'max': int(m.group(2))}

    # list(>=n)
    m = re.match(r'^list\(\s*>=\s*(\d+)\s*\)$', v)
    if m:
        return {'kind': 'list', 'minItems': int(m.group(1))}

    # table(>=r,>=c)
    m = re.match(r'^table\(\s*>=\s*(\d+)\s*,\s*>=\s*(\d+)\s*\)$', v)
    if m:
        return {'kind': 'table', 'minRows': int(m.group(1)), 'minCols': int(m.group(2))}

    # code(lang=/.../)
    m = re.match(r'^code\(\s*lang\s*=\s*(\/.*\/[a-z]*)\s*\)$', v)
    if m:
        r = re.match(r'^/([\s\S]+)/([a-z]*)$', m.group(1))
        if r:
            flags = 0
            if 'i' in r.group(2):
                flags |= re.IGNORECASE
            if 'm' in r.group(2):
                flags |= re.MULTILINE
            if 's' in r.group(2):
                flags |= re.DOTALL
            return {'kind': 'code', 'lang': re.compile(r.group(1), flags)}

    # fallback raw
    return v


# ---------------------------------------------------------------------------
# Validation core
# ---------------------------------------------------------------------------

def format_level(level: int, label: Optional[str]) -> str:
    """
    Format level description with optional label.

    Args:
        level: Heading level
        label: Optional human-friendly label

    Returns:
        Formatted level description
    """
    if label:
        return f"level {level} ({label})"
    return f"level {level}"


def compare_siblings(
    schema_sibs: List[SchemaNode],
    doc_sibs: List[DocNode],
    level: int,
    doc_md: str,
    errors: List[ErrorObj],
    path_stack: List[str]
):
    """
    Compare document siblings against schema siblings.

    Main validation logic for matching headings and recursing.

    Args:
        schema_sibs: Schema sibling nodes
        doc_sibs: Document sibling nodes
        level: Current heading level
        doc_md: Full document markdown
        errors: List to accumulate errors
        path_stack: Current path for error reporting
    """
    wildcard = None
    seq = []
    for s in schema_sibs:
        if s.matcher.type == 'wildcard':
            wildcard = s
        else:
            seq.append(s)

    i = 0  # ordered matching across siblings
    matched: List[List[DocNode]] = [[] for _ in seq]
    extras = []

    for d in doc_sibs:
        j = find_next_accepting(seq, d.text, i)
        if j >= i and j != -1:
            matched[j].append(d)
            i = j  # allow repeats in this slot via min/maxOccurs
        elif wildcard:
            extras.append(d)
        else:
            # Try to determine the expected schema node for better error message
            expected_node, diagnostic_hints = heading_diagnostics(seq, d.text, i)
            level_desc = format_level(level, expected_node.label if expected_node else None)

            push_error(errors, ErrorObj(
                code='unexpected-heading',
                message=f'Unexpected heading "{heading_label(d)}" at {level_desc}' +
                        (' ' + ' '.join(diagnostic_hints) if diagnostic_hints else ''),
                path=' > '.join(path_stack + [heading_label(d)]),
                line=d.pos['line'] if d.pos else None,
                column=d.pos.get('column') if d.pos else None,
                expected=[match_desc(s.matcher) for s in seq],
                actual=d.raw_text or d.text,
                schema_line=expected_node.pos.get('line') if expected_node and expected_node.pos else None,
                hints=diagnostic_hints
            ))

            hint = diagnose_date_range_token(d.raw_text or d.text)
            if hint:
                push_error(errors, ErrorObj(
                    code='date-range-token',
                    message=hint,
                    path=' > '.join(path_stack + [d.raw_text or d.text]),
                    line=d.pos['line'] if d.pos else None
                ))

            # Best-effort: also validate content against plausible schema slots
            candidates = []
            if i < len(seq):
                candidates.append(seq[i])
            if i > 0 and i - 1 < len(seq):
                candidates.append(seq[i - 1])

            seen = set()
            for s in candidates:
                if not s or id(s) in seen:
                    continue
                seen.add(id(s))
                try:
                    validate_content_slice(s, d, doc_md, errors, path_stack + [heading_label(d)])
                except:
                    pass

    # Missing / min / max occurrences
    for k, s in enumerate(seq):
        occ = len(matched[k])
        # If explicitly optional (marked with ?), default minOccurs to 0, otherwise 1
        default_min = 0 if s.explicitly_optional else 1
        min_o = s.rules.get('minOccurs', default_min)
        max_o = s.rules.get('maxOccurs', float('inf'))

        if not s.optional and occ == 0:
            level_desc = format_level(level, s.label)
            push_error(errors, ErrorObj(
                code='missing-heading',
                message=f'Missing mandatory heading {match_desc(s.matcher)} at {level_desc}',
                path=' > '.join(path_stack) or '(root)',
                expected=match_desc(s.matcher)
            ))

        if occ < min_o:
            level_desc = format_level(level, s.label)
            push_error(errors, ErrorObj(
                code='min-occurs',
                message=f'Expected at least {min_o} occurrence(s) of {match_desc(s.matcher)} at {level_desc}',
                path=' > '.join(path_stack) or '(root)',
                expected={'minOccurs': min_o},
                actual={'occurrences': occ}
            ))

        # If we didn't find any matches and this is a regex header, try to give a token-level hint
        if occ == 0:
            maybe_hint_on_near_miss_children(s, doc_sibs, errors, path_stack)

        if occ > max_o:
            node = matched[k][int(max_o)] if int(max_o) < len(matched[k]) else matched[k][-1]
            level_desc = format_level(level, s.label)
            push_error(errors, ErrorObj(
                code='max-occurs',
                message=f'Expected at most {int(max_o)} occurrence(s) of {match_desc(s.matcher)} at {level_desc}',
                path=' > '.join(path_stack + [node.text if node else '']),
                line=node.pos['line'] if node and node.pos else None,
                column=node.pos.get('column') if node and node.pos else None,
                expected={'maxOccurs': int(max_o)},
                actual={'occurrences': occ}
            ))

    # Validate content + recurse
    for k, s in enumerate(seq):
        for d in matched[k]:
            validate_content_slice(s, d, doc_md, errors, path_stack + [heading_label(d)])
            compare_siblings(s.children, d.children, level + 1, doc_md, errors, path_stack + [heading_label(d)])

    # Wildcard children
    if wildcard:
        for d in extras:
            validate_content_slice(wildcard, d, doc_md, errors, path_stack + [heading_label(d)])
            compare_siblings(wildcard.children, d.children, level + 1, doc_md, errors, path_stack + [heading_label(d)])


def find_next_accepting(schema_seq: List[SchemaNode], text: str, start: int) -> int:
    """
    Find the next schema node that accepts the given text.

    Args:
        schema_seq: Sequence of schema nodes
        text: Heading text to match
        start: Starting index

    Returns:
        Index of matching node, or -1 if none
    """
    for j in range(start, len(schema_seq)):
        if match_header(schema_seq[j].matcher, text):
            return j
    return -1


def match_header(m: Matcher, text: str) -> bool:
    """
    Check if a heading matches a matcher.

    Args:
        m: Matcher object
        text: Heading text

    Returns:
        True if matches
    """
    if m.type == 'wildcard':
        return True
    if m.type == 'exact':
        return text == m.value
    if m.type == 'regex' and m.pattern:
        return bool(m.pattern.match(text))
    return False


def match_desc(m: Matcher) -> str:
    """
    Get a human-readable description of a matcher.

    Args:
        m: Matcher object

    Returns:
        Description string
    """
    if m.type == 'wildcard':
        return '*'
    if m.type == 'exact':
        return f'"{m.value}"'
    if m.type == 'regex' and m.pattern:
        s = m.pattern.pattern
        return s[:157] + '…' if len(s) > 160 else s
    return '(unknown)'


def heading_diagnostics(seq, text, start):
    """Explain a failed match without changing acceptance or guessing regex intent."""
    earlier = [s for s in seq[:start] if match_header(s.matcher, text)]
    if earlier:
        node = earlier[0]
        return node, ["Heading matches an earlier schema rule but appears out of order."]
    aliases = {
        "jan": "January", "feb": "February", "mar": "March", "apr": "April",
        "may": "May", "jun": "June", "jul": "July", "aug": "August", "sep": "September",
        "sept": "September", "oct": "October", "nov": "November", "dec": "December",
    }
    # Examine only a terminal parenthesised date field. Never rewrite body text,
    # names, organisations or arbitrary regex patterns.
    date = re.search(r"\(([^()\n]*\d{4}[^()\n]*)\)\s*$", text)
    if date:
        hints = []
        def expand(m):
            literal = m.group(1)
            replacement = aliases.get(literal.rstrip(".").lower())
            if not replacement or literal == replacement:
                return m.group(0)
            hints.append(f'Month token "{literal}" is not accepted here; use "{replacement}".')
            return replacement + m.group(2)
        candidate_date = re.sub(r"\b([A-Za-z]{3,4}\.?)(\s+)(?=\d{4}\b)", expand, date.group(1))
        candidate = text[:date.start(1)] + candidate_date + text[date.end(1):]
        matches = [s for s in seq[start:] if s.matcher.type == "regex" and match_header(s.matcher, candidate)]
        if candidate != text and len(matches) == 1:
            return matches[0], list(dict.fromkeys(hints))
    return (seq[start] if start < len(seq) else None), []
def diagnose_date_range_token(s: str) -> Optional[str]:
    """
    Diagnose common date range token mistakes.

    Args:
        s: Heading text

    Returns:
        Hint message or None
    """
    # flags the two most common mistakes we care about
    if re.search(r'\(\s*\d{4}\s*/\s*\d{4}\s*\)', s):
        return 'Found "/" between years; expected "-" or "–".'
    if re.search(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\s+to\s+(?:Present|\w+ \d{4})\b', s, re.IGNORECASE):
        return 'Found "to" in date range; use "-" or "–" instead.'
    return None


def heading_label(n: DocNode) -> str:
    """
    Get a label for a document heading node.

    Args:
        n: Document node

    Returns:
        Label string
    """
    if n:
        return n.raw_text or n.text or '(unknown heading)'
    return '(unknown heading)'


# ---------------------------------------------------------------------------
# Content slice checking
# ---------------------------------------------------------------------------

def validate_content_slice(
    schema_node: SchemaNode,
    doc_node: DocNode,
    doc_md: str,
    errors: List[ErrorObj],
    path: List[str]
):
    """
    Validate the content under a heading.

    Args:
        schema_node: Schema node with content rules
        doc_node: Document node
        doc_md: Full document markdown
        errors: List to accumulate errors
        path: Current path for error reporting
    """
    rule = schema_node.rules.get('content')
    if not rule:
        return

    slice_text = get_section_slice(doc_md, doc_node)

    # any
    if rule == 'any' or (isinstance(rule, dict) and rule.get('kind') == 'any'):
        return

    # regex
    if isinstance(rule, dict) and rule.get('kind') == 'regex':
        if not rule['re'].search(slice_text):
            push_error(errors, ErrorObj(
                code='content-mismatch',
                message=f'Content under "{heading_label(doc_node)}" does not match {rule["re"].pattern}',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None,
                expected=rule['re'].pattern,
                actual=slice_text[:160] + ('…' if len(slice_text) > 160 else '')
            ))
        return

    # paragraphs
    if isinstance(rule, dict) and rule.get('kind') == 'paragraphs':
        paras = [p.strip() for p in re.split(r'\n\s*\n', slice_text) if p.strip()]
        if len(paras) < rule['min'] or len(paras) > rule['max']:
            push_error(errors, ErrorObj(
                code='paragraph-count',
                message=f'Expected {rule["min"]}..{rule["max"]} paragraph(s) under "{heading_label(doc_node)}", found {len(paras)}.',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None,
                expected={'min': rule['min'], 'max': rule['max']},
                actual={'paragraphs': len(paras)}
            ))
        return

    # list
    if isinstance(rule, dict) and rule.get('kind') == 'list':
        bullets = re.findall(r'^\s*[-*+]\s+', slice_text, re.MULTILINE)
        numbers = re.findall(r'^\s*\d+\.\s+', slice_text, re.MULTILINE)
        count = len(bullets) + len(numbers)
        min_items = rule.get('minItems', 0)
        if count < min_items:
            push_error(errors, ErrorObj(
                code='list-items',
                message=f'List under "{heading_label(doc_node)}" has {count} item(s); expected ≥ {min_items}. Add more "- " or "1. " items.',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None,
                expected={'minItems': min_items},
                actual={'items': count}
            ))
        return

    # table
    if isinstance(rule, dict) and rule.get('kind') == 'table':
        lines = slice_text.split('\n')
        sep_idx = -1
        for idx, l in enumerate(lines):
            if re.search(r'\|?\s*:?-{3,}:?\s*\|', l):
                sep_idx = idx
                break

        if sep_idx == -1:
            push_error(errors, ErrorObj(
                code='table-missing',
                message=f'Expected a Markdown table under "{heading_label(doc_node)}". Add a header row, a separator (---), and data rows.',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None
            ))
            return

        header_cols = max(0, len(lines[sep_idx].split('|')) - 2)
        data_rows = len([l for l in lines[sep_idx + 1:] if '|' in l])
        min_rows = rule.get('minRows', 0)
        min_cols = rule.get('minCols', 0)

        if data_rows < min_rows or header_cols < min_cols:
            push_error(errors, ErrorObj(
                code='table-size',
                message=f'Table under "{heading_label(doc_node)}" too small: rows={data_rows}, cols={header_cols}; expected rows ≥ {min_rows}, cols ≥ {min_cols}.',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None,
                expected={'minRows': min_rows, 'minCols': min_cols},
                actual={'rows': data_rows, 'cols': header_cols}
            ))
        return

    # code(lang=...)
    if isinstance(rule, dict) and rule.get('kind') == 'code':
        fence_pattern = re.compile(r'```+\s*([A-Za-z0-9+_-]*)[\s\S]*?```+')
        ok = False
        found_langs = set()
        for m in fence_pattern.finditer(slice_text):
            lang = (m.group(1) or '').strip()
            if lang:
                found_langs.add(lang)
            if rule['lang'].match(lang):
                ok = True
                break

        if not ok:
            push_error(errors, ErrorObj(
                code='code-lang',
                message=f'Expected a fenced code block with language matching {rule["lang"].pattern} under "{heading_label(doc_node)}".',
                path=' > '.join(path),
                line=doc_node.pos['line'] if doc_node.pos else None,
                expected=rule['lang'].pattern,
                actual=', '.join(found_langs) if found_langs else '(no fenced code blocks found)'
            ))
        return


def get_section_slice(doc_md: str, doc_node: DocNode) -> str:
    """
    Extract the text slice for a section (between heading and next same/higher level heading).

    Args:
        doc_md: Full document markdown
        doc_node: Document node

    Returns:
        Section text slice
    """
    lines = doc_md.split('\n')
    start_line = doc_node.pos['line'] if doc_node.pos else 1

    heading_re = re.compile(r'^(#{1,6})\s+')
    end_line = len(lines) + 1

    for i in range(start_line, len(lines)):
        m = heading_re.match(lines[i])
        if m:
            level = len(m.group(1))
            if level <= doc_node.depth:
                end_line = i + 1
                break

    body = '\n'.join(lines[start_line:end_line - 1])
    return body.strip()


def strip_trailing_html_comment(s: str) -> str:
    """
    Remove trailing HTML comment from a heading.

    Args:
        s: Heading text

    Returns:
        Text with comment removed
    """
    return re.sub(r'\s*<!--[\s\S]*?-->\s*$', '', s).strip()


def maybe_hint_on_near_miss_children(
    schema_node: SchemaNode,
    doc_siblings: List[DocNode],
    errors: List[ErrorObj],
    path_stack: List[str]
):
    """
    Provide hints for near-miss headings (e.g., date range token errors).

    Args:
        schema_node: Schema node
        doc_siblings: Document sibling nodes
        errors: List to accumulate errors
        path_stack: Current path
    """
    # Only for regex headers
    if not schema_node or not schema_node.matcher or schema_node.matcher.type != 'regex':
        return

    if not schema_node.matcher.pattern:
        return

    for d in doc_siblings:
        # Skip headings that already match the schema regex
        if schema_node.matcher.pattern.match(d.text):
            continue

        # Look for likely date-range token mistakes to emit a helpful hint
        hint = diagnose_date_range_token(d.raw_text or d.text)
        if hint:
            errors.append(ErrorObj(
                code='date-range-token',
                message=hint,
                path=' > '.join(path_stack + [d.raw_text or d.text]),
                line=d.pos['line'] if d.pos else None
            ))


def push_error(arr: List[ErrorObj], e: ErrorObj):
    """
    Add an error to the list.

    Args:
        arr: Error list
        e: Error object
    """
    arr.append(e)


# ---------------------------------------------------------------------------
# Back-compat aliases
# ---------------------------------------------------------------------------

def compile_schema_md(schema_md: str) -> SchemaNode:
    """Backward compatibility alias for compile_schema."""
    return compile_schema(schema_md)
