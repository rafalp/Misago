from datetime import timedelta

from django.template import Context, Template
from django.utils import timezone


def render_to_str(template: str, context: dict | None = None) -> str:
    template_obj = Template(template)
    return template_obj.render(Context(context or {})).strip()


def test_age_short_formats_datetime():
    result = render_to_str(
        "{% load misago_formats %}{{ value|age_short }}",
        {"value": timezone.now() - timedelta(days=21)},
    )

    assert result == "21d"


def test_date_relative_formats_datetime():
    result = render_to_str(
        "{% load misago_formats %}{{ value|date_relative }}",
        {"value": timezone.now()},
    )

    assert result == "moment ago"


def test_date_relative_in_sentence_formats_datetime():
    result = render_to_str(
        "{% load misago_formats %}{{ value|date_relative_in_sentence }}",
        {"value": timezone.now()},
    )

    assert result == "a moment ago"


def test_date_relative_short_formats_datetime():
    result = render_to_str(
        "{% load misago_formats %}{{ value|date_relative_short }}",
        {"value": timezone.now()},
    )

    assert result == "now"


def test_number_format_formats_int():
    result = render_to_str(
        "{% load misago_formats %}{% number_format value %}",
        {"value": 1234},
    )

    assert result == "1,234"


def test_number_format_formats_int_with_abbr_thousands():
    result = render_to_str(
        "{% load misago_formats %}{% number_format value abbr_thousands=True %}",
        {"value": 1234},
    )

    assert result == "1.2k"


def test_str_format_formats_str():
    result = render_to_str(
        "{% load misago_formats %}{% str_format str val=value %}",
        {"str": "<b>%(val)s</b>", "value": "<hr>"},
    )

    assert result == "&lt;b&gt;&lt;hr&gt;&lt;/b&gt;"


def test_safe_str_format_formats_str():
    result = render_to_str(
        "{% load misago_formats %}{% safe_str_format str val=value %}",
        {"str": "<b>%(val)s</b>", "value": "<hr>"},
    )

    assert result == "<b><hr></b>"
