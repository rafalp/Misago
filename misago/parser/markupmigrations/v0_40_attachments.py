import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Iterable, Literal

from markdown_it import MarkdownIt
from markdown_it.rules_inline import StateInline
from markdown_it.token import Token

from ..factory import create_parser
from ..tokenizer import tokenize

if TYPE_CHECKING:
    from ...attachments.models import Attachment


ATTACHMENT_URL = re.compile(
    r"/a/(thumb/)?[A-Z0-9]+/(?P<attachment_id>\d+)/", re.IGNORECASE
)


@dataclass(frozen=True)
class AttachmentMatch:
    id: int
    type: Literal["image", "link"]
    start: int
    end: int


def v0_40_attachment_markup_migration(
    markup: str, attachment_model: "Attachment"
) -> str:
    attachments = find_attachments(markup)
    if not attachments:
        return markup

    data = get_attachments_data(
        attachment_model, set(attachment.id for attachment in attachments)
    )
    if not data:
        return markup

    for attachment in reversed(attachments):
        if name := data.get(attachment.id):
            syntax = f"<attachment={name}:{attachment.id}>"
            markup = markup[: attachment.start] + syntax + markup[attachment.end :]

    return markup


def get_attachments_data(
    attachment_model: "Attachment", attachment_ids: Iterable[int]
) -> dict[int, str]:
    queryset = attachment_model.objects.values_list("id", "name").filter(
        id__in=attachment_ids
    )
    return {id: name for id, name in queryset}


def find_attachments(markup: str) -> list[AttachmentMatch]:
    parser = create_parser({"use_database": False})
    tokens = tokenize(parser, markup)

    line_offsets = get_line_offsets(markup)
    code_block_ranges = get_code_block_ranges(tokens, line_offsets)
    context = create_parser_context(parser)

    attachments: list[AttachmentMatch] = []

    cursor = 0
    while True:
        match = ATTACHMENT_URL.search(markup, cursor)
        if not match:
            break

        line = get_match_line_from_offsets(match, line_offsets)
        if (
            line is not None
            and not check_match_is_within_code_ranges(match, code_block_ranges)
            and not attachment_match_exists(match, attachments)
        ):
            if attachment := match_attachment(
                markup, match, context, line_offsets[line], line_offsets[line + 1]
            ):
                attachments.append(attachment)

        cursor = match.start() + 1

    return attachments


def get_line_offsets(markup: str) -> list[int]:
    ranges = [0]
    for line in markup.splitlines(keepends=True):
        ranges.append(ranges[-1] + len(line))
    return ranges


def get_code_block_ranges(
    tokens: list[Token], line_offsets: list[int]
) -> list[tuple[int, int]]:
    ranges = []

    for token in tokens:
        if token.tag == "code" and token.map:
            start, end = token.map
            ranges.append((line_offsets[start], line_offsets[end]))

    return ranges


@dataclass(frozen=True)
class ParserContext:
    parser: MarkdownIt
    rules: list[Callable, ...]
    attachment_rules: tuple[Callable, ...]
    image_rules: tuple[Callable, ...]


def create_parser_context(parser: MarkdownIt) -> ParserContext:
    link_rule = get_parser_rule_fn(parser, "link")
    url_bbcode_rule = get_parser_rule_fn(parser, "url_bbcode")
    image_rule = get_parser_rule_fn(parser, "image")
    short_image_rule = get_parser_rule_fn(parser, "short_image")
    img_bbcode_rule = get_parser_rule_fn(parser, "img_bbcode")

    return ParserContext(
        parser=parser,
        rules=parser.inline.ruler.getRules(""),
        attachment_rules=(
            link_rule,
            url_bbcode_rule,
            image_rule,
            short_image_rule,
            img_bbcode_rule,
        ),
        image_rules=(image_rule, short_image_rule, img_bbcode_rule),
    )


def get_parser_rule_fn(parser: MarkdownIt, name: str) -> Callable:
    index = parser.inline.ruler.__find__(name)
    if index < 0:
        raise KeyError(name)

    return parser.inline.ruler.__rules__[index].fn


def get_match_line_from_offsets(match, offsets: list[int]) -> int | None:
    start = match.start()
    end = match.end()

    for line, offset in enumerate(offsets[:-1]):
        if start >= offset and end <= offsets[line + 1]:
            return line

    return None


def check_match_is_within_code_ranges(match, ranges: list[tuple[int, int]]) -> bool:
    start = match.start()
    end = match.end()

    for range_start, range_end in ranges:
        if start >= range_start and end <= range_end:
            return True

    return False


def match_attachment(
    markup: str, match, context: ParserContext, start: int, end: int
) -> AttachmentMatch | None:
    ranges = []

    while start < end:
        for rule in context.rules:
            state = StateInline(markup[start:end], context.parser, {}, [])
            if rule(state, True):
                ranges.append((rule, start, start + state.pos))
                start += state.pos
                break
        else:
            start += 1

    for rule, range_start, range_end in ranges:
        if (
            range_start < match.start()
            and range_end > match.end()
            and rule in context.attachment_rules
        ):
            return AttachmentMatch(
                id=int(match.group("attachment_id")),
                type="image" if rule in context.image_rules else "link",
                start=range_start,
                end=range_end,
            )


def attachment_match_exists(match, attachments: list[AttachmentMatch]) -> bool:
    start = match.start()
    end = match.end()

    for attachment in attachments:
        if attachment.start < start and attachment.end > end:
            return True

    return False
