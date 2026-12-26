def test_code_bbcode_without_args(parse_to_html, parse_to_tokens):
    markup = '[code]\nhello("world")\n[/code]'

    html = parse_to_html(markup)
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("code_bbcode", [0, 3]),
    ]


def test_code_bbcode_with_empty_args(parse_to_html):
    html = parse_to_html('[code=]\nhello("world")\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_with_blank_args(parse_to_html):
    html = parse_to_html('[code=   ]\nhello("world")\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_with_empty_quoted_args(parse_to_html):
    html = parse_to_html('[code=""]\nhello("world")\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_with_blank_quoted_args(parse_to_html):
    html = parse_to_html('[code="   "]\nhello("world")\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_with_info_arg(parse_to_html):
    html = parse_to_html('[code=lorem]\nhello("world")\n[/code]')
    assert html == ('<misago-code info="lorem">hello(&quot;world&quot;)</misago-code>')


def test_code_bbcode_with_quoted_info_arg(parse_to_html):
    html = parse_to_html('[code="lorem"]\nhello("world")\n[/code]')
    assert html == ('<misago-code info="lorem">hello(&quot;world&quot;)</misago-code>')


def test_code_bbcode_with_syntax_arg(parse_to_html):
    html = parse_to_html('[code=php]\nhello("world")\n[/code]')
    assert html == ('<misago-code syntax="php">hello(&quot;world&quot;)</misago-code>')


def test_code_bbcode_with_quoted_syntax_arg(parse_to_html):
    html = parse_to_html('[code="php"]\nhello("world")\n[/code]')
    assert html == ('<misago-code syntax="php">hello(&quot;world&quot;)</misago-code>')


def test_code_bbcode_with_info_and_syntax_arg(parse_to_html):
    html = parse_to_html('[code=lorem; syntax=php]\nhello("world")\n[/code]')
    assert html == (
        '<misago-code info="lorem" syntax="php">hello(&quot;world&quot;)</misago-code>'
    )


def test_code_bbcode_with_quoted_info_and_syntax_arg(parse_to_html):
    html = parse_to_html('[code="lorem; syntax=php"]\nhello("world")\n[/code]')
    assert html == (
        '<misago-code info="lorem" syntax="php">hello(&quot;world&quot;)</misago-code>'
    )


def test_code_bbcode_strips_blank_lines(parse_to_html):
    html = parse_to_html('[code]\n\n\nhello("world")\n\n\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_dedents_lines(parse_to_html):
    html = parse_to_html('[code]\n    hello("world")\n\n\n[/code]')
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"


def test_code_bbcode_without_args_single_line(parse_to_html, parse_to_tokens):
    markup = '[code]hello("world")[/code]'

    html = parse_to_html(markup)
    assert html == "<misago-code>hello(&quot;world&quot;)</misago-code>"

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("code_bbcode", [0, 1]),
    ]


def test_code_bbcode_with_syntax_arg_single_line(parse_to_html):
    html = parse_to_html('[code=php]hello("world")[/code]')
    assert html == '<misago-code syntax="php">hello(&quot;world&quot;)</misago-code>'


def test_code_bbcode_with_info_arg_single_line(parse_to_html):
    html = parse_to_html('[code=lorem]hello("world")[/code]')
    assert html == '<misago-code info="lorem">hello(&quot;world&quot;)</misago-code>'


def test_code_bbcode_with_quoted_arg_single_line(parse_to_html):
    html = parse_to_html('[code="lorem"]hello("world")[/code]')
    assert html == '<misago-code info="lorem">hello(&quot;world&quot;)</misago-code>'


def test_code_bbcode_single_line_strips_whitespace(parse_to_html):
    html = parse_to_html('[code="lorem"]   hello("world")   [/code]')
    assert html == '<misago-code info="lorem">hello(&quot;world&quot;)</misago-code>'


def test_code_bbcode_between_paragraphs(parse_to_html, parse_to_tokens):
    markup = "paragraph1\n[code]\nhello()\n[/code]\nparagraph2"

    html = parse_to_html(markup)
    assert html == (
        "<p>paragraph1</p>\n<misago-code>hello()</misago-code>\n<p>paragraph2</p>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("code_bbcode", [1, 4]),
        ("paragraph_open", [4, 5]),
        ("inline", [4, 5]),
        ("paragraph_close", None),
    ]


def test_code_bbcode_single_line_between_paragraphs(parse_to_html, parse_to_tokens):
    markup = "paragraph1\n[code]hello()[/code]\nparagraph2"

    html = parse_to_html(markup)
    assert html == (
        "<p>paragraph1</p>\n<misago-code>hello()</misago-code>\n<p>paragraph2</p>"
    )

    tokens = [(token.type, token.map) for token in parse_to_tokens(markup)]
    assert tokens == [
        ("paragraph_open", [0, 1]),
        ("inline", [0, 1]),
        ("paragraph_close", None),
        ("code_bbcode", [1, 2]),
        ("paragraph_open", [2, 3]),
        ("inline", [2, 3]),
        ("paragraph_close", None),
    ]
