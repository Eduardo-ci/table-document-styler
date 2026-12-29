from markdown_it import MarkdownIt

from .base import read_text
from .html_reader import parse


def read(path, options):
    engine = MarkdownIt("commonmark", {"html": False}).enable("table")
    return parse(engine.render(read_text(path, options.encoding)), options)
