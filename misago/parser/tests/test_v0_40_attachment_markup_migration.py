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
def test_v0_40_attachment_markup_migration_replaces_image_bbcode(
    image_attachment, prefix, suffix
):
    secret = get_random_string(64)
    markup = f"[img]/a/thumb/{secret}/{image_attachment.id}/?shva=1[/img]"
    expected_markup = f"<attachment={image_attachment.name}:{image_attachment.id}>"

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
