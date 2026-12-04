"""Bounded, private identity observations for selected source constructs."""
import ast
from dataclasses import dataclass, replace
from hashlib import sha256
import re
from time import monotonic
import unicodedata

from .character_context import LexicalSpan, lexical_context
from .confusables import canonical_decomposition, internal_skeleton
from .unicode_properties import load_unicode_snapshot, UCD_VERSION


class IdentityLimit(ValueError):
    """Budget failures contain only fixed diagnostic text."""


@dataclass(frozen=True)
class IdentityRelation:
    first: LexicalSpan
    second: LexicalSpan
    scope_offset: int
    binary_distinct: bool
    canonical_equivalent: bool
    skeleton_match: bool
    mixed_script: bool
    identity_collision: bool
    possible_confusion: bool


@dataclass(frozen=True)
class IdentityAnalysis:
    relations: tuple[IdentityRelation, ...]
    compared: int
    unresolved: int
    complete: bool
    reason: str | None = None
    unicode_data_version: str = UCD_VERSION
    python_identity_version: str = unicodedata.unidata_version


def _has_scope_directives(scope):
    stack = list(scope.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            return True
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            stack.extend(ast.iter_child_nodes(node))
    return False


def _python_binders(inspection, deadline, node_limit):
    tree = ast.parse(inspection._text)
    index = inspection.coordinates
    for count, _ in enumerate(ast.walk(tree), 1):
        if count > node_limit or monotonic() >= deadline:
            raise IdentityLimit("AST traversal budget exceeded")
    scopes = [(tree, 0)]
    while scopes:
        scope, offset = scopes.pop()
        if monotonic() >= deadline:
            raise IdentityLimit("Source identity time budget exceeded")
        if scope is not tree and _has_scope_directives(scope):
            yield None
            continue
        for statement in scope.body:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = index.from_python_ast(statement.lineno, statement.col_offset)
                scopes.append((statement, index.byte_from_codepoint(start)))
                continue
            if isinstance(statement, ast.Assign):
                targets = statement.targets
            elif isinstance(statement, ast.AugAssign) or (
                isinstance(statement, ast.AnnAssign) and statement.value is not None
            ):
                targets = [statement.target]
            else:
                yield None
                continue
            for target in targets:
                if isinstance(target, ast.Name):
                    start = index.from_python_ast(target.lineno, target.col_offset)
                    end = index.from_python_ast(target.end_lineno, target.end_col_offset)
                    yield (offset, "python-binding", "name", start, end, target.id)
                else:
                    yield None


def _static_shell_word(raw: str) -> bool:
    return (bool(raw) and all(char.isalnum() or char in "_-." or unicodedata.category(char).startswith("M")
                              for char in raw))


def _mixed_script(raw, snapshot):
    common = None
    for character in raw:
        properties = snapshot.properties(character)
        scripts = set(properties.script_extensions) - {"Zyyy", "Zinh", "Zzzz"}
        if not scripts:
            continue
        common = scripts if common is None else common.intersection(scripts)
        if not common:
            return True
    return False


def analyze_source_identity(inspection, data: bytes, *, max_identifiers=1024,
                            max_length=256, max_comparisons=2048) -> IdentityAnalysis:
    """Return offsets and classifications only. The scope is intentionally conservative."""
    if not 1 <= max_length <= 256 or not 1 <= max_identifiers <= 4096 or not 1 <= max_comparisons <= 8192:
        raise ValueError("Invalid source identity limits")
    limits = inspection._limits
    if len(data) != inspection.size or sha256(data).hexdigest() != inspection.sha256:
        raise ValueError("Identity analysis requires the original snapshot")
    if not inspection.representation_decoded or inspection.language_support.parsing != "available":
        return IdentityAnalysis((), 0, 0, False, "Unsupported source representation")
    # Account for data table initialization, parser allocations and comparison state.
    if (limits.max_memory_bytes < 32 * 1024 * 1024
            or len(data) > min(256 * 1024, limits.max_memory_bytes // 256)):
        return IdentityAnalysis((), 0, 0, False, "Source identity memory budget exceeded")
    deadline = monotonic() + limits.timeout_seconds
    relations = []
    compared = unresolved = count = 0
    complete = True
    reason = None
    known = {}
    skeleton_groups = {}
    identity_groups = {}
    try:
        index = inspection.coordinates
        snapshot = load_unicode_snapshot()
        if inspection._language == ".py":
            candidates = _python_binders(inspection, deadline, limits.max_ast_nodes)
        else:
            bounded = replace(inspection, _limits=replace(limits, max_ast_nodes=min(limits.max_ast_nodes, 16384)))
            context = lexical_context(bounded, data)
            complete, reason = context.complete, context.reason
            candidates = (
                (0, "shell-variable" if span.kind == "name" else "shell-command", span.kind,
                 index.codepoint_from_byte(span.start), index.codepoint_from_byte(span.end), None)
                for span in context.spans if span.kind in {"name", "command", "alias"}
            )
        for candidate in candidates:
            if monotonic() >= deadline:
                raise IdentityLimit("Source identity time budget exceeded")
            if candidate is None:
                unresolved += 1
                continue
            scope, namespace, kind, start, end, parser_identity = candidate
            count += 1
            if count > max_identifiers:
                raise IdentityLimit("Source identifier count budget exceeded")
            if end - start > max_length:
                unresolved += 1
                complete, reason = False, "Source identifier length budget exceeded"
                continue
            raw = inspection._text[start:end]
            if parser_identity is not None:
                if not raw.isidentifier() or unicodedata.normalize("NFKC", raw) != parser_identity:
                    unresolved += 1
                    continue
                identity = parser_identity
            else:
                valid = (re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", raw) if kind == "name"
                         else _static_shell_word(raw))
                if not valid:
                    unresolved += 1
                    continue
                identity = raw
            group = scope, namespace
            key = group, raw
            if key in known:
                continue
            skeleton = internal_skeleton(raw)
            canonical = canonical_decomposition(raw)
            span = LexicalSpan(kind, index.byte_from_codepoint(start), index.byte_from_codepoint(end))
            mixed = _mixed_script(raw, snapshot)
            skeleton_key, identity_key = (group, skeleton), (group, identity)
            matches = sorted(set(skeleton_groups.get(skeleton_key, ())) |
                             set(identity_groups.get(identity_key, ())))
            for match in matches:
                if compared >= max_comparisons or monotonic() >= deadline:
                    raise IdentityLimit("Source identity comparison or time budget exceeded")
                other, other_identity, other_skeleton, other_canonical, other_mixed = known[match]
                compared += 1
                collision = parser_identity is not None and identity == other_identity
                skeleton_match = skeleton == other_skeleton
                relations.append(IdentityRelation(other, span, scope, True, canonical == other_canonical,
                                                  skeleton_match, mixed or other_mixed, collision,
                                                  skeleton_match and not collision))
            known[key] = span, identity, skeleton, canonical, mixed
            skeleton_groups.setdefault(skeleton_key, []).append(key)
            identity_groups.setdefault(identity_key, []).append(key)
        if monotonic() >= deadline:
            raise IdentityLimit("Source identity time budget exceeded")
    except IdentityLimit as exc:
        return IdentityAnalysis(tuple(relations), compared, unresolved, False, str(exc))
    except (OSError, ValueError, SyntaxError, RecursionError, MemoryError):
        # Never propagate parser messages, which may embed source text.
        return IdentityAnalysis(tuple(relations), compared, unresolved, False, "Identity analysis incomplete")
    return IdentityAnalysis(tuple(relations), compared, unresolved, complete, reason)
