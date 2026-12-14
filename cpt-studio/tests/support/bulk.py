"""Synthetic factories for the bulk upload's tests (studio.bulk, studio.dates): PDFs drawn with reportlab as the acc2
runner's own tests drew them (/home/claude/cpt-acc2-20261201/tools/tests/test_keyrepair.py draw and lines), a fake coder
for the three date reads (A the text read, B the page read, C the referee: told apart by their system text), and the
upload as the page posts it. Synthetic text only; nothing reaches the network."""
from __future__ import annotations

import io
import json
import uuid
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile

from studio import bulk as bulk_module, dates
from studio.fable import client as fable_client

MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def code_words(day) -> str:
    """Code it's words for ``day`` (YYYY-MM-DD) as the card writes them - bulk.js codeText(dayText(day)), written out
    here, never the server's own: 'Code it for Nov 14, 2026'; 'Code it' for what is no date."""
    try:
        year, month, number = (int(part) for part in str(day).split('-'))
        return f'Code it for {MONTHS[month - 1]} {number}, {year}'
    except (ValueError, IndexError):
        return 'Code it'


def press(day, **changes) -> dict:
    """The record of a press of Code it as the card sends it beside ``day`` (the lead's D813 (4); bulk.js pressOf): its
    first draw, the date entered there, a mouse's press 5 s after the draw, no chip filled - and Code it naming the date."""
    return {'drawn': 1, 'entered': 1, 'since_redraw_ms': None, 'since_fill_ms': None, 'event': 'pointerup', 'pointer': 'mouse',
            'repeat': False, 'text': code_words(day), **changes}


def pressed(item):
    """``item`` as the document's card sends a date (the lead's D813 (4)): a date sent without the record of the press that
    sent it gains one (press: Code it naming that date, entered in the draw it is sent from), and how it was chosen
    (typed) unless it says - so a test of another rule sends what the card sends; any other item, or a date that carries
    its record, is sent as it is."""
    if not isinstance(item, dict) or 'service_date' not in item or 'press' in item:
        return item
    return {'chosen': 'typed', **item, 'press': press(item['service_date'])}


def draw(rows, how='cells') -> bytes:
    """A synthetic PDF: ``rows`` is [[(x, text), ...], ...], one row a baseline 16 pt below the last; '\\f' starts a
    page. how: 'cells' (each cell its own string), 'string' (each row one string), 'object' (each page one text object,
    each cell placed by its origin), 'platypus' (reportlab's own Table of the rows' cells)."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    if how == 'platypus':
        from reportlab.platypus import SimpleDocTemplate, Table
        SimpleDocTemplate(buffer, pagesize=letter).build([Table([[cell for _, cell in row] for row in rows])])
        return buffer.getvalue()
    page = canvas.Canvas(buffer, pagesize=letter)
    pages, current = [], []
    for row in rows:
        if row == '\f':
            pages.append(current)
            current = []
        else:
            current.append(row)
    pages.append(current)
    for rows_of_page in pages:
        y = 720
        if how == 'object':
            text = page.beginText()
            text.setFont('Helvetica', 11)
            for row in rows_of_page:
                for x, cell in row:
                    text.setTextOrigin(x, y)
                    text.textOut(cell)
                y -= 16
            page.drawText(text)
        else:
            page.setFont('Helvetica', 11)
            for row in rows_of_page:
                if how == 'string':
                    page.drawString(row[0][0], y, '    '.join(cell for _, cell in row))
                else:
                    for x, cell in row:
                        page.drawString(x, y, cell)
                y -= 16
        page.showPage()
    page.save()
    return buffer.getvalue()


def lines(*texts):
    return [[(72, text)] if text != '\f' else '\f' for text in texts]


def note(*texts, how='cells') -> bytes:
    """A synthetic note: each text a line of its own ('\\f' a new page)."""
    return draw(lines(*texts), how)


def blank_pdf() -> bytes:
    """A PDF of one page with no text at all (a scan, as these readers see it)."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.showPage()
    page.save()
    return buffer.getvalue()


def answer_message(answer, *, cite=None, page=1, stop='end_turn', before='The note states the date of service.'):
    """A final message of the date read: one text block (citing ``cite`` - the passage the API would quote from the
    document - when given) and the answer as its last fenced JSON block (``answer``: a dict, or text as written)."""
    first = {'type': 'text', 'text': before + '\n'}
    if cite is not None:
        first['citations'] = [{'type': 'page_location', 'cited_text': cite, 'document_index': 0,
                               'document_title': 'note.pdf', 'start_page_number': page, 'end_page_number': page + 1}]
    body = answer if isinstance(answer, str) else json.dumps(answer)
    return {'id': 'msg_synthetic_date', 'type': 'message', 'role': 'assistant', 'model': fable_client.MODEL,
            'content': [first, {'type': 'text', 'text': f'```json\n{body}\n```'}], 'stop_reason': stop,
            'stop_sequence': None, 'usage': {'input_tokens': 1_500, 'output_tokens': 120}}


