def test_bbcode_block_rule_parses_single_line_block(parse_to_html, parse_to_tokens):
    markup = "[quote]text[/quote]"

    html = parse_to_html(markup)
    assert html == "<misago-quote>\n<p>text</p>\n</misago-quote>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 1]),
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_single_line_block_after_paragraph(
    parse_to_html, parse_to_tokens
):
    markup = "paragraph\n[quote]text[/quote]"

    html = parse_to_html(markup)
    assert html == "<p>paragraph</p>\n<misago-quote>\n<p>text</p>\n</misago-quote>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_open", [1, 2]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_single_line_block_before_paragraph(
    parse_to_html, parse_to_tokens
):
    markup = "[quote]text[/quote]\nparagraph"

    html = parse_to_html(markup)
    assert html == "<misago-quote>\n<p>text</p>\n</misago-quote>\n<p>paragraph</p>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 1]),
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
    ]


def test_bbcode_block_rule_parses_single_line_block_between_paragraphs(
    parse_to_html, parse_to_tokens
):
    markup = "paragraph1\n[quote]text[/quote]\nparagraph2"

    html = parse_to_html(markup)
    assert html == (
        "<p>paragraph1</p>"
        "\n<misago-quote>\n<p>text</p>\n</misago-quote>"
        "\n<p>paragraph2</p>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_open", [1, 2]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
    ]


def test_bbcode_block_rule_parses_single_line_block_contents(parse_to_html):
    html = parse_to_html("[quote]lorem **ipsum** dolor[/quote]")
    assert html == (
        "<misago-quote>\n<p>lorem <strong>ipsum</strong> dolor</p>\n</misago-quote>"
    )


def test_bbcode_block_rule_parses_single_line_block_args(parse_to_html):
    html = parse_to_html("[quote=Hello world]lorem **ipsum** dolor[/quote]")
    assert html == (
        '<misago-quote info="Hello world">'
        "\n<p>lorem <strong>ipsum</strong> dolor</p>\n"
        "</misago-quote>"
    )


def test_bbcode_block_rule_matches_first_opening_block(parse_to_html):
    html = parse_to_html("[quote]hello[quote]text[/quote]")
    assert html == "<misago-quote>\n<p>hello[quote]text</p>\n</misago-quote>"


def test_bbcode_block_rule_matches_last_closing_block(parse_to_html):
    html = parse_to_html("[quote]hello[/quote]text[/quote]")
    assert html == "<misago-quote>\n<p>hello[/quote]text</p>\n</misago-quote>"


def test_bbcode_block_rule_parses_single_line_block_with_spaces_prefix(parse_to_html):
    html = parse_to_html("paragraph\n  [quote]text[/quote]")
    assert html == ("<p>paragraph</p>\n<misago-quote>\n<p>text</p>\n</misago-quote>")


def test_bbcode_block_rule_parses_single_line_block_with_spaces_suffix(parse_to_html):
    html = parse_to_html("[quote]text[/quote]    \nparagraph")
    assert html == ("<misago-quote>\n<p>text</p>\n</misago-quote>\n<p>paragraph</p>")


def test_bbcode_block_rule_dosenst_parse_single_line_block_preceded_by_other_characters(
    parse_to_html,
):
    html = parse_to_html("paragraph[quote]text[/quote]")
    assert html == "<p>paragraph[quote]text[/quote]</p>"


def test_bbcode_block_rule_dosenst_parse_single_line_block_followed_by_other_characters(
    parse_to_html,
):
    html = parse_to_html("[quote]text[/quote]paragraph")
    assert html == "<p>[quote]text[/quote]paragraph</p>"


def test_bbcode_block_rule_dosenst_parse_single_line_block_with_escaped_opening(
    parse_to_html,
):
    html = parse_to_html("\\[quote]text[/quote]")
    assert html == "<p>[quote]text[/quote]</p>"


def test_bbcode_block_rule_dosenst_parse_single_line_block_with_escaped_closing(
    parse_to_html,
):
    html = parse_to_html("[quote]text\\[/quote]")
    assert html == "<p>[quote]text[/quote]</p>"


def test_bbcode_block_rule_parses_multiline_block(parse_to_html, parse_to_tokens):
    markup = "[quote]\ntext\n[/quote]"

    html = parse_to_html(markup)
    assert html == "<misago-quote>\n<p>text</p>\n</misago-quote>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 3]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_contents(parse_to_html):
    html = parse_to_html("[quote]\nlorem **ipsum** dolor\n[/quote]")
    assert html == (
        "<misago-quote>\n<p>lorem <strong>ipsum</strong> dolor</p>\n</misago-quote>"
    )


