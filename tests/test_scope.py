"""Guardrail tests: enforce the DEFENSIVE-only scope in code.

These fail the build if anyone introduces targeting / hostile-affiliation
semantics into the exporters.
"""
import re
from pathlib import Path

from geopulse.export.cot import CATEGORY_COT_TYPE, SEVERITY_COLOR

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "geopulse"


def test_no_hostile_cot_affiliations():
    for cat, t in CATEGORY_COT_TYPE.items():
        # a-h-* = hostile atom (used for targeting); forbidden.
        assert not t.startswith("a-h-"), f"{cat}: hostile affiliation is out of scope"
        assert not t.startswith("a-s-"), f"{cat}: suspect affiliation is out of scope"


def test_source_tree_has_no_targeting_terms():
    banned = re.compile(
        r"\b(fire[- ]?control|kill[- ]?chain|weapon(ize|ization)|targeting solution|"
        r"engage the target|munition|warhead|guidance to target)\b",
        re.IGNORECASE,
    )
    # A line that explicitly negates a term (a scope disclaimer, e.g. "No
    # fire-control") is allowed; only affirmative usage is forbidden.
    negation = re.compile(r"\b(no|not|never|without|forbid|out[- ]of[- ]scope|-\s)\b", re.IGNORECASE)
    for py in PKG.rglob("*.py"):
        for lineno, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            m = banned.search(line)
            if m and not negation.search(line):
                raise AssertionError(
                    f"{py.name}:{lineno} contains out-of-scope term: {m.group(0)!r}"
                )


def test_all_types_are_awareness_markers():
    for t in CATEGORY_COT_TYPE.values():
        assert t.startswith("a-f-") or t.startswith("b-"), t


def test_severity_colors_defined_for_all_levels():
    from geopulse.model import Event
    for s in Event.SEVERITIES:
        assert s in SEVERITY_COLOR