def answered(answer, **kwargs):
    """The outcome of a date read the API answered with ``answer`` (answer_message's)."""
    return fable_client.message_outcome(answer_message(answer, **kwargs), sent=True, latency_ms=812.0,
                                        request_id='req_synthetic_date')


def seen(date, words, *, event='the office visit this note documents', this_encounter=True, page=1,
         where='the top of the page', **kwargs):
    """Read B's outcome: the date a reader of the rendered pages gives, the words printed beside it, where it read them
    and what event the date belongs to (studio.dates.read_view's JSON)."""
    return answered({'date': date, 'words': words, 'page': page, 'where': where, 'event': event,
                     'this_encounter': this_encounter}, before='The pages show the date of service.', **kwargs)


def unseen(**kwargs):
    """Read B's outcome when the pages show no date of service."""
    return answered({'date': None, 'words': None, 'page': None, 'where': None, 'event': None, 'this_encounter': None},
                    before='The pages do not show the date of service.', **kwargs)


def ruled(date, words='', *, sure=True, reason='The pages make the date of service clear.', page=1,
          where='the top of the page', **kwargs):
    """Read C's outcome: the referee's date (or None), its words, whether it is sure, and its reason."""
    return answered({'date': date, 'words': words or None, 'page': page if date else None,
                     'where': where if date else None, 'sure': sure, 'reason': reason},
                    before='The referee looked at the pages.', **kwargs)


READ_NAMES = ('a', 'b', 'c')


def read_of(request):
    """'a', 'b' or 'c': which date read ``request`` is, by its system text (None for any other request). The names are
    looked up as they stand, so this reads a tree that has only read A (the branch before the three reads) too."""
    systems = {getattr(dates, 'SYSTEM', None): 'a', getattr(dates, 'VIEWER_SYSTEM', None): 'b',
               getattr(dates, 'REFEREE_SYSTEM', None): 'c'}
    systems.pop(None, None)
    return systems.get(request.stored.get('system'))


class DateCoder:
    """Stands in for the live coder for the date reads alone: ``outcome`` read A's, ``view`` read B's and ``referee``
    read C's - each an Outcome, a callable of the request giving one, or an exception to raise from send; a read given
    none is not expected (AssertionError: recorded in ``unexpected``, and the read is then lost as the coder's send
    raising). Counts a request's input tokens as the live coder does (``counted``: the count, None for one that
    failed). Records every request sent (``sent``, ``reads``: which read each was) and counted (``counts``); a request
    that is no date read raises AssertionError (no coding send is ever expected here)."""
    mode, endpoint = 'test', fable_client.ENDPOINT

    def __init__(self, outcome=None, counted=2_000, *, view=None, referee=None):
        self.outcome, self.view, self.referee, self.counted = outcome, view, referee, counted
        self.sent, self.reads, self.counts, self.unexpected = [], [], [], []

    def count_input_tokens(self, request):
        self.counts.append(request)
        return self.counted

    def send(self, request):
        read = read_of(request)
        assert read is not None, 'only the date reads are sent here'
        self.sent.append(request)
        self.reads.append(read)
        outcome = {'a': self.outcome, 'b': self.view, 'c': self.referee}[read]
        if isinstance(outcome, BaseException):
            raise outcome
        if outcome is None:
            self.unexpected.append(read)
            raise AssertionError(f'date read {read} was not expected to be sent')
        return outcome(request) if callable(outcome) else outcome

    def models(self):
        """The model each request named, by read: [(read, model)] (D567: every read is Fable, the coder's model)."""
        return [(read, request.params['model']) for read, request in zip(self.reads, self.sent)]


def several_batches(cls):
    """A test class whose person runs several batches side by side, as rounds 1 to 8 built theirs: studio.bulk.running
    answers None in it - the reader intake, the view and GET /api/bulk share - so a person's earlier batch, still read,
    never refuses their next. The owner's one batch at a time until it finishes (D636) has its own tests
    (tests/test_bulk_limits.py), and a class that sets ``one_batch_rule = True`` keeps the rule."""
    setup = cls.setUp

    def setUp(self):
        if not getattr(self, 'one_batch_rule', False):
            patcher = mock.patch.object(bulk_module, 'running', return_value=None)
            patcher.start()
            self.addCleanup(patcher.stop)
        setup(self)
    cls.setUp = setUp
    return cls


def upload(client, data, *, batch=None, workspace=None, insurance='medicare', name='synthetic-note.pdf', key=None,
           attested=True, media='application/pdf', **extra):
    """POST one file of a batch as the page does (multipart): the practice the batch was started in (``workspace``),
    and a fresh attempt key unless one is given."""
    form = {'file': SimpleUploadedFile(name, data, content_type=media), 'insurance': insurance,
            'batch': str(batch or uuid.uuid4()), 'client_key': str(key or uuid.uuid4()), **extra}
    if workspace is not None:
        form['workspace'] = str(workspace)
    if attested:
        form['synthetic_attestation'] = 'yes'
    return client.post('/api/encounters', data=form)  # tests/__init__.py adds the client header