def test_bbcode_block_rule_parses_multiline_block_after_paragraph(
    parse_to_html, parse_to_tokens
):
    markup = "paragraph\n[quote]\ntext\n[/quote]"

    html = parse_to_html(markup)
    assert html == "<p>paragraph</p>\n<misago-quote>\n<p>text</p>\n</misago-quote>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_open", [1, 4]),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_before_paragraph(
    parse_to_html, parse_to_tokens
):
    markup = "[quote]\ntext\n[/quote]\nparagraph"

    html = parse_to_html(markup)
    assert html == "<misago-quote>\n<p>text</p>\n</misago-quote>\n<p>paragraph</p>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 3]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("paragraph_open", [3, 4]),
        ("inline", [3, 4]),
        ("paragraph_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_between_paragraphs(
    parse_to_html, parse_to_tokens
):
    markup = "paragraph1\n[quote]\ntext\n[/quote]\nparagraph2"

    html = parse_to_html(markup)
    assert html == (
        "<p>paragraph1</p>"
        "\n<misago-quote>\n<p>text</p>\n</misago-quote>"
        "\n<p>paragraph2</p>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("quote_bbcode_open", [1, 4]),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("paragraph_open", [4, 5]),
        ("inline", [4, 5]),
        ("paragraph_close", None),
    ]


def test_bbcode_block_rule_parses_single_line_block_in_multiline_block(
    parse_to_html, parse_to_tokens
):
    markup = "[quote]\n[quote]nested[/quote]\n[/quote]"

    html = parse_to_html(markup)
    assert html == (
        "<misago-quote>"
        "\n<misago-quote>"
        "\n<p>nested</p>"
        "\n</misago-quote>"
        "\n</misago-quote>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 3]),
        ("quote_bbcode_open", [1, 2]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_with_nested_multiline_block(
    parse_to_html,
    parse_to_tokens,
):
    markup = "[quote]\n[quote]\nnested\n[/quote]\n[/quote]"

    html = parse_to_html(markup)
    assert html == (
        "<misago-quote>"
        "\n<misago-quote>"
        "\n<p>nested</p>"
        "\n</misago-quote>"
        "\n</misago-quote>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 5]),
        ("quote_bbcode_open", [1, 4]),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_with_nested_multiline_block_of_other_type(
    parse_to_html,
    parse_to_tokens,
):
    markup = "[quote]\n[spoiler]\nnested\n[/spoiler]\n[/quote]"

    html = parse_to_html(markup)
    assert html == (
        "<misago-quote>"
        "\n<misago-spoiler>"
        "\n<p>nested</p>"
        "\n</misago-spoiler>"
        "\n</misago-quote>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 5]),
        ("spoiler_bbcode_open", [1, 4]),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
        ("spoiler_bbcode_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_with_nested_multiline_block_between_paragraphs(
    parse_to_html,
    parse_to_tokens,
):
    markup = "[quote]\nparagraph1\n[quote]\nnested\n[/quote]\nparagraph2\n[/quote]"

    html = parse_to_html(markup)
    assert html == (
        "<misago-quote>"
        "\n<p>paragraph1</p>"
        "\n<misago-quote>"
        "\n<p>nested</p>"
        "\n</misago-quote>"
        "\n<p>paragraph2</p>"
        "\n</misago-quote>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 7]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("quote_bbcode_open", [2, 5]),
        ("paragraph_open", [3, 4]),
        ("inline", [3, 4]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
        ("paragraph_open", [5, 6]),
        ("inline", [5, 6]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_parses_multiline_block_with_nested_multiline_block_of_other_type_between_paragraphs(
    parse_to_html,
    parse_to_tokens,
):
    markup = "[quote]\nparagraph1\n[spoiler]\nnested\n[/spoiler]\nparagraph2\n[/quote]"

    html = parse_to_html(markup)
    assert html == (
        "<misago-quote>"
        "\n<p>paragraph1</p>"
        "\n<misago-spoiler>"
        "\n<p>nested</p>"
        "\n</misago-spoiler>"
        "\n<p>paragraph2</p>"
        "\n</misago-quote>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("quote_bbcode_open", [0, 7]),
        ("paragraph_open", [1, 2]),
        ("inline", [1, 2]),
        ("paragraph_close", None),
        ("spoiler_bbcode_open", [2, 5]),
        ("paragraph_open", [3, 4]),
        ("inline", [3, 4]),
        ("paragraph_close", None),
        ("spoiler_bbcode_close", None),
        ("paragraph_open", [5, 6]),
        ("inline", [5, 6]),
        ("paragraph_close", None),
        ("quote_bbcode_close", None),
    ]


def test_bbcode_block_rule_matches_closest_multiline_block_open_close_pair(
    parse_to_html,
):
    html = parse_to_html("[quote]\n[quote]\ntext\n[/quote]")
    assert html == ("<p>[quote]</p>\n<misago-quote>\n<p>text</p>\n</misago-quote>")


def test_bbcode_block_rule_dosenst_parse_multiline_block_with_escaped_opening(
    parse_to_html,
):
    html = parse_to_html("\\[quote]\ntext\n[/quote]")
    assert html == "<p>[quote]<br>\ntext<br>\n[/quote]</p>"


def test_bbcode_block_rule_dosenst_parse_multiline_block_with_escaped_closing(
    parse_to_html,
):
    html = parse_to_html("[quote]\ntext\n\\[/quote]")
    assert html == "<p>[quote]<br>\ntext<br>\n[/quote]</p>"
