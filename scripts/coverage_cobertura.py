#!/usr/bin/env python3
"""Emit a line-level Cobertura report from coverage.py's data file.

Why this exists
===============
Sonar's Python analyzer computes coverage per *executable line*: every line
of a multi-line statement counts, decorators belong to the definition they
decorate, blank and comment-only lines do not count. coverage.py's own
Cobertura reporter instead places a hit on the statement-start line only,
so a multi-line statement credits one line instead of its full span.
Pipeline 532 hit exactly this gap: Sonar counted 1748 executable lines in
the component while the report carried hits on only 716 statement-start
lines (687 of them covered), and the gate therefore evaluated
687 / 1748 = 39.3% against a true statement coverage of 95.95% - same
data, deflated number, red gate.

This script re-grades the same measurement at line granularity. It reads
`.coverage` through coverage's public API (no pytest-cov internals),
expands every statement to its full source span with `ast`
(lineno..end_lineno, plus decorator lines), and emits one
`<line number hits/>` element per executable line. Coverage's statement
lines are matched to AST statements geometrically - the smallest owning
statement span - because coverage attributes decorated definitions to
their first decorator line and counts `except`/`case` headers as statement
lines of their own, so node.lineno alone is not a reliable key. A matched
statement found in coverage's missing set zeroes its whole span (a missed
compound statement therefore reports its whole body missed, which is what
Sonar's analyzer expects); every other executable line is credited.
Statements absent from coverage's statement set (docstrings,
`pragma: no cover` exclusions) follow the enclosing statement: credited
unless swallowed by a missed span.

Filenames are emitted project-root-relative
(custom_components/giromilano/...) so they match the Sonar scanner index
directly; the `<source>` element carries a placeholder that the CI job
rewrites to $CI_PROJECT_DIR. Ordering (files, lines) is deterministic.

Only the stdlib and the `coverage` package are used - both are present
in the pytest environment, so CI runs this right after pytest with no
extra dependency.
"""

import ast
import os
import sys
import time
import tokenize
import xml.etree.ElementTree as ET

import coverage

DATA_FILE = ".coverage"
REPORT_FILE = "coverage.xml"
SOURCE_ELEMENT = "custom_components"


def statement_owners(tree):
    """Map every statement-like unit to the lines it makes executable.

    Each entry is (owning lines, node). The owning set is the statement's
    full span (lineno..end_lineno, so multi-line statements contribute
    every continuation line) plus the spans of its decorators, which Sonar
    counts as part of the decorated definition.

    Exception handlers and match cases are not `ast.stmt` nodes, but
    coverage attributes a statement line to their header - own them
    separately so a missed handler matches the handler's span instead of
    the whole try/match statement, which would wrongly zero the executed
    try header and body.
    """
    owners = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.stmt):
            continue
        lines = set(range(node.lineno, node.end_lineno + 1))
        for decorator in getattr(node, "decorator_list", ()):
            lines.update(range(decorator.lineno, decorator.end_lineno + 1))
        owners.append((lines, node))
        for clause in list(getattr(node, "handlers", ())) + list(
            getattr(node, "cases", ())
        ):
            owners.append((set(range(clause.lineno, clause.end_lineno + 1)), clause))
    return owners


def _has_code(line):
    """Whether a physical line can be executable (not blank, not comment-only)."""
    stripped = line.strip()
    return bool(stripped) and not stripped.startswith("#")


def expand_lines(tree, source_lines, statements, missing):
    """Expand statements to executable lines; return (executable, missed).

    `statements` and `missing` are coverage's analysis of the same module.
    Every line owned by a statement in `missing` is reported missed; all
    other executable lines are credited.
    """
    owners = statement_owners(tree)
    executable = {
        line
        for lines, _node in owners
        for line in lines
        if _has_code(source_lines[line - 1])
    }
    if not set(statements) <= executable:
        unmatched = sorted(set(statements) - executable)
        raise SystemExit(
            f"coverage statements outside any ast statement span: {unmatched}"
        )

    missed = set()
    for line in missing:
        candidates = [entry for entry in owners if line in entry[0]]
        if not candidates:
            # Unreachable after the subset check above; kept so a future
            # coverage change fails closed here instead of miscrediting.
            raise SystemExit(f"coverage missing line outside any statement span: {line}")
        smallest = min(candidates, key=lambda entry: len(entry[0]))
        missed.update(smallest[0])
    missed &= executable
    return executable, missed


