"""
query_parser.py  -  tiny query language on top of ranked retrieval.

Syntax
    robots aliens                    plain words        -> ranked (soft) terms
    "time travel"                    phrase             -> must match, adjacent
    genre:mecha   title:naruto       field filter       -> must match in that field
    genre:"slice of life"            field phrase
    -zombie   -genre:comedy          exclusion          -> must NOT match
    a AND b   a OR b   NOT a         explicit boolean   (UPPERCASE operators only)
    ( ... )                          grouping (only meaningful with AND/OR/NOT)

Two modes
    ranked   : no AND / OR / NOT in the query.  Phrases, field filters and
               exclusions are hard constraints; plain words are just ranked.
    boolean  : at least one AND / OR / NOT.  The whole expression is a hard
               boolean filter (adjacent factors are implicitly ANDed); the
               matching docs are then ranked by the chosen model.

Lowercase 'and' / 'or' / 'not' are ordinary words, so natural-language queries
like "cats and dogs" still work.

AST nodes (tuples):
    ("term", field|None, text)   ("phrase", field|None, text)
    ("and", [nodes])  ("or", [nodes])  ("not", node)
"""
import re

_TOKEN_RE = re.compile(r'"[^"]*"|\(|\)|[^\s()"]+')
_FIELD_RE = re.compile(r"^(title|genre):(.*)$", re.IGNORECASE)
_OPS = ("AND", "OR", "NOT")


class ParsedQuery:
    def __init__(self, root, explicit):
        self.root = root
        self.explicit = explicit      # True -> boolean mode

    @property
    def mode(self):
        return "boolean" if self.explicit else "ranked"

    def top_level_items(self):
        if self.root is None:
            return []
        return self.root[1] if self.root[0] == "and" else [self.root]


class _Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def parse_or(self):
        parts = [self.parse_and()]
        while self.peek() == "OR":
            self.take()
            parts.append(self.parse_and())
        parts = [p for p in parts if p is not None]
        if not parts:
            return None
        return parts[0] if len(parts) == 1 else ("or", parts)

    def parse_and(self):
        parts = []
        first = self.parse_not()
        if first is not None:
            parts.append(first)
        while self.peek() is not None and self.peek() not in ("OR", ")"):
            if self.peek() == "AND":
                self.take()
                continue
            node = self.parse_not()          # adjacent factor -> implicit AND
            if node is not None:
                parts.append(node)
        if not parts:
            return None
        return parts[0] if len(parts) == 1 else ("and", parts)

    def parse_not(self):
        tok = self.peek()
        if tok == "NOT":
            self.take()
            inner = self.parse_not()
            return ("not", inner) if inner is not None else None
        if tok == "-":                                     # -"a phrase"
            self.take()
            inner = self.parse_atom()
            return ("not", inner) if inner is not None else None
        if tok and tok.startswith("-") and len(tok) > 1 and not tok.startswith('-"'):
            self.t[self.i] = tok[1:]                       # -word / -genre:x
            inner = self.parse_atom()
            return ("not", inner) if inner is not None else None
        return self.parse_atom()

    def parse_atom(self):
        tok = self.peek()
        if tok is None or tok == ")":
            return None
        self.take()
        if tok in ("AND", "OR"):                           # stray operator: skip
            return None
        if tok == "(":
            node = self.parse_or()
            if self.peek() == ")":
                self.take()
            return node
        if tok.startswith('"'):
            return ("phrase", None, tok.strip('"'))
        m = _FIELD_RE.match(tok)
        if m:
            field, rest = m.group(1).lower(), m.group(2)
            if rest:
                return ("term", field, rest.strip('"'))
            nxt = self.peek()
            if nxt and nxt.startswith('"'):
                self.take()
                return ("phrase", field, nxt.strip('"'))
            return None
        return ("term", None, tok)


def parse(query: str) -> ParsedQuery:
    tokens = _TOKEN_RE.findall(query)
    explicit = any(t in _OPS for t in tokens)
    if not explicit:
        tokens = [t for t in tokens if t not in ("(", ")")]   # parens are just noise here

    parser = _Parser(tokens)
    nodes = []
    while parser.peek() is not None:
        if parser.peek() == ")":                              # stray ')'
            parser.take()
            continue
        node = parser.parse_or()
        if node is not None:
            nodes.append(node)
    if not nodes:
        root = None
    else:
        root = nodes[0] if len(nodes) == 1 else ("and", nodes)
    return ParsedQuery(root, explicit)


def describe(node) -> str:
    """Human-readable rendering of the AST (shown in the UI)."""
    if node is None:
        return "(empty)"
    kind = node[0]
    if kind == "term":
        return f"{node[1]}:{node[2]}" if node[1] else node[2]
    if kind == "phrase":
        body = f'"{node[2]}"'
        return f"{node[1]}:{body}" if node[1] else body
    if kind == "not":
        return f"NOT {describe(node[1])}"
    joiner = " AND " if kind == "and" else " OR "
    return "(" + joiner.join(describe(c) for c in node[1]) + ")"
