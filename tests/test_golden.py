"""Golden files: today's output must equal the checked, known-good output exactly.

If a change is on purpose, look at the new output, then run: python tests/make_golden.py
"""
import pytest
from make_golden import GOLDEN, OUTPUTS


@pytest.mark.parametrize("name", list(OUTPUTS))
def test_golden(name):
    expected = (GOLDEN / name).read_text(encoding="utf-8")
    assert OUTPUTS[name]() == expected, f"{name} changed. Check it, then run: python tests/make_golden.py"
