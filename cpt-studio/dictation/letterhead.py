"""The practice's details - its address, its phone, its fax - which print under its name on every document signed from
then on (models.PracticeDetails; as render.note_document.details_lines says). Behind the gate, as every Dictation route.

    practice_details  GET   {letterhead: {practice, lines}, address, phone, fax, may_change}  for whoever dictates here
                      POST  {address, phone, fax}  sets them, an owner's alone; '' prints nothing, and null leaves
                            what is in force by then: a box they did not touch may hold what another window changed since.
                            Its answer is the GET's, what is in force now, and whether this changed it

A line that could not print exactly as it was typed (note_document's rule for every printed line) is refused in words,
at its field; nothing is changed but white space at a line's ends (and a letter typed as itself and its accent is kept
as the one letter: canonical_text).
"""
from __future__ import annotations

from django.db import transaction
from django.http import JsonResponse

from studio import api as house_api
from studio import audit
from studio.fable.document import canonical_text
from studio.models import Membership, Workspace

from . import compose, views_passkeys
from .models import PracticeDetails

FIELDS = ('address', 'phone', 'fax')
ADDRESS_LINES, LINE_CHARS = 3, 80

OWNERS_ONLY = "Only an owner of your practice's account can change this."
NOT_SAVED = 'Nothing was saved. Something here cannot be printed as it is typed.'
MANY = 'The address can have at most three lines.'
EMPTY = 'There is an empty line in the address. Take it out.'
LONG = f'A line can have at most {LINE_CHARS} characters.'
SPACES = 'There are two spaces in a row, or a tab. Type one space.'
CHARACTER = 'This character cannot be printed: {}'


def _problem(line) -> str:
    """Why ``line`` could not print exactly as it was typed, as its field says it; '' when it could."""
    if not line:
        return EMPTY
    if len(line) > LINE_CHARS:
        return LONG
    if '  ' in line or any(ch.isspace() and ch not in ' \u00a0' for ch in line):
        return SPACES
    what = compose._bad_character(line)
    return CHARACTER.format(what.lower()) if what else ''


def _typed(name, value) -> tuple:
    """(what is kept of the ``value`` typed in the field ``name``, why it is refused or '')."""
    value = canonical_text(value).strip()
    if not value:
        return '', ''
    lines = [line.strip() for line in value.split('\n')] if name == 'address' else [value]
    if len(lines) > ADDRESS_LINES:
        return '', MANY
    return '\n'.join(lines), next(filter(None, map(_problem, lines)), '')


def practice_details(request):
    """GET and POST /api/dictation-practice-details (the module)."""
    membership = request.dictation_membership
    may_change = membership.role == Membership.OWNER
    changed = {}
    if request.method == 'POST':
        if not may_change:
            raise house_api.ApiError(403, OWNERS_ONLY, refusal='owners_only')
        changed = {'changed': _set(request, membership)}
    row = compose.practice_details(membership.workspace_id)
    return JsonResponse({'letterhead': compose.letterhead(membership.workspace, row), 'may_change': may_change,
                         **{name: getattr(row, name, '') for name in FIELDS}, **changed})


def _set(request, membership) -> bool:
    """Keep what was typed as the row in force; False when it is in force already."""
    typed = views_passkeys._payload(request, **{name: (str, type(None)) for name in FIELDS})
    kept = {name: _typed(name, value) for name, value in typed.items() if value is not None}
    problems = {name: problem for name, (_, problem) in kept.items() if problem}
    if problems:
        raise house_api.ApiError(400, NOT_SAVED, refusal='not_printable', fields=problems)
    kept = {name: value for name, (value, _) in kept.items()}
    with transaction.atomic():
        Workspace.objects.select_for_update(no_key=True).get(pk=membership.workspace_id)  # one set at a time in a practice
        row = compose.practice_details(membership.workspace_id)
        now = {name: getattr(row, name, '') for name in FIELDS}
        if {**now, **kept} == now:
            return False
        row = PracticeDetails.objects.create(membership=membership, **{**now, **kept})
        audit.record(membership.workspace, 'dictation.practice_details_set', actor=request.user,
                     practice_details=row.pk)
    return True
