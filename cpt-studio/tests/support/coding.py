"""Synthetic factories for the coding path's tests (studio.fable, studio.jobs, studio.state). Synthetic text only; no
real document, no network.

Release 3 (lane C; D-X-55): the fake coder is a written contract every lane's tests share. It knows the system texts the
coding path sends and routes each send to one of four roles by its system text alone - the reader (release 2's
READER_SYSTEM and release 3's READER_SYSTEM_DX), the checker (CHECKER_SYSTEM, CHECKER_SYSTEM_DX), and lane A's finder
and answer checker (studio.fable.answers' FINDER_SYSTEM and ANSWER_CHECKER_SYSTEM, read from that module once it exists)
- and a send whose system text it does not know raises UnknownSystem, which is no Exception, so studio.jobs._send
cannot record it as an unknown outcome and the test errors (a finder answered with the checker's message would read as
unreadable, and a test expecting "no found answer" would pass for the wrong reason: validate-coding A13). Lane A uses
these files and adds to them only after lane C has merged, naming each addition in its report.

D572 (the specialty check; additions only): the check's three system texts route to three roles of their own
(studio.fable.specialty's SYSTEM_TEXT, SYSTEM_PAGES and SYSTEM_REFEREE: specialty_text, specialty_pages and
specialty_ref), read from that module only while it exists, as lane A's are; FakeCoder takes an answer for each; and
specialty_message builds a read's answer - its reasoning, the cited words, and the fenced JSON.

The anesthesia build's S2 (ruling R1, the owner's D960; additions only): the anesthesia reader's and checker's texts
(prompts.READER_SYSTEM_ANES, CHECKER_SYSTEM_ANES) route to the reader and the checker, as the DX texts do; anesthesia()
and anesthetized() build a line's block and a line carrying one, and tests.support.rounds' READER_ANES and CHECKER_ANES
are READER_DX and CHECKER_DX with every line's block - so an anesthesia round is answered with blocks, and the suite
exercises its path (the texts sent, the blocks read, listed and copied) with no paid call. S2's eighth repair (the
lead's D1096, the rulings' Clarification 7; additions only): an anesthesia round reads a final answer that lacks a key
its form requires as that part unread, so formed() gives an anesthesia answer each key it leaves out as present and
empty - read as its absence was read before - and READER_ANES and CHECKER_ANES are formed.

Release 4.7 (the quote check; additions only): its one system text routes to a role of its own (studio.fable.quotecheck's
SYSTEM: quote_check), read from that module only while it exists, as the others are; FakeCoder takes an answer for it;
and quote_check_message builds a reading's answer - a sentence per quotation, and the fenced JSON.

The codes of 2027 (additions only): a round of a code year is told that year's sheet before its role's text
(studio.reference.code_year), so its system is two blocks. The coder knows them only together, as the app sends them:
the installed release's sheet, marked for the cache, then the reader's or the checker's text of that year
(year_systems). Any other text in front, a year's text with no sheet, or today's text behind one raises UnknownSystem. A
test in which another release's reader was told another sheet names that sheet (FakeCoder's ``sheets``). Since the sheet
of late 2026 a round dated 2026-07-01 or later is told one: year_system says what a round of a date is told, for a test
that holds a request's system to one text."""
from __future__ import annotations

import contextlib
import itertools
import json
from datetime import date
from types import SimpleNamespace

from django.utils import timezone

from studio import exports, file_crypto, models, storage
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.reference import code_year
from studio.storage import store_original

_counter = itertools.count(1)
PDF_BYTES = b'%PDF-1.7\n% synthetic test bytes, never parsed by the coding step\n%%EOF\n'
NOTE = ('SYNTHETIC PROCEDURE NOTE\nProcedure: colonoscopy to the cecum.\nFindings: one 6 mm polyp in the sigmoid '
        'colon, removed by cold snare.\nPlan: follow up per pathology.')
