import pytest

from ..numbers import format_number


@pytest.mark.parametrize(
    "value,result",
    (
        (915, "915"),
        (1000, "1,000"),
        (1250, "1,250"),
        (1501, "1,501"),
        (1930, "1,930"),
    ),
)
def test_format_number_formats_integers(value, result):
    assert format_number(value) == result


@pytest.mark.parametrize(
    "value,result",
    (
        (915, "915"),
        (1000, "1k"),
        (1250, "1.2k"),
        (1501, "1.5k"),
        (1930, "1.9k"),
    ),
)
def test_format_number_formats_integers_with_abbr_thousands(value, result):
    assert format_number(value, abbr_thousands=True) == result


def test_format_number_formats_floats():
    assert format_number(1.15) == "1.15"
