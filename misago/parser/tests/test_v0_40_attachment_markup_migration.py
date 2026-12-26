import pytest
from django.utils.crypto import get_random_string

from ...attachments.models import Attachment
from ..markupmigrations.v0_40_attachments import v0_40_attachment_markup_migration

WRAPPERS = (
    ("- ", ""),
    ("* ", ""),
    ("+ ", ""),
    ("1. ", ""),
    ("1) ", ""),
    ("*", "*"),
    ("**", "**"),
    ("_", "_"),
    ("__", "__"),
    ("- lorem ipsum ", ""),
    ("- lorem ipsum ", " dolor met"),
    ("1. lorem ipsum ", ""),
    ("1. lorem ipsum ", " dolor met"),
    ("lorem ipsum ", ""),
    ("", " dolor met"),
    ("lorem ipsum ", " dolor met"),
    ("lorem ipsum\n", "\ndolor met"),
    ("lorem ipsum\n\n", "\n\ndolor met"),
    ("[quote]", "[/quote]"),
    ("[quote]\n", "\n[/quote]"),
    ("```\nalert()\n```\n", ""),
    ("", "\n```\nalert()\n```"),
    ("```\nalert()\n```\n", "\n```\nalert()\n```"),
    ("[code]\nalert()\n[/code]\n", ""),
    ("", "\n[code]\nalert()\n[/code]"),
    ("[code]\nalert()\n[/code]\n", "\n[code]\nalert()\n[/code]"),
)

