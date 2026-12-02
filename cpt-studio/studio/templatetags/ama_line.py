"""The AMA's line in a template (release 3.1, R4-7): {% load ama_line %}, then {% ama_line %} prints studio.ama.AMA_LINE,
escaped as every template value is, read when the page is drawn. The customer page's footer (templates/studio/index.html)
and the operator console's frame (templates/studio/ops_base.html) print it."""
from django import template

from studio import ama

register = template.Library()


@register.simple_tag(name='ama_line')
def ama_line() -> str:
    """The AMA's line (studio.ama.AMA_LINE)."""
    return ama.AMA_LINE