# release 3 (D-F-55): the category slug in which the features act by default (settings.FEATURE_SPECIALTIES, lane F),
# and the two that keep both features off under that default; the scope ('all',), which release 3 installs (D-X-92),
# holds all three
GI, NEUROSURGERY, ORTHOPEDICS = 'gastroenterology', 'neurosurgery', 'orthopedic-surgery'
# the owner's D558 (2026-12-03): two more specialties, outside that default scope and inside ('all',) as the others are
VEIN, BARIATRICS = 'vascular-surgery-vein', 'bariatrics-weight-loss'
# the owner's D1120 (2026-12-18): one more, outside that default scope and inside ('all',) as the others are
EYES = 'ophthalmology-eyes'
# the owner's D960 (2026-12-16; rulings R1 to R3, 2026-12-17): one more, as the others are, and a practice of its own
# (R2)
ANESTHESIA = 'anesthesia'
# no specialty: features.for_workspace answers ('off', 'off') under any scope of slugs, whatever the switches say -
# inside ('all',) only, as every category is (tests/test_r3_every_category.py)
SYNTHETIC_CATEGORY = 'synthetic-coding'


def workspace(name='Synthetic practice', slug=SYNTHETIC_CATEGORY):
    """A practice of the category ``slug``: SYNTHETIC_CATEGORY, which is no specialty - both release-3 features off
    there whatever the switches say under a scope of slugs (lane F's NEEDS 1: a flags-on test needs a specialty, or the
    scope ('all',)) -, or a specialty's slug (GI,
    NEUROSURGERY, ORTHOPEDICS: any key of provision.SPECIALTIES), its category found, or made as provisioning makes it -
    the name and profiles_version provision.SPECIALTIES gives it. Never FEATURE_SPECIALTIES=('synthetic-coding',): a
    scope settings.py refuses, so it would test a state production cannot hold."""
    if slug == SYNTHETIC_CATEGORY:
        defaults = {'name': 'Synthetic coding', 'profiles_version': 'synthetic@1'}
    else:
        from studio.management.commands import provision  # here: most tests never make a specialty's practice
        label, profiles_version = provision.SPECIALTIES[slug]
        defaults = {'name': label, 'profiles_version': profiles_version}
    category, _ = models.Category.objects.get_or_create(slug=slug, defaults=defaults)
    return models.Workspace.objects.create(name=name, category=category)


def user(username=None):
    username = username or f'coder{next(_counter)}'
    return models.User.objects.create_user(username=username, password='synthetic-pass-123!',
                                           display_name=username.title())


def member(ws, role=models.Membership.REVIEWER):
    usr = user()
    models.Membership.objects.create(user=usr, workspace=ws, role=role)
    return usr


def encounter(ws, by, *, service_date=None, insurance=None, title='Synthetic note'):
    values = {key: value for key, value in (('service_date', service_date), ('insurance', insurance)) if value}
    return models.Encounter.objects.create(workspace=ws, title=title, created_by=by, user_values=values)


def _revision(enc, by, **fields):
    number = enc.revisions.count() + 1
    rev = models.SourceRevision.objects.create(encounter=enc, number=number, synthetic_attested_by=by,
                                               synthetic_attested_at=timezone.now(), created_by=by, **fields)
    enc.current_revision = rev
    enc.save(update_fields=['current_revision', 'updated_at'])
    return rev


def paste(enc, by, text=NOTE):
    return _revision(enc, by, kind=models.SourceRevision.PASTE, pasted_text=text)


def upload(enc, by, data=PDF_BYTES, filename='synthetic-note.pdf', media_type='application/pdf'):
    storage_name, digest, size = store_original(enc.workspace_id, data, filename)
    source = models.SourceFile.objects.create(encounter=enc, original_name=filename, media_type=media_type,
                                              size=size, sha256=digest, storage_name=storage_name, uploaded_by=by)
    return _revision(enc, by, kind=models.SourceRevision.UPLOAD, source_file=source)


def _as_it_came(file: bytes, held: bytes) -> bytes:
    """``file``, once ``held``, what is kept of it, is found to be what this release keeps: the file sealed, no piece of
    it plain - or, while files are not sealed (settings.FILES_ENCRYPTION), the file itself."""
    if file_crypto.enabled():
        assert file_crypto.is_sealed(held), 'what is kept is not sealed'
        assert file and file[:24] not in held and file[-24:] not in held, 'a piece of the file is kept plain'
    else:
        assert held == file, 'what is kept is not the file'
    return file


