"""The bulk upload's two customer routes (studio.bulk; the files themselves are ordinary uploads, POST /api/encounters
with a batch: studio.api.encounters). Session auth, the client contract, CSRF on the POST, every row scoped through the
caller's active membership - another practice's document is refused as one no longer waiting, never told apart - and
every answer one of studio.bulk's or studio.api's own sentences (studio.api.api_view).

    GET  /api/bulk[?batch=<uuid>[&workspace=<uuid>]]
                                    any member: with batch, that batch's documents in every state (its progress;
                                    workspace: the practice it was started in, the member's own) - oldest first, at most
                                    the files a batch takes, each with where its date came from or what the reading found
                                    (bulk.row_json); without, no document at all - how many of the practice's documents
                                    wait for a person's date (needs_date: each is given it on its own page, the lead's
                                    D630), the person's batch going (at most one) and the batch of theirs that still
                                    runs, in any practice (running: the page takes no files meanwhile - the owner's
                                    D636); always the files a batch takes (limit: settings.BULK_FILES_PER_BATCH). Every read recorded as member.list, naming the
                                    documents shown (a read of PHI: titles, the note's quotes), before it is served.
                                    Documents left in READING with no date job are first moved to NEEDS_DATE
                                    (bulk.sweep, this practice's only).
    POST /api/bulk/dates            an owner or reviewer, a person (an automated account is refused 403: these are
                                    the dates the reads could not settle): {items: [{id, service_date: "YYYY-MM-DD"} | {id,
                                    leave_out: true} | {id, read_again: true} | {id, stop: true}]}, each on its own - a
                                    date says how its card chose it (chosen: typed, own, suggested or reading: recorded
                                    with it, the lead's D809 (3)) and the record of the press that sent it (press:
                                    bulk.PRESS_KEYS - a date its record cannot show as chosen on its card, or one sent
                                    without it, is refused 'unchecked': the lead's D813 (4)); a leave out and a read
                                    again may carry the same record of their press, recorded on their rows and never
                                    judged (the lead's D817 (G)); {id, bring_back: true, press, seen} brings a left-out
                                    document back, its press and its page's seen required (the lead's D820 Q2)
                                    (bulk.confirm; the person's role read again for each) -> 200 {results: [{id, outcome:
                                    started | left_out | reading | stopped | brought_back | refused, error?, billing?,
                                    reason?, document?}]}; the body's shape is refused 400 before anything is read or
                                    written.
"""
from __future__ import annotations

import uuid

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from . import bulk, models, read_audit
from .access import active_membership
from .api import ApiError, _payload, _recorded, _require_reviewer, _page_in_practice, api_view

BULK_LIST = 'bulk'  # the list a member.list record of GET /api/bulk names (filters.list)
BATCH_UNREADABLE = 'That batch could not be read. Open Upload many again.'
ITEMS_REQUIRED = ('Send items: a list of {"id", "service_date"}, {"id", "leave_out": true}, {"id", "read_again": true}, '
                  '{"id", "stop": true} or {"batch", "stop": true}; a date, a leave out or a read again may add "seen", '
                  'the date_read its card was drawn from; a date adds "chosen" - typed, own, suggested or reading - and '
                  '"press", the record of the press that sent it: drawn, entered, since_redraw_ms, since_fill_ms, event, '
                  'pointer, repeat and text; a leave out or a read again may add its "press" too; {"id", '
                  '"bring_back": true, "press", "seen"} brings a left-out document back.')
FLAGS = ('leave_out', 'read_again', 'stop')  # an item's one act besides a date (REFUTE-3's R3-DATE-2 and Q3-S1)
CARD_ACTS = ('leave_out', 'read_again')  # ... those a card presses, which may carry the press's record (the lead's D817 (G))


def _member_of(user, value):
    """The member's active membership of the practice ``value`` names (a batch's own practice, which the page sends
    with a batch's read: REFUTE-3's R3-ACCESS-3 - a person whose active practice moved mid-batch still reads the batch
    they started), any role; 400 for no practice, 403 for none of the member's."""
    practice = bulk.practice_id(value)
    if practice is None:
        raise ApiError(400, bulk.BATCH_PRACTICE_TEXT)
    membership = (models.Membership.objects.select_related('workspace', 'workspace__category')
                  .filter(user=user, workspace_id=practice, active=True).first())
    if membership is None:
        raise ApiError(403, bulk.BATCH_ACCESS_TEXT)
    return membership


@require_GET
@api_view
@read_audit.phi_read(read_audit.MEMBER_LIST)
def bulk_list(request):
    """The practice's bulk documents (module docstring), recorded before they are served."""
    membership = active_membership(request.user)
    asked = request.GET.getlist('batch')
    batch = None
    if asked:
        batch = bulk.batch_id(asked[0]) if len(asked) == 1 else None
        if batch is None:
            raise ApiError(400, BATCH_UNREADABLE)
    named = request.GET.getlist('workspace')
    if named:  # a batch's read in the practice it was started in
        if batch is None or len(named) != 1:
            raise ApiError(400, BATCH_UNREADABLE)
        membership = _member_of(request.user, named[0])
    bulk.sweep(membership.workspace_id)
    as_of = timezone.now()
    rows = bulk.list_rows(membership, batch, user=request.user) if batch is not None else []
    shown = [row['id'] for row in rows]
    filters = {'list': BULK_LIST}
    if batch is not None:
        filters['batch'] = str(batch)
    _recorded(request, read_audit.MEMBER_LIST, workspace_id=membership.workspace_id, encounter_ids=shown,
              count=len(shown), as_of=as_of, filters=filters)
    # how many wait for a person's date: the practice's (each on its own page, the documents list showing just those),
    # or the batch's
    waiting = (bulk.waiting(membership) if batch is None
               else sum(1 for row in rows if row['state'] == bulk.NEEDS_DATE))
    # the list's every read (one batch's or all) names the person's batch going - in every practice where they may stop
    # it - so a page that holds none of its own offers its Stop from the server (D612's fourth principle; REFUTE-5's
    # R5-MONEY-1, REFUTE-6's R6-MONEY-2), and the batch of theirs that still runs, in any practice (the owner's D636: the
    # page takes no files while one does); a batch's own read in its practice names neither
    going = [] if named else bulk.going(request.user)
    running = None if named else bulk.running(request.user)
    return JsonResponse(_page_in_practice({'documents': rows, 'needs_date': waiting, 'going': going,
                                           'running': running, 'limit': settings.BULK_FILES_PER_BATCH,
                                           'batch': str(batch) if batch is not None else None}, membership))


