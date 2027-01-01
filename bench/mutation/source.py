"""The functions of a source tree under the names mutmut gives them, each with a fingerprint.

mutmut numbers the mutants of a function by its code, so a number means the same mutant as
long as the fingerprint is the same. Comments, blank lines and the docstring do not count.
"""

import ast
import hashlib
import io
import tokenize
from collections.abc import Iterator
from pathlib import Path

_SILENT = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT}
_Function = ast.FunctionDef | ast.AsyncFunctionDef


def function_of(mutant: str) -> str:
    """Return the function part of a mutant's name."""
    return mutant.rpartition("__mutmut_")[0]


def module_of(function: str) -> str:
    """Return the module of a function's name, without the package: ``core.sql.flows``."""
    return function.rpartition(".")[0].removeprefix("incognito_sql.")


def fingerprints(source: Path) -> dict[str, str]:
    """Map every function under ``source`` (the folder of the package) to its fingerprint."""
    found: dict[str, str] = {}
    for file in sorted(source.rglob("*.py")):
        name = ".".join(file.relative_to(source).with_suffix("").parts).removesuffix(".__init__")
        text = file.read_text(encoding="utf-8")
        for function, node in _functions(ast.parse(text)):
            found[f"{name}.{function}"] = _fingerprint(text, node)
    return found


def _functions(tree: ast.Module) -> Iterator[tuple[str, _Function]]:
    for node in tree.body:
        if isinstance(node, _Function):
            yield f"x_{node.name}", node
        elif isinstance(node, ast.ClassDef):
            for inner in node.body:
                if isinstance(inner, _Function):
                    yield f"xǁ{node.name}ǁ{inner.name}", inner


def _fingerprint(text: str, node: _Function) -> str:
    lines = text.splitlines(keepends=True)[node.lineno - 1 : node.end_lineno]
    doc = node.body[0] if ast.get_docstring(node, clean=False) is not None else None
    if doc is not None and doc.end_lineno is not None and doc.lineno > node.lineno:
        first, last = doc.lineno - node.lineno, doc.end_lineno - node.lineno
        # A body of the docstring alone still needs a statement to be read.
        lines[first : last + 1] = [] if len(node.body) > 1 else [" " * doc.col_offset + "...\n"]
    indent = " " * node.col_offset
    code = "".join(line.removeprefix(indent) for line in lines)
    tokens = tokenize.generate_tokens(io.StringIO(code).readline)
    words = "\n".join(t.string for t in tokens if t.type not in _SILENT)
    return hashlib.sha256(words.encode()).hexdigest()[:16]