def file_bytes(workspace_id, name, digest) -> bytes:
    """The file the app stored under ``name``, as it came: read as the app reads one (storage.read_own_original)."""
    file = storage.read_own_original(workspace_id, SimpleNamespace(storage_name=name, sha256=digest))
    return _as_it_came(file, storage.stored_path(name).read_bytes())


def report_bytes(report_id) -> bytes:
    """The report the app stored as ``report_id``, as it was made: read as the app reads one (exports.stored_bytes)."""
    report = models.ExportArtifact.objects.get(pk=report_id)
    return _as_it_came(exports.stored_bytes(report.encounter.workspace_id, report), bytes(report.content))


def text_block(text, citations=None):
    return {'type': 'text', 'text': text, 'citations': list(citations) if citations is not None else None}


def page_cite(quote, page):
    return {'type': 'page_location', 'cited_text': quote, 'document_index': 0, 'document_title': 'synthetic-note.pdf',
            'start_page_number': page, 'end_page_number': page + 1}


def char_cite(quote, start=0):
    return {'type': 'char_location', 'cited_text': quote, 'document_index': 0, 'document_title': 'Pasted text',
            'start_char_index': start, 'end_char_index': start + len(quote)}


def usage(input_tokens=12_000, output_tokens=3_000, **extra):
    return {'input_tokens': input_tokens, 'output_tokens': output_tokens, 'cache_creation_input_tokens': 0,
            'cache_read_input_tokens': 0, **extra}


def message(blocks, *, stop='end_turn', used=None, model='claude-fable-5-2', **extra):
    return {'id': f'msg_synthetic{next(_counter)}', 'type': 'message', 'role': 'assistant', 'model': model,
            'content': list(blocks), 'stop_reason': stop, 'stop_sequence': None,
            'usage': used if used is not None else usage(), **extra}


def fenced(result):
    return f'\n\n```json\n{json.dumps(result, indent=1)}\n```\n'


def reader_result(codes, *, questions=(), problems=(), diagnoses=None):
    """A reader's final JSON; with ``diagnoses`` (release 3, R3-6), its "diagnoses" list too - without it, release 2's
    shape exactly."""
    out = {'document_kind': 'synthetic colonoscopy report', 'services_found': ['colonoscopy with polypectomy'],
           'codes': list(codes), 'documentation_problems': list(problems), 'questions': list(questions)}
    if diagnoses is not None:
        out['diagnoses'] = list(diagnoses)
    return out


DX_QUOTE = 'a 6 mm sessile polyp'  # the quote the DX sections cite (tests.support.rounds), apart from the code lines'


def diagnosis(code='K63.5', status='ready', *, reason='The provider states it.', question_ids=(), evidence=None):
    """One diagnosis as the reader writes it with ICD-10 on (R3-6). Synthetic: the code is a test value, not advice."""
    return {'code': code, 'status': status, 'reason': reason,
            'evidence': evidence if evidence is not None else [{'quote': DX_QUOTE, 'page': 1}],
            'question_ids': list(question_ids)}


def pointed(code_row, *pointers):
    """A reader's code (code()) with its diagnosis pointers as written (R3-6: "diagnosis_pointers")."""
    return {**code_row, 'diagnosis_pointers': list(pointers)}


def dx_review(line, code='K63.5', verdict='agree', *, status='ready', reason='The provider states it.',
              correct_code=None, question_ids=()):
    """A checker's diagnosis review naming the reader's diagnosis line it reviews (R3-6: "diagnosis_reviews")."""
    return {'line': line, 'code': code, 'verdict': verdict, 'correct_code': correct_code or code,
            'correct_status': status, 'reason': reason, 'evidence': [{'quote': DX_QUOTE, 'page': 1}],
            'question_ids': list(question_ids)}


