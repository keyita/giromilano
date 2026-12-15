"""Unit tests for the line-level cobertura emitter.

Tooling check, not product code: only the ast expansion and the
missing-statement zeroing are exercised here; report shape and Sonar path
resolution are proven end-to-end by the MR pipeline's sonarqube job.
`scripts` resolves as a namespace package via `pythonpath = .` in setup.cfg.
"""

import ast
import textwrap

from scripts.coverage_cobertura import expand_lines

SYNTHETIC = textwrap.dedent(
    """\
    def covered(a, b):
        total = (
            a
            + b
        )
        return total

    @wrapped(
        5,
    )
    def missed():
        return None

    covered(1, 2)
    """
)

# Statement lines as coverage's analysis would report them: the def, the
# multi-line assignment (attributed to its first line), its return, the
# decorated def (attributed to its first decorator line), its return, and
# the module-level call.
STATEMENTS = [1, 2, 6, 8, 11, 12, 14]

TRY_SYNTHETIC = textwrap.dedent(
    """\
    value = parse(x)
    try:
        return covered(value)
    except ValueError:
        return None
    """
)


def _expand(source, statements, missing):
    tree = ast.parse(source)
    return expand_lines(tree, source.splitlines(), statements, missing)


def test_executable_lines_include_continuations_and_decorators():
    executable, missed = _expand(SYNTHETIC, STATEMENTS, missing=[])
    assert missed == set()
    # Multi-line assignment: every continuation line is executable.
    assert {2, 3, 4, 5} <= executable
    # Decorators belong to the definition: the multi-line decorator
    # expression (8-10) and the def line (11) are all executable.
    assert {8, 9, 10, 11} <= executable
    # Blank lines are never executable.
    assert 7 not in executable
    assert 13 not in executable


def test_missing_statement_zeroes_its_whole_span():
    # A missed multi-line statement zeroes all its continuation lines.
    executable, missed = _expand(SYNTHETIC, STATEMENTS, missing=[2])
    assert {2, 3, 4, 5} <= missed
    assert 6 not in missed
    # A missed decorated def zeroes decorators and body; executed
    # statements elsewhere stay credited.
    executable, missed = _expand(SYNTHETIC, STATEMENTS, missing=[8])
    assert {8, 9, 10, 11, 12} <= missed
    assert {1, 6, 14} <= executable - missed


def test_missed_except_handler_zeroes_only_the_handler():
    # coverage counts the `except` header as a statement line of its own;
    # a missed handler must not zero the executed try header and body.
    statements = [1, 2, 3, 4, 5]
    executable, missed = _expand(TRY_SYNTHETIC, statements, missing=[4, 5])
    assert missed == {4, 5}
    assert {1, 2, 3} <= executable - missed
