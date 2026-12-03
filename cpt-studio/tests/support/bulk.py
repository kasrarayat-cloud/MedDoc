"""Synthetic factories for the bulk upload's tests (studio.bulk, studio.dates): PDFs drawn with reportlab as the acc2
runner's own tests drew them (/home/claude/cpt-acc2-20261201/tools/tests/test_keyrepair.py draw and lines), a fake coder
for the date read, and the upload as the page posts it. Synthetic text only; nothing reaches the network."""
from __future__ import annotations

import io
import json
import uuid

from django.core.files.uploadedfile import SimpleUploadedFile

from studio import dates
from studio.fable import client as fable_client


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


class DateCoder:
    """Stands in for the live coder for the date read alone: ``outcome`` (an Outcome, a callable of the request giving
    one, or an exception to raise from send). Counts a request's input tokens as the live coder does (``counted``: the
    count, None for one that failed). Records every request sent (``sent``) and counted (``counts``); a request whose
    system text is not the date read's raises AssertionError (no coding send is ever expected here)."""
    mode, endpoint = 'test', fable_client.ENDPOINT

    def __init__(self, outcome=None, counted=2_000):
        self.outcome, self.counted, self.sent, self.counts = outcome, counted, [], []

    def count_input_tokens(self, request):
        self.counts.append(request)
        return self.counted

    def send(self, request):
        assert request.stored['system'] == dates.SYSTEM, 'only the date read is sent here'
        self.sent.append(request)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        if self.outcome is None:
            raise AssertionError('the date read was not expected to be sent')
        return self.outcome(request) if callable(self.outcome) else self.outcome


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