# The anesthesia build's S2 (ruling R1, the owner's D960): a line's anesthesia block as the anesthesia texts' contract
# gives it (prompts.ANESTHESIA_FIELDS, each in its values), and a code line carrying one. Synthetic: the times, roles,
# codes and statuses are test values for the shape, never coding advice
ANESTHESIA_QUOTE = 'screening colonoscopy under monitored anesthesia care'


def anesthesia(kind='time', *, provider='crna', add_on_to=None, date='2026-10-05', segments=(('08:02', '08:29'),),
               minutes=27, physical_status='P2', mode='mac', procedure=ANESTHESIA_QUOTE, page=1):
    """An anesthesia block, every field present (``procedure`` None writes null; else {quote, page})."""
    return {'kind': kind, 'provider': provider, 'add_on_to': add_on_to, 'date': date,
            'segments': [{'start': start, 'stop': stop} for start, stop in segments], 'minutes': minutes,
            'physical_status': physical_status, 'mode': mode,
            'procedure': None if procedure is None else {'quote': procedure, 'page': page}}


def anesthetized(row, block=None):
    """A code line (code(), a missed code) carrying ``block`` - anesthesia() by default - under "anesthesia"."""
    return {**row, 'anesthesia': anesthesia() if block is None else block}


# S2's eighth repair (the lead's D1096, the rulings' Clarification 7): an anesthesia round reads a final answer that
# lacks a key its form requires as that part unread (studio.fable.result.form_gaps), so the suite's anesthesia answers -
# most of them written before it, in release 2's or the DX shape - are given each key they leave out as present and
# empty (formed). The form is read here from the texts, apart from result.py's own reading of it: the same anchor, and
# the same keys left out (those no reader reads, and each line's anesthesia block, which keeps the block's own reading).
# Each key is filled with what its absence was read as - [] where the form gives a list, null elsewhere -, so an answer
# reads as before, but where a key's presence is itself read: a line's diagnosis_pointers and a review's
# correct_diagnosis_pointers are copied onto the row as written, an empty list there.
# S2's ninth repair (the lead's D1103, the rulings' Clarification 8; R9-4): each line's anesthesia block key is required
# too, while what it holds keeps the block's own reading and is never filled here (_FORM_OWN), so a line that leaves it
# out is given it as null - no block, the unread block's rule and its 'as written: null' line, exactly as its absence
# was read until then (amended on purpose; the key left out is read in MissingKeyTests and BlockKeyTests, through
# result.combine itself). S2's eleventh repair (R11-3): result.py now walks what a block holds, a field it leaves out a
# gap - so a block is never filled here, its fields left out read as such (ABlockValueInAnotherShapeTests). A value is
# never reshaped: a single object where the form gives a list stays one (a gap since the ninth repair, R9-5)
_FORM_LEAD = 'Use this shape:\n\n'
_FORM_LEFT_OUT = ('document_kind', 'services_found', 'correct_anesthesia')
_FORM_OWN = ('anesthesia',)


def anesthesia_form(role):
    """The JSON form the anesthesia text of ``role`` ('reader' or 'checker') gives its final answer, read as JSON."""
    text = prompts.READER_SYSTEM_ANES if role == 'reader' else prompts.CHECKER_SYSTEM_ANES
    start = text.index(_FORM_LEAD) + len(_FORM_LEAD)
    return json.loads(text[start:text.index('\n}\n\n', start) + 2])


def formed(answer, role):
    """``answer`` - a reader's or a checker's final JSON, as ``role`` names it - with every key the anesthesia form
    requires that it leaves out given as present and empty, at every level: its own keys, each object item of its
    lists (a single object where the form gives a list too, as the readers read it), each quote; each line's block key
    as null, what a block holds never filled (S2's ninth repair, R9-4). A copy: ``answer`` is never changed; an item
    that is no object is kept as it is, and a single object where the form gives a list stays a single object."""
    def fill(form, value):
        if isinstance(form, list) and form and isinstance(form[0], dict):
            if isinstance(value, list):
                return [fill(form[0], item) for item in value]
            return fill(form[0], value)
        if not (isinstance(form, dict) and isinstance(value, dict)):
            return value
        out = dict(value)
        for key, shape in form.items():
            if key in _FORM_LEFT_OUT:
                continue
            if key in _FORM_OWN:  # the block keeps its own reading: its key given as null, what it holds as written
                out.setdefault(key, None)
                continue
            out[key] = fill(shape, out[key]) if key in out else [] if isinstance(shape, list) else None
        return out
    return fill(anesthesia_form(role), answer)


