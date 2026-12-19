"""The operator console's frame (release 4, lane OP; the owner's console design, D477): what ops_base.html and the
console's sign-in pages draw that no view's context carries - the operator's initials (studio.customer.initials, the one
reading of them) and the QuillMD mark, inline, so the frame names no image file and no outside address.

    {% load ops_frame %}
    {{ user|ops_initials }}     the signed-in account's initials, or '' for nobody signed in
    {% ops_mark %}             the mark on its forest square (the light pages: sign-in, security key, setup)
    {% ops_mark dark=True %}   the mark alone, for the forest side of the console
    {% ops_billing_on as on %} whether billing is on: while it is off the console names no billing address (G1)
    {% ops_standing_holds as n %} how many InterpreterHolds stand (release 4.6, R46-7: every console page's banner)

The mark's paths are the front page's own (front/quillmd/site/index.html, symbol logoMark), copied as they are written
there; tests/test_r4_console.py holds the two equal."""
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

MARK_SQUARE = '<path d="M33 0H87A33 33 0 0 1 120 33V87A33 33 0 0 1 87 120H33A33 33 0 0 1 0 87V33A33 33 0 0 1 33 0Z" fill="#183d35"/>'
MARK_BAR = '<path d="M74.32 78.4L101.37 78.4L96.17 93.9L58.1 93.9L60.16 87.75Q61.71 87.29 63.16 86.67Q68.94 84.22 73.01 79.89Q73.7 79.16 74.32 78.4Z" fill="#d8eb96"/>'
MARK_LETTER = '<path d="M50.06 89.13Q42.75 89.13 36.97 86.67Q31.19 84.22 27.14 79.89Q23.09 75.55 20.95 69.85Q18.81 64.14 18.81 57.63Q18.81 48.96 22.57 41.94Q26.33 34.92 33.33 30.78Q40.33 26.63 50.09 26.63Q59.84 26.63 66.86 30.78Q73.87 34.92 77.62 41.94Q81.37 48.96 81.37 57.63Q81.37 64.14 79.23 69.85Q77.09 75.55 73.01 79.89Q68.94 84.22 63.16 86.67Q57.38 89.13 50.06 89.13Z M50.23 85.15Q55.7 85.15 59.05 81.83Q62.4 78.51 63.96 72.36Q65.52 66.21 65.52 57.71Q65.52 49.21 63.9 43.12Q62.28 37.03 58.86 33.8Q55.45 30.56 49.98 30.56Q44.55 30.56 41.16 33.8Q37.77 37.03 36.19 43.12Q34.61 49.21 34.61 57.71Q34.61 66.21 36.26 72.36Q37.9 78.51 41.35 81.83Q44.8 85.15 50.23 85.15Z" fill="#f5f5ef" stroke="#f5f5ef" stroke-width="2.2" stroke-linejoin="round"/>'
MARK_SVG = '<svg class="mark" viewBox="0 0 120 120" width="28" height="28" aria-hidden="true" focusable="false">{}</svg>'


@register.filter(name='ops_initials')
def ops_initials(user) -> str:
    """The initials of ``user`` as the practice's page shows them (studio.customer.initials), or '' for nobody."""
    if not getattr(user, 'is_authenticated', False):
        return ''
    from studio import customer  # here: the frame loads this module for every console page
    return customer.initials(user)


@register.simple_tag(name='ops_mark')
def ops_mark(dark=False) -> str:
    """The QuillMD mark as inline SVG: on its forest square, or (``dark``) the letter and its bar alone."""
    return mark_safe(MARK_SVG.format((MARK_BAR + MARK_LETTER) if dark else (MARK_SQUARE + MARK_BAR + MARK_LETTER)))


@register.simple_tag(name='ops_billing_on')
def ops_billing_on() -> bool:
    """Whether billing is on (studio.billing.enabled(), its one reader of the setting). While it is off lane BS's
    /ops/billing answers what an unknown address answers (release 3 had none), so the menu and the Spending page link
    to it only while it is on (G1; round 1 of the integration's refutation, INT-r1-5-2)."""
    from studio import billing  # here, as ops_initials imports studio.customer
    return billing.enabled()


@register.simple_tag(name='ops_standing_holds')
def ops_standing_holds() -> int:
    """How many InterpreterHolds stand (studio.jobs.standing_holds, the one reader of them): while any does, every
    coding request is refused, so every console page says so until an operator releases them (release 4.6, R46-7:
    a refused count's hold among them)."""
    from studio import jobs  # here, as ops_initials imports studio.customer
    return jobs.standing_holds().count()
