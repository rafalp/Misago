from django.template import Context, Template


def render_to_str(template: str, context: dict | None = None) -> str:
    template_obj = Template(template)
    return template_obj.render(Context(context or {})).strip()


def test_strformat_formats_str():
    result = render_to_str(
        "{% load misago_formats %}{% strformat str val=value %}",
        {"str": "<b>%(val)s</b>", "value": "<hr>"},
    )

    assert result == "&lt;b&gt;&lt;hr&gt;&lt;/b&gt;"


def test_safestrformat_formats_str():
    result = render_to_str(
        "{% load misago_formats %}{% safestrformat str val=value %}",
        {"str": "<b>%(val)s</b>", "value": "<hr>"},
    )

    assert result == "<b><hr></b>"


def test_numberformat_formats_int():
    result = render_to_str(
        "{% load misago_formats %}{% numberformat value %}",
        {"value": 1234},
    )

    assert result == "1,234"


def test_numberformat_formats_int_with_abbr_thousands():
    result = render_to_str(
        "{% load misago_formats %}{% numberformat value abbr_thousands=True %}",
        {"value": 1234},
    )

    assert result == "1.2k"
