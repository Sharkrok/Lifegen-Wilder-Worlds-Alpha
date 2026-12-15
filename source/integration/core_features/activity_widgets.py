
from html import escape
from scripts.events_module.text_adjust import shorten_text_to_fit
from .review_ui import Panel


def text(owner, rect, value, *, scroll_height=None):
    title = value if rect[1] <= 12 else None
    if title is not None:
        value = shorten_text_to_fit(title, rect[2] - 20, 16)
    widget = Panel.text(owner, rect, value)
    if title is not None and value != title:
        widget.set_tooltip(escape(title))
    if scroll_height is not None and rect[3] == scroll_height and widget.scroll_bar:
        widget.scroll_bar.set_scroll_from_start_percentage(1.0)
    return widget
