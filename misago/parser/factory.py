from typing import Any, Callable, Iterable, Mapping

from markdown_it import MarkdownIt
from markdown_it.utils import PresetType

from .hooks import create_parser_hook
from .plugins import (
    attachment_plugin,
    code_bbcode_plugin,
    code_plugin,
    fence_plugin,
    formatting_bbcode_plugin,
    hr_bbcode_plugin,
    img_bbcode_plugin,
    link_plugin,
    linkify_plugin,
    mention_plugin,
    quote_bbcode_plugin,
    short_image_plugin,
    spoiler_bbcode_plugin,
    url_bbcode_plugin,
)


def create_parser(options: dict | None = None) -> MarkdownIt:
    final_options = {
        "use_database": True,
        "breaks": True,
        "typographer": True,
        "linkify": True,
    }

    if options:
        final_options.update(options)

    return create_parser_hook(
        _create_parser_action,
        config="js-default",
        options=final_options,
        enable=["replacements", "smartquotes"],
        plugins=[
            attachment_plugin,
            formatting_bbcode_plugin,
            short_image_plugin,
            img_bbcode_plugin,
            link_plugin,
            linkify_plugin,
            url_bbcode_plugin,
            hr_bbcode_plugin,
            mention_plugin,
            fence_plugin,
            code_plugin,
            code_bbcode_plugin,
            quote_bbcode_plugin,
            spoiler_bbcode_plugin,
        ],
    )


def _create_parser_action(
    *,
    config: str | PresetType,
    options: Mapping[str, Any] | None = None,
    enable: str | Iterable[str] | None = None,
    disable: str | Iterable[str] | None = None,
    plugins: Iterable[Callable[[MarkdownIt], None]] | None = None,
) -> MarkdownIt:
    md = MarkdownIt(config, options)

    if plugins:
        for plugin in plugins:
            plugin(md)

    if enable:
        md.enable(enable)
    if disable:
        md.disable(disable)

    return md