def _items(data) -> list:
    """The confirm's items, each {'id': UUID, 'service_date': str} or {'id': UUID, 'leave_out': True}; ApiError 400 for
    any other shape, a repeated id, or more than the files a batch takes (settings.BULK_FILES_PER_BATCH)."""
    items = data.get('items')
    if not isinstance(items, list) or not items or len(items) > settings.BULK_FILES_PER_BATCH:
        raise ApiError(400, ITEMS_REQUIRED)
    out, seen = [], set()
    for item in items:
        # the batch's Stop: {batch, stop: true} (D612's fourth principle: a page rebuilt after a reload stops a batch it
        # has from the server)
        if isinstance(item, dict) and set(item) == {'batch', 'stop'} and item['stop'] is True:
            batch = bulk.batch_id(item['batch'])
            if batch is None or ('batch', batch) in seen:
                raise ApiError(400, ITEMS_REQUIRED)
            seen.add(('batch', batch))
            out.append({'batch': batch, 'stop': True})
            continue
        if not isinstance(item, dict) or not isinstance(item.get('id'), str):
            raise ApiError(400, ITEMS_REQUIRED)
        try:
            ident = uuid.UUID(item['id'])
        except ValueError:
            raise ApiError(400, ITEMS_REQUIRED) from None
        if str(ident) != item['id'].lower() or ident in seen:
            raise ApiError(400, ITEMS_REQUIRED)
        seen.add(ident)
        # what the person's card was drawn from: the act is refused 'changed' if the document shows otherwise now
        # (bulk.drawn_from; my attack on repair 10, R10A-2) - a Stop's never (the one Stop of every door)
        drawn = {'seen': item['seen']} if 'seen' in item else {}
        if drawn and (not isinstance(item['seen'], dict) or item.get('stop') is True):
            raise ApiError(400, ITEMS_REQUIRED)
        keys = set(item) - {'id', 'seen'}
        acts = keys - {'press'}
        if 'bring_back' in keys:  # a left-out document brought back: its press and its page's seen, both (D820 Q2)
            if keys != {'bring_back', 'press'} or item['bring_back'] is not True or not drawn or not bulk.press_shape(item['press']):
                raise ApiError(400, ITEMS_REQUIRED)
            out.append({'id': ident, 'bring_back': True, 'press': item['press'], **drawn})
        elif len(keys) == 1 and next(iter(keys)) in FLAGS and item[next(iter(keys))] is True:
            out.append({'id': ident, next(iter(keys)): True, **drawn})
        elif 'press' in keys and len(acts) == 1 and next(iter(acts)) in CARD_ACTS and item[next(iter(acts))] is True \
                and bulk.press_shape(item['press']):  # Don't code it's or Read again's press, as the card sends it (D817 (G))
            out.append({'id': ident, next(iter(acts)): True, 'press': item['press'], **drawn})
        elif keys - {'chosen', 'press'} == {'service_date'} and isinstance(item['service_date'], str) and (
                'chosen' not in keys or (isinstance(item['chosen'], str) and item['chosen'] in bulk.CHOSEN)) and (
                'press' not in keys or bulk.press_shape(item['press'])):  # how the card chose it (D809 (3)), its press (D813 (4))
            out.append({'id': ident, 'service_date': item['service_date'], **drawn,
                        **{key: item[key] for key in ('chosen', 'press') if key in keys}})
        else:
            raise ApiError(400, ITEMS_REQUIRED)
    return out


@require_POST
@api_view
def bulk_dates(request):
    """A person's dates for the documents waiting for theirs, and the files left out (module docstring)."""
    membership = active_membership(request.user)
    # a person who reviews in some practice of theirs: each item is then judged in its document's own practice
    # (bulk.confirm; REFUTE-5's R5-ACCESS-1: a viewer of the session's practice was refused 403 for their own batch in a
    # practice where they review)
    if not models.Membership.objects.filter(user=request.user, active=True, role__in=(
            models.Membership.OWNER, models.Membership.REVIEWER)).exists():
        _require_reviewer(membership)
    items = _items(_payload(request))
    # REFUTE-2's A1: a person confirms these dates - an automated account's dates, Leave out and Read again are refused;
    # its Stops are taken as any client's (REFUTE-6's R6-READS-4: refused with a sentence about dates, while the
    # document's own Stop stopped the same file)
    if getattr(request.user, 'actor_kind', None) == models.User.AGENT and not all(item.get('stop') for item in items):
        raise ApiError(403, bulk.PERSON_CONFIRMS_TEXT)
    results = bulk.confirm(membership, request.user, items)
    return JsonResponse(_page_in_practice({'results': results}, membership))