def code(code='45385', status='ready', *, units=1, modifiers=(), reason='The note documents it.', question=None):
    return {'code': code, 'units': units, 'modifiers': list(modifiers), 'status': status, 'reason': reason,
            'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question': question}


def review(code='45385', verdict='agree', *, line=None, reason='Supported as listed.', status='ready', question=None):
    """A checker review; ``line`` names the reader line it reviews (FIX-SPEC 1: "L1".., the reader's codes in order).
    Without ``line`` the review names none, so it belongs to no line (studio.fable.result.combine: unmatched)."""
    out = {'code': code, 'verdict': verdict, 'correct_code': code, 'correct_units': 1, 'correct_modifiers': [],
           'correct_status': status, 'reason': reason, 'evidence': [{'quote': 'cold snare', 'page': 1}],
           'question': question}
    return {'line': line, **out} if line is not None else out


def checker_result(reviews, *, missed=(), questions=(), diagnosis_reviews=None, missed_diagnoses=None):
    """A checker's final JSON; with ``diagnosis_reviews`` or ``missed_diagnoses`` (release 3, R3-6), those lists too -
    without them, release 2's shape exactly."""
    out = {'reviews': list(reviews), 'missed_codes': list(missed), 'questions': list(questions)}
    if diagnosis_reviews is not None:
        out['diagnosis_reviews'] = list(diagnosis_reviews)
    if missed_diagnoses is not None:
        out['missed_diagnoses'] = list(missed_diagnoses)
    return out


def reader_message(result, *, used=None, stop='end_turn'):
    """A reader answer with one section per code under its marker (FIX-SPEC 1: a whole line ``LINE L<n> <code>``, in
    the list's order), each cited, and the final JSON (tests.support.rounds.reader_message writes the same)."""
    blocks = [text_block('I read the whole note.\n')]
    for number, item in enumerate(result.get('codes', []), start=1):
        blocks.append(text_block(f"\nLINE L{number} {item['code']}\n"))
        blocks.append(text_block('The polyp was removed by snare.', [page_cite('removed by cold snare', 1)]))
    blocks.append(text_block(fenced(result)))
    return message(blocks, used=used, stop=stop)


def checker_message(result, *, used=None, stop='end_turn'):
    """A checker answer with one section per review (``REVIEW <its line> <code>``; a review naming no line is marked
    L0, which is no line) and per missed code (``MISSED M<k> <code>``), each cited, and the final JSON."""
    blocks = [text_block('I read the whole note first.\n')]
    for item in result.get('reviews', []):
        line = item.get('line') if isinstance(item.get('line'), str) else 'L0'
        blocks.append(text_block(f"\nREVIEW {line} {item['code']}\n"))
        blocks.append(text_block('The snare removal is documented.', [page_cite('cold snare', 2)]))
    for number, item in enumerate(result.get('missed_codes', []), start=1):
        blocks.append(text_block(f"\nMISSED M{number} {item['code']}\n"))
        blocks.append(text_block('The snare removal is documented.', [page_cite('cold snare', 2)]))
    blocks.append(text_block(fenced(result)))
    return message(blocks, used=used, stop=stop)


def succeeded(msg):
    return fable_client.message_outcome(msg, sent=True, latency_ms=1234.5, request_id='req_synthetic')