def _rate(covered, valid):
    """Cobertura line-rate attribute for covered/valid line counts."""
    return f"{covered / valid:.4f}" if valid else "0"


def _class_and_package(relpath):
    """Split a root-relative path into (package name, class name)."""
    directory, _, stem = relpath.rpartition("/")
    return directory.replace("/", "."), stem


def build_report(per_file):
    """Build the Cobertura XML element tree from per-file line sets.

    `per_file` is a sequence of (root-relative path, executable lines,
    missed lines) in deterministic order; packages group files by
    directory in first-seen order (sorted paths make that sorted too).
    """
    total_valid = sum(len(executable) for _p, executable, _m in per_file)
    total_covered = sum(len(executable - missed) for _p, executable, missed in per_file)

    root = ET.Element(
        "coverage",
        {
            "line-rate": _rate(total_covered, total_valid),
            "branch-rate": "0",
            "lines-covered": str(total_covered),
            "lines-valid": str(total_valid),
            "branches-covered": "0",
            "branches-valid": "0",
            "complexity": "0",
            "timestamp": str(int(time.time() * 1000)),
            "version": coverage.__version__,
        },
    )
    sources = ET.SubElement(root, "sources")
    ET.SubElement(sources, "source").text = SOURCE_ELEMENT

    packages = {}
    for relpath, executable, missed in per_file:
        package_name, class_name = _class_and_package(relpath)
        packages.setdefault(package_name, []).append(
            (relpath, class_name, executable, missed)
        )

    packages_element = ET.SubElement(root, "packages")
    for package_name, classes in packages.items():
        package_valid = sum(len(executable) for _r, _c, executable, _m in classes)
        package_covered = sum(
            len(executable - missed) for _r, _c, executable, missed in classes
        )
        package_element = ET.SubElement(
            packages_element,
            "package",
            {
                "name": package_name,
                "line-rate": _rate(package_covered, package_valid),
                "branch-rate": "0",
                "complexity": "0",
            },
        )
        classes_element = ET.SubElement(package_element, "classes")
        for relpath, class_name, executable, missed in classes:
            valid = len(executable)
            covered = len(executable - missed)
            class_element = ET.SubElement(
                classes_element,
                "class",
                {
                    "name": class_name,
                    "filename": relpath,
                    "line-rate": _rate(covered, valid),
                    "branch-rate": "0",
                    "complexity": "0",
                },
            )
            ET.SubElement(class_element, "methods")
            lines_element = ET.SubElement(class_element, "lines")
            for line in sorted(executable):
                ET.SubElement(
                    lines_element,
                    "line",
                    {
                        "number": str(line),
                        "hits": "0" if line in missed else "1",
                        "branch": "false",
                    },
                )
    return root, total_covered, total_valid


def write_report(root, path):
    """Serialize the report with the Cobertura DOCTYPE, indented."""
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write('<?xml version="1.0" ?>\n')
        handle.write(
            '<!DOCTYPE coverage SYSTEM '
            '"http://cobertura.sourceforge.net/xml/coverage-04.dtd">\n'
        )
        handle.write(ET.tostring(root, encoding="unicode"))
        handle.write("\n")


def main():
    cov = coverage.Coverage()
    cov.load()
    measured = cov.get_data().measured_files()
    if not measured:
        raise SystemExit(f"no coverage data found in {DATA_FILE}; run pytest first")

    per_file = []
    for path in sorted(measured):
        relpath = os.path.relpath(path, os.getcwd()).replace(os.sep, "/")
        if relpath.startswith("../"):
            raise SystemExit(f"measured file outside the project root: {path}")
        _filename, statements, _excluded, missing, _formatted = cov.analysis2(path)
        with tokenize.open(path) as handle:
            source_lines = handle.read().splitlines()
        tree = ast.parse("\n".join(source_lines))
        executable, missed = expand_lines(tree, source_lines, statements, missing)
        covered = len(executable) - len(missed)
        per_file.append((relpath, executable, missed))
        print(f"{relpath}: {covered}/{len(executable)} executable lines covered")

    root, total_covered, total_valid = build_report(per_file)
    write_report(root, REPORT_FILE)
    print(
        f"TOTAL: {total_covered}/{total_valid} executable lines covered "
        f"({_rate(total_covered, total_valid)})"
    )
    print(f"wrote {REPORT_FILE}: {len(per_file)} files, {total_valid} line entries")


if __name__ == "__main__":
    sys.exit(main())
