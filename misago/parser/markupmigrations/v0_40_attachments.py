import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from markdown_it import MarkdownIt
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
    start: int
    end: int


def v0_40_attachment_markup_migration(markup: str, attachment: "Attachment") -> str:
    data = get_attachment_data(markup, attachment)
    if not data:
        return markup

    parser = create_parser({"use_database": False})
    tokens = tokenize(parser, markup)

    line_offsets = get_line_offsets(markup)
    code_block_ranges = get_code_block_ranges(tokens, line_offsets)

    matches = find_attachments(markup, line_offsets, code_block_ranges)
    if not matches:
        return markup

    for match in reversed(matches):
        if name := data.get(match.id):
            syntax = f"<attachment={name}:{match.id}>"
            markup = markup[: match.start] + syntax + markup[match.end :]

    return markup


def get_attachment_data(markup: str, attachment: "Attachment") -> dict[int, str]:
    attachment_ids: set[int] = set()

    for _, attachment_id in ATTACHMENT_URL.findall(markup):
        attachment_ids.add(int(attachment_id))

    if not attachment_ids:
        return {}

    queryset = attachment.objects.values_list("id", "name").filter(
        id__in=attachment_ids
    )
    return {id: name for id, name in queryset}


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
        if token.tag == "code":
            start, end = token.map
            ranges.append((line_offsets[start], line_offsets[end]))

    return ranges


def find_attachments(
    markup: str,
    line_offsets: list[int],
    code_block_ranges: list[tuple[int, int]],
) -> list[AttachmentMatch]:
    matches = []

    cursor = 0
    while True:
        match = ATTACHMENT_URL.search(markup, cursor)
        if not match:
            break

        line = get_match_line_from_offsets(match, line_offsets)
        if line is not None and not check_match_is_within_code_ranges(
            match, code_block_ranges
        ):
            if attachment := match_attachment(
                markup, match, line_offsets[line], line_offsets[line + 1]
            ):
                matches.append(attachment)

        cursor = match.start() + 1

    return remove_nested_syntax_matches(matches)


def get_match_line_from_offsets(match, offsets: list[int]) -> int | None:
    start = match.start()
    end = match.end()

    for line, offset in enumerate(offsets[:-1]):
        if start >= offset and end < offsets[line + 1]:
            return line

    return None


def check_match_is_within_code_ranges(match, ranges: list[tuple[int, int]]) -> bool:
    start = match.start()
    end = match.end()

    for range_start, range_end in ranges:
        if start >= range_start and end <= range_end:
            return True

    return False


def match_attachment(markup: str, match, start: int, end: int):
    if syntax := match_url_syntax(markup, match, start, end):
        return syntax

    if syntax := match_image_syntax(markup, match, start, end):
        return syntax

    return None


def match_url_syntax(
    markup: str, match, start: int, end: int
) -> AttachmentMatch | None:
    link_open = match.start()

    # Lookback for `](`
    while link_open > start + 2:
        if markup[link_open] == "(" and markup[link_open - 1] == "]":
            break  # Match

        if markup[link_open] in ("[", "]"):
            return None  # Broken syntax

        link_open -= 1

    if markup[link_open] != "(":
        return None

    # Lookback for "]"
    if link_open < start + 2 or markup[link_open - 1] != "]":
        return None

    text_close = link_open - 1

    # Lookback for "["
    nesting = 0

    text_open = text_close
    while text_open > 0:
        if markup[text_open] == "]":
            nesting += 1

        elif markup[text_open] == "[":
            nesting -= 1
            if not nesting:
                break

        text_open -= 1

    # Lookback for "!" - image prefix
    if text_open and markup[text_open - 1] == "!":
        return None

    # Lookahead for )
    nesting = 0
    link_close = link_open
    while link_close <= end:
        if markup[link_close] == "(":
            nesting += 1

        elif markup[link_close] == ")":
            nesting -= 1
            if not nesting:
                break

        link_close += 1

    if link_close > end:
        return None

    return AttachmentMatch(
        id=int(match.group("attachment_id")),
        start=text_open,
        end=link_close + 1,
    )


def match_image_syntax(
    markup: str, match, start: int, end: int
) -> AttachmentMatch | None:
    link_open = match.start()

    # Lookback for `!(` or `](`
    while link_open > start + 1:
        if markup[link_open] == "(" and markup[link_open - 1] in ("!", "]"):
            break  # Match

        if markup[link_open] in ("[", "]"):
            return None  # Broken syntax

        link_open -= 1

    if markup[link_open] != "(":
        return None

    if markup[link_open - 1] == "!":
        text_open = text_close = link_open
    else:
        # Lookback for "]"
        if link_open < start + 2 or markup[link_open - 1] != "]":
            return None

        text_close = link_open - 1

        # Lookback for "["
        nesting = 0

        text_open = text_close
        while text_open > 0:
            if markup[text_open] == "]":
                nesting += 1

            elif markup[text_open] == "[":
                nesting -= 1
                if not nesting:
                    break

            text_open -= 1

        # Lookback for "!" - image prefix
        if text_open and markup[text_open - 1] != "!":
            return None

    # Lookahead for )
    nesting = 0

    link_close = link_open
    while link_close <= end:
        if markup[link_close] == "(":
            nesting += 1

        elif markup[link_close] == ")":
            nesting -= 1
            if not nesting:
                break

        link_close += 1

    if link_close > end:
        return None

    return AttachmentMatch(
        id=int(match.group("attachment_id")),
        start=text_open - 1,
        end=link_close + 1,
    )


def remove_nested_syntax_matches(
    matches: list[AttachmentMatch],
) -> list[AttachmentMatch]:
    clean_matches = []

    for match in matches:
        for other_match in matches:
            if (
                other_match != match
                and other_match.start < match.start
                and other_match.end > match.end
            ):
                break
        else:
            clean_matches.append(match)

    return clean_matches
