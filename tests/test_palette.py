"""Every colour used for text must be readable on every ground it can sit on (WCAG AA)."""

import pytest

from portfolio.tokens import SURFACES, contrast


@pytest.mark.parametrize("surface", SURFACES.values(), ids=SURFACES)
@pytest.mark.parametrize("what", ["ink", "soft", "go", "info", "wait", "stop"])
@pytest.mark.parametrize("ground", ["bg", "panel", "raised"])
def test_text_is_readable(surface, what, ground):
    assert contrast(getattr(surface, what), getattr(surface, ground)) >= 4.5