COUNTED = 4_000  # a FakeCoder's free token count of any request, unless it is given another
READER_ROLE, CHECKER_ROLE, FINDER_ROLE, ANSWER_CHECKER_ROLE = 'reader', 'checker', 'answer_finder', 'answer_checker'
ROLES = (READER_ROLE, CHECKER_ROLE, FINDER_ROLE, ANSWER_CHECKER_ROLE)
# D572: the specialty check's three reads, each its run's purpose (studio.fable.specialty.PURPOSES)
SPECIALTY_TEXT_ROLE, SPECIALTY_PAGES_ROLE, SPECIALTY_REF_ROLE = 'specialty_text', 'specialty_pages', 'specialty_ref'
SPECIALTY_ROLES = (SPECIALTY_TEXT_ROLE, SPECIALTY_PAGES_ROLE, SPECIALTY_REF_ROLE)
QUOTE_CHECK_ROLE = 'quote_check'  # release 4.7: the quote check's one send, its run's purpose (studio.fable.quotecheck)


class UnknownSystem(BaseException):
    """A send whose system text the fake coder does not know (D-X-55). No Exception, on purpose: studio.jobs._send
    records whatever Exception a coder raises as an unknown outcome, which would turn a misrouted send into a failed
    round a test could mistake for the behaviour it expects."""


def _answer_systems() -> dict:
    """{system text: role} of lane A's two sends (release 3, R3-10: studio.fable.answers' FINDER_SYSTEM and
    ANSWER_CHECKER_SYSTEM), read from that module when it exists; {} before it does, when nothing sends them. Only the
    module's own absence is tolerated: an error inside it, or a missing name, raises."""
    try:
        from studio.fable import answers
    except ModuleNotFoundError as exc:
        if exc.name != 'studio.fable.answers':
            raise
        return {}
    return {answers.FINDER_SYSTEM: FINDER_ROLE, answers.ANSWER_CHECKER_SYSTEM: ANSWER_CHECKER_ROLE}


def _specialty_systems() -> dict:
    """{system text: role} of the specialty check's three reads (D572: studio.fable.specialty's SYSTEM_TEXT,
    SYSTEM_PAGES and SYSTEM_REFEREE), read from that module when it exists; {} before it does. Only the module's own
    absence is tolerated: an error inside it, or a missing name, raises."""
    try:
        from studio.fable import specialty
    except ModuleNotFoundError as exc:
        if exc.name != 'studio.fable.specialty':
            raise
        return {}
    return {specialty.SYSTEM_TEXT: SPECIALTY_TEXT_ROLE, specialty.SYSTEM_PAGES: SPECIALTY_PAGES_ROLE,
            specialty.SYSTEM_REFEREE: SPECIALTY_REF_ROLE}


def _quote_check_systems() -> dict:
    """{system text: role} of the quote check's one send (release 4.7: studio.fable.quotecheck's SYSTEM), read from that
    module when it exists; {} before it does. Only the module's own absence is tolerated: an error inside it, or a
    missing name, raises."""
    try:
        from studio.fable import quotecheck
    except ModuleNotFoundError as exc:
        if exc.name != 'studio.fable.quotecheck':
            raise
        return {}
    return {quotecheck.SYSTEM: QUOTE_CHECK_ROLE}


def systems() -> dict:
    """{system text: role} of every send of the coding path (D-X-55): release 2's two, release 3's two ICD-10 texts,
    the anesthesia build's two (ruling R1: READER_SYSTEM_ANES, CHECKER_SYSTEM_ANES), lane A's two once its module
    exists, the specialty check's three (D572) once its module exists, and the quote check's one (release 4.7)
    once its module exists."""
    return {prompts.READER_SYSTEM: READER_ROLE, prompts.READER_SYSTEM_DX: READER_ROLE,
            prompts.READER_SYSTEM_ANES: READER_ROLE, prompts.CHECKER_SYSTEM: CHECKER_ROLE,
            prompts.CHECKER_SYSTEM_DX: CHECKER_ROLE, prompts.CHECKER_SYSTEM_ANES: CHECKER_ROLE, **_answer_systems(),
            **_specialty_systems(), **_quote_check_systems()}


def system_text(system):
    """A request's system text: the text itself, or - with the prompt cache on (the bench patch:
    studio.fable.client.build_request marks it) - the text of its one marked text block; anything else as it is."""
    if (isinstance(system, list) and len(system) == 1 and isinstance(system[0], dict)
            and system[0].get('type') == 'text'):
        return system[0].get('text')
    return system