TITLES = (
    "",
    ' "la la la"',
    '   "la la la"  ',
    ' "la la (la la) la"',
)


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
def test_v0_40_attachment_markup_migration_replaces_link_markdown(
    image_attachment, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"[{image_attachment.name}](/a/{secret}/{image_attachment.id}/?shva=1)"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
@pytest.mark.parametrize("title", TITLES)
def test_v0_40_attachment_markup_migration_replaces_link_image_markdown(
    image_attachment, prefix, suffix, title
):
    secret = get_random_string(64)
    markup = (
        f"[![{image_attachment.name}](/a/thumb/{secret}/{image_attachment.id}/?shva=1{title})]"
        f"(/a/{secret}/{image_attachment.id}/?shva=1)"
    )
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
@pytest.mark.parametrize("title", TITLES)
def test_v0_40_attachment_markup_migration_replaces_link_short_image_markdown(
    image_attachment, prefix, suffix, title
):
    secret = get_random_string(64)
    markup = (
        f"[!(/a/thumb/{secret}/{image_attachment.id}/?shva=1{title})]"
        f"(/a/{secret}/{image_attachment.id}/?shva=1)"
    )
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
@pytest.mark.parametrize("title", TITLES)
def test_v0_40_attachment_markup_migration_replaces_image_markdown(
    image_attachment, prefix, suffix, title
):
    secret = get_random_string(64)
    markup = f"![{image_attachment.name}](/a/thumb/{secret}/{image_attachment.id}/?shva=1{title})"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
@pytest.mark.parametrize("title", TITLES)
def test_v0_40_attachment_markup_migration_replaces_short_image_markdown(
    image_attachment, prefix, suffix, title
):
    secret = get_random_string(64)
    markup = f"!(/a/thumb/{secret}/{image_attachment.id}/?shva=1, {title})"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
def test_v0_40_attachment_markup_migration_replaces_link_bbcode(
    image_attachment, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"[url]/a/thumb/{secret}/{image_attachment.id}/?shva=1[/url]"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
def test_v0_40_attachment_markup_migration_replaces_link_image_bbcode(
    image_attachment, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"[url][img]/a/thumb/{secret}/{image_attachment.id}/?shva=1[/img][/url]"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
def test_v0_40_attachment_markup_migration_replaces_image_bbcode(
    image_attachment, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"[img]/a/thumb/{secret}/{image_attachment.id}/?shva=1[/img]"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


SYNTAXES = (
    "link",
    "image_link",
    "short_image_link",
    "image",
    "short_image",
)


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
@pytest.mark.parametrize("syntax_a", SYNTAXES)
@pytest.mark.parametrize("syntax_b", SYNTAXES)
def test_v0_40_attachment_markup_migration_replaces_attachments_next_to_each_other(
    user_image_attachment, image_attachment, prefix, suffix, syntax_a, syntax_b
):
    secret_a = get_random_string(64)
    secret_b = get_random_string(64)

    attachments = []

    if syntax_a == "link":
        attachments.append(
            f"[{image_attachment.name}](/a/{secret_a}/{image_attachment.id}/?shva=1)"
        )
    elif syntax_a == "image_link":
        attachments.append(
            f"[![{image_attachment.name}](/a/thumb/{secret_a}/{image_attachment.id}/?shva=1)]"
            f"(/a/{secret_a}/{image_attachment.id}/?shva=1)"
        )
    elif syntax_a == "short_image_link":
        attachments.append(
            f"[!(/a/thumb/{secret_a}/{image_attachment.id}/?shva=1)]"
            f"(/a/{secret_a}/{image_attachment.id}/?shva=1)"
        )
    elif syntax_a == "image":
        attachments.append(
            f"![{image_attachment.name}](/a/thumb/{secret_a}/{image_attachment.id}/?shva=1)"
        )
    elif syntax_a == "short_image":
        attachments.append(f"!(/a/thumb/{secret_a}/{image_attachment.id}/?shva=1)")

    if syntax_b == "link":
        attachments.append(
            f"[{user_image_attachment.name}](/a/{secret_b}/{user_image_attachment.id}/?shva=1)"
        )
    elif syntax_b == "image_link":
        attachments.append(
            f"[![{user_image_attachment.name}](/a/thumb/{secret_b}/{user_image_attachment.id}/?shva=1)]"
            f"(/a/{secret_b}/{user_image_attachment.id}/?shva=1)"
        )
    elif syntax_b == "short_image_link":
        attachments.append(
            f"[!(/a/thumb/{secret_b}/{user_image_attachment.id}/?shva=1)]"
            f"(/a/{secret_b}/{user_image_attachment.id}/?shva=1)"
        )
    elif syntax_b == "image":
        attachments.append(
            f"![{user_image_attachment.name}](/a/thumb/{secret_b}/{user_image_attachment.id}/?shva=1)"
        )
    elif syntax_b == "short_image":
        attachments.append(f"!(/a/thumb/{secret_b}/{user_image_attachment.id}/?shva=1)")

    markup = " ".join(attachments)
    expected_markup = (
        f"<attachment={image_attachment.name}:{image_attachment.id}>"
        " "
        f"<attachment={user_image_attachment.name}:{user_image_attachment.id}>"
    )

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix


def test_v0_40_attachment_markup_migration_skips_attachment_in_code_block(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"code:\n\n    !(/a/thumb/{secret}/{image_attachment.id}/?shva=1)"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == markup


def test_v0_40_attachment_markup_migration_skips_attachment_in_fenced_code(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"```\n!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)\n```"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == markup


def test_v0_40_attachment_markup_migration_skips_attachment_in_code_bbcode(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"[code]\n!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)\n[/code]"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == markup


def test_v0_40_attachment_markup_migration_skips_attachment_in_inline_code(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"lorem `!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)` ipsum"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == markup


def test_v0_40_attachment_markup_migration_skips_escaped_attachment(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"lorem `\!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)` ipsum"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == markup


@pytest.mark.parametrize("prefix,suffix", WRAPPERS)
def test_v0_40_attachment_markup_migration_ships_not_found_attachments(
    db, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"![lorem-ipsum.png](/a/{secret}/2137/?shva=1)"
    expected_markup = markup

    result = v0_40_attachment_markup_migration(prefix + markup + suffix, Attachment)
    assert result == prefix + expected_markup + suffix
