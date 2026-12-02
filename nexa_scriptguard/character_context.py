"""Internal lexical and Unicode observations. Never serialize source characters."""
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
import token
import tokenize
from time import monotonic
import unicodedata

from .unicode_properties import CharacterProperties, UCD_VERSION, load_unicode_snapshot


@dataclass(frozen=True)
class CodePointObservation:
    value: int
    start: int
    end: int
    properties: CharacterProperties
    property_version: str = UCD_VERSION


def inspect_codepoint(inspection, index: int) -> CodePointObservation:
    coordinates = inspection.coordinates
    start = coordinates.byte_from_codepoint(index)
    end = coordinates.byte_from_codepoint(index + 1)
    character = inspection._text[index]
    return CodePointObservation(ord(character), start, end,
                                load_unicode_snapshot().properties(character))


@dataclass(frozen=True)
class LexicalSpan:
    kind: str
    start: int  # Original bytes, inclusive
    end: int  # Original bytes, exclusive


@dataclass(frozen=True)
class LexicalContext:
    spans: tuple[LexicalSpan, ...]
    complete: bool
    reason: str | None = None


@dataclass(frozen=True)
class NormalizationComparison:
    unicode_version: str
    equal_by_form: tuple[tuple[str, bool], ...]


def compare_normalization(left: str, right: str) -> NormalizationComparison:
    if max(len(left), len(right)) > 4096:
        raise ValueError("Normalization comparison exceeds the character budget")
    forms = ("NFC", "NFD", "NFKC", "NFKD")
    return NormalizationComparison(unicodedata.unidata_version, tuple(
        (form, unicodedata.normalize(form, left) == unicodedata.normalize(form, right))
        for form in forms
    ))


@dataclass(frozen=True)
class BidiBalance:
    unmatched_closers: int
    unclosed_openers: int
    implicit_embedding_closures: int
    complete: bool


def bidi_balance(text: str) -> BidiBalance:
    """Check explicit nesting in one lexical span, without resolving visual order."""
    if len(text) > 4096:
        return BidiBalance(0, 0, 0, False)
    stack = []
    unmatched = unclosed = implicit = 0
    for character in text:
        point = ord(character)
        if 0x202A <= point <= 0x202E and point != 0x202C:
            stack.append("embedding")
        elif 0x2066 <= point <= 0x2068:
            stack.append("isolate")
        elif point == 0x202C:
            if stack and stack[-1] == "embedding":
                stack.pop()
            else:
                unmatched += 1
        elif point == 0x2069:
            if "isolate" not in stack:
                unmatched += 1
            else:
                while stack.pop() == "embedding":
                    implicit += 1
        elif unicodedata.bidirectional(character) == "B":
            unclosed += len(stack)
            stack.clear()
        if len(stack) > 125:
            return BidiBalance(unmatched, unclosed, implicit, False)
    return BidiBalance(unmatched, unclosed + len(stack), implicit, True)


_PYTHON_KINDS = {token.NAME: "name", token.STRING: "string", tokenize.COMMENT: "comment"}
_BASH_KINDS = {
    "comment": "comment", "string": "string", "raw_string": "string",
    "variable_name": "name", "command_name": "command", "heredoc_body": "heredoc",
}


def _python_tokens(text, index):
    logical = text.replace("\r\n", "\n").replace("\r", "\n")
    for item in tokenize.generate_tokens(StringIO(logical).readline):
        if item.type == token.ERRORTOKEN:
            raise ValueError("Unreliable Python token stream")
        kind = _PYTHON_KINDS.get(item.type)
        if kind:
            start = index.byte_from_codepoint(index.from_line(*item.start))
            end = index.byte_from_codepoint(index.from_line(*item.end))
            yield LexicalSpan(kind, start, end)
        else:
            yield None


def _bash_nodes(data):
    from tree_sitter import Language, Parser
    import tree_sitter_bash

    tree = Parser(Language(tree_sitter_bash.language())).parse(data)
    cursor = tree.walk()
    while True:
        node = cursor.node
        if node.is_error or node.is_missing:
            raise ValueError("Unreliable Bash syntax region")
        kind = _BASH_KINDS.get(node.type)
        yield LexicalSpan(kind, node.start_byte, node.end_byte) if kind else None
        if node.type == "command":
            command = node.child_by_field_name("name")
            if command is not None and data[command.start_byte:command.end_byte] == b"alias":
                for argument in node.children_by_field_name("argument"):
                    if argument.type in {"word", "concatenation"}:
                        raw = data[argument.start_byte:argument.end_byte]
                        name, separator, _ = raw.partition(b"=")
                        if name and separator:
                            yield LexicalSpan("alias", argument.start_byte, argument.start_byte + len(name))
        if cursor.goto_first_child():
            continue
        while not cursor.goto_next_sibling():
            if not cursor.goto_parent():
                return


def lexical_context(inspection, data: bytes) -> LexicalContext:
    limits = inspection._limits
    support = inspection.language_support
    if support.parsing != "available" or inspection._text is None:
        return LexicalContext((), False, "Unavailable for this source and parser")
    if len(data) != inspection.size or sha256(data).hexdigest() != inspection.sha256:
        raise ValueError("Lexical context requires the original snapshot")
    # Both parser calls can allocate before yielding and cannot be interrupted.
    if len(data) > min(256 * 1024, limits.max_memory_bytes // 256):
        return LexicalContext((), False, "Lexical input budget exceeded")
    deadline = monotonic() + limits.timeout_seconds
    spans = []
    try:
        index = inspection.coordinates
        stream = (_python_tokens(inspection._text, index) if inspection._language == ".py"
                  else _bash_nodes(data))
        for count, span in enumerate(stream, 1):
            if count > limits.max_ast_nodes or monotonic() >= deadline:
                return LexicalContext(tuple(spans), False, "Lexical traversal budget exceeded")
            if span is not None:
                index.codepoint_from_byte(span.start)
                index.codepoint_from_byte(span.end)
                spans.append(span)
    except (ImportError, ValueError, SyntaxError, tokenize.TokenError):
        return LexicalContext(tuple(spans), False, "Lexical context unavailable or incomplete")
    return LexicalContext(tuple(spans), True)


def lexical_bidi_balance(inspection, span: LexicalSpan) -> BidiBalance:
    index = inspection.coordinates
    start = index.codepoint_from_byte(span.start)
    end = index.codepoint_from_byte(span.end)
    if end < start:
        raise ValueError("Reversed lexical span")
    if end - start > 4096:
        return BidiBalance(0, 0, 0, False)
    return bidi_balance(inspection._text[start:end])