def year_texts(year) -> dict:
    """{today's role text: (its role, that text as a round of the code year ``year`` is sent it)}: the pairs a round
    with ICD-10 on is coded with (studio.jobs._pair), the DX pair and the anesthesia pair."""
    return {today: (role, told)
            for pair in ((prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX),
                         (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES))
            for today, told, role in zip(pair, code_year.role_texts(year.year, pair), (READER_ROLE, CHECKER_ROLE))}


def year_systems(sheets=()) -> dict:
    """{(sheet, role text): role} of every send of a round of a code year (the codes of 2027): each year's own sheet -
    or one of ``sheets``, another release's - before each of its role texts. None of a year whose file is not the pinned
    one: no round is told that."""
    out = {}
    for year in code_year.YEARS:
        with contextlib.suppress(code_year.SheetChanged):
            out.update({(sheet, told): role for sheet in (code_year.sheet(year), *sheets)
                        for role, told in year_texts(year).values()})
    return out


def year_system(text, service_date=None):
    """What a round coded with ICD-10 on and dated ``service_date`` (YYYY-MM-DD; None: no date) is sent as its system
    where ``text`` is its role's text of today: the sheet of that date's code year, marked for the cache, then that text
    as the year's rounds are sent it (year_texts); ``text`` alone for a date before the first."""
    year = code_year.for_date(date.fromisoformat(service_date) if service_date else None)
    if year is None:
        return text
    return [{'type': 'text', 'text': code_year.sheet(year), 'cache_control': {'type': 'ephemeral'}},
            {'type': 'text', 'text': year_texts(year)[text][1]}]


def role_of(system, sheets=()) -> str:
    """The role of a send by its system text alone (system_text: a marked one by its text; year_systems: two blocks, the
    first marked, by both their texts); UnknownSystem for a text the coding path never sends."""
    if isinstance(system, list) and len(system) == 2:
        role = (year_systems(sheets).get(tuple(block.get('text') for block in system))
                if system[0].get('cache_control') == fable_client.CACHE_MARKER else None)
        system = system[0].get('text')
    else:
        system = system_text(system)
        role = systems().get(system) if isinstance(system, str) else None
    if role is None:
        raise UnknownSystem(f'no role sends this system text (its first 60 characters: {str(system)[:60]!r})')
    return role


class FakeCoder:
    """Stands in for the live coder: ``reader``, ``checker``, ``answer_finder`` and ``answer_checker`` are Outcomes, or
    callables of the request returning one. Each send goes to the role its system text names (role_of: a text it does
    not know raises UnknownSystem; a known role given no answer raises AssertionError, as release 2's fake did, which
    studio.jobs._send records as an unknown outcome). Records every call as (role, request). Like the live coder it counts a request's input tokens before the send (``counted``: the count, None for a
    count that failed, or an exception the count raises); records every request it counted in ``counts``. ``sheets``:
    the sheets of a code year it knows besides the installed release's (year_systems)."""
    mode, endpoint = 'test', fable_client.ENDPOINT

    def __init__(self, reader=None, checker=None, counted=COUNTED, *, answer_finder=None, answer_checker=None,
                 specialty_text=None, specialty_pages=None, specialty_ref=None, quote_check=None, sheets=()):
        self.answers = {READER_ROLE: reader, CHECKER_ROLE: checker, FINDER_ROLE: answer_finder,
                        ANSWER_CHECKER_ROLE: answer_checker, SPECIALTY_TEXT_ROLE: specialty_text,
                        SPECIALTY_PAGES_ROLE: specialty_pages, SPECIALTY_REF_ROLE: specialty_ref,
                        QUOTE_CHECK_ROLE: quote_check}
        self.calls, self.counted, self.counts, self.sheets = [], counted, [], sheets

    def count_input_tokens(self, request):
        self.counts.append(request)
        if isinstance(self.counted, BaseException):
            raise self.counted
        return self.counted

    def send(self, request):
        role = role_of(request.stored['system'], self.sheets)
        self.calls.append((role, request))
        answer = self.answers[role]
        if answer is None:
            raise AssertionError(f'the {role} was not expected to be sent')
        return answer(request) if callable(answer) else answer

    def roles(self):
        return [role for role, _ in self.calls]


