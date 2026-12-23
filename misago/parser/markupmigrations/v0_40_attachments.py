import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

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

    matches = find_attachments(markup)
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


def find_attachments(markup: str) -> list[AttachmentMatch]:
    matches = []

    cursor = 0
    while True:
        if match := ATTACHMENT_URL.search(markup, cursor):
            cursor = match.start() + 1

            if syntax := match_attachment_syntax(markup, match):
                matches.append(syntax)
        else:
            break

    return remove_nested_syntax_matches(matches)


def match_attachment_syntax(markup: str, match):
    if syntax := match_url_syntax(markup, match):
        return syntax

    if syntax := match_image_syntax(markup, match):
        return syntax

    return None


def match_url_syntax(markup, match) -> AttachmentMatch | None:
    link_open = match.start()

    # Lookback for `](`
    while link_open > 2:
        if markup[link_open] == "(" and markup[link_open - 1] == "]":
            break  # Match

        if markup[link_open] in ("[", "]"):
            return None  # Broken syntax

        link_open -= 1

    if markup[link_open] != "(":
        return None

    # Lookback for "]"
    if link_open < 2 or markup[link_open - 1] != "]":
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
    max_cursor = len(markup)

    link_close = link_open
    while link_close < max_cursor:
        if markup[link_close] == "(":
            nesting += 1

        elif markup[link_close] == ")":
            nesting -= 1
            if not nesting:
                break

        link_close += 1

    if markup[link_close] != ")":
        return None

    return AttachmentMatch(
        id=int(match.group("attachment_id")),
        start=text_open,
        end=link_close + 1,
    )


def match_image_syntax(markup, match) -> AttachmentMatch | None:
    link_open = match.start()

    # Lookback for `!(` or `](`
    while link_open > 1:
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
        if link_open < 2 or markup[link_open - 1] != "]":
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
    max_cursor = len(markup)

    link_close = link_open
    while link_close < max_cursor:
        if markup[link_close] == "(":
            nesting += 1

        elif markup[link_close] == ")":
            nesting -= 1
            if not nesting:
                break

        link_close += 1

    if markup[link_close] != ")":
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
