from django.utils.crypto import get_random_string

from ...attachments.models import Attachment
from ..markupmigrations.v0_40_attachments import v0_40_attachment_markup_migration


def test_v0_40_attachment_markup_migration_replaces_link_labeled_image_markdown(
    image_attachment,
):
    secret = get_random_string(64)
    markup = (
        f"[![{image_attachment.name}](/a/thumb/{secret}/{image_attachment.id}/?shva=1)]"
        f"(/a/{secret}/{image_attachment.id}/?shva=1)"
    )

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == f"<attachment={image_attachment.name}:{image_attachment.id}>"


def test_v0_40_attachment_markup_migration_replaces_link_short_image_markdown(
    image_attachment,
):
    secret = get_random_string(64)
    markup = (
        f"[!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)]"
        f"(/a/{secret}/{image_attachment.id}/?shva=1)"
    )

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == f"<attachment={image_attachment.name}:{image_attachment.id}>"


def test_v0_40_attachment_markup_migration_replaces_labeled_image_markdown(
    image_attachment,
):
    secret = get_random_string(64)
    markup = (
        f"![{image_attachment.name}](/a/thumb/{secret}/{image_attachment.id}/?shva=1)"
    )

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == f"<attachment={image_attachment.name}:{image_attachment.id}>"


def test_v0_40_attachment_markup_migration_replaces_short_image_markdown(
    image_attachment,
):
    secret = get_random_string(64)
    markup = f"!(/a/thumb/{secret}/{image_attachment.id}/?shva=1)"

    result = v0_40_attachment_markup_migration(markup, Attachment)

    assert result == f"<attachment={image_attachment.name}:{image_attachment.id}>"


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