# --- D572: the specialty check's answers -------------------------------------------------------------------------------

CHECK_TITLE = 'Document'  # every check read's document title (studio.fable.specialty.TITLE)


def specialty_citation(cite, *, page=1, text=None, title=CHECK_TITLE, index=0):
    """The API's citation of ``cite`` in the check's document: a page_location on ``page`` of a PDF, or - ``text``
    given, a text document's own text - a char_location at the cited words' place in it."""
    if text is not None:
        start = text.find(cite)
        assert start >= 0, 'the cited words must be in the text'
        return {'type': 'char_location', 'cited_text': cite, 'document_index': index, 'document_title': title,
                'start_char_index': start, 'end_char_index': start + len(cite)}
    return {'type': 'page_location', 'cited_text': cite, 'document_index': index, 'document_title': title,
            'start_page_number': page, 'end_page_number': page + 1}


def specialty_result(verdict, *, practice=None, other=None, quote=None, page=None, sure=None):
    """A check read's final JSON; with ``sure`` (a referee's), its "sure" too."""
    out = {'verdict': verdict, 'practice_specialty': practice, 'other_specialty': other, 'quote': quote, 'page': page}
    if sure is not None:
        out['sure'] = sure
    return out


def specialty_message(verdict, *, practice=None, other=None, quote=None, page=None, cite=None, sure=None, text=None,
                      cite_page=None, reasoning='I read the whole document.', result=None, after='', used=None,
                      stop='end_turn', citation=None):
    """A check read's answer: its reasoning, then - with ``cite`` - the cited words in a text block carrying the API's
    citation (specialty_citation: a page_location on ``cite_page`` or ``page`` or 1, or a char_location in ``text``),
    then the fenced JSON (``result`` in place of specialty_result's when given) and ``after`` (nothing by default)."""
    blocks = [text_block(f'{reasoning}\n')]
    if cite is not None:
        made = citation or specialty_citation(cite, page=cite_page or page or 1, text=text)
        blocks.append(text_block(cite, [made]))
    final = result if result is not None else specialty_result(verdict, practice=practice, other=other, quote=quote,
                                                               page=page, sure=sure)
    blocks.append(text_block(fenced(final) + after))
    return message(blocks, used=used, stop=stop)


# --- release 4.7: the quote check's answers ------------------------------------------------------------------------------

def quote_check_result(answers):
    """A reading's final JSON: ``answers`` {id: answer word} in their order - or, release 5.1's, {id: (answer word, its
    "box")} - (a list of objects is used as written)."""
    if isinstance(answers, list):
        return {'quotations': answers}
    given = {ident: word if isinstance(word, tuple) else (word,) for ident, word in answers.items()}
    return {'quotations': [{'id': ident, **dict(zip(('answer', 'box'), item))} for ident, item in given.items()]}


def quote_check_message(answers, *, reasoning='I looked at each page.', result=None, after='', used=None,
                        stop='end_turn'):
    """A reading's answer: a sentence per quotation, then the fenced JSON (``result`` in place of quote_check_result's
    when given) and ``after`` (nothing by default)."""
    words = '\n'.join(f'{ident}: the page shows it.' for ident in (answers if isinstance(answers, dict) else {}))
    final = result if result is not None else quote_check_result(answers)
    return message([text_block(f'{reasoning}\n{words}\n'), text_block(fenced(final) + after)], used=used, stop=stop)


def quote_check_answering(word='as_written', by_quote=None):
    """A FakeCoder answer for the quote check that reads the request it is sent and answers every quotation it asks
    about with ``word`` - or, for a quotation whose words are a key of ``by_quote``, that key's word. A word may be
    (word, box), release 5.1's (quote_check_result)."""
    by_quote = by_quote or {}

    def answer(request):
        text = request.stored['messages'][0]['content'][1]['text']
        listed = json.loads(text[text.index('['):text.index('\n\nRead ')])
        return succeeded(quote_check_message({item['id']: by_quote.get(item['quotation'], word) for item in listed}))
    return answer
