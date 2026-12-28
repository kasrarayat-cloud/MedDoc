"""The physician PDF report's content: which saved facts reach the doctor-facing PDF, and in what words.

Owner directions of 2026-11-21 (the approved design handoff, then: no more TXT or CSV): the PDF is the doctor-facing
report, and the only one. This module only chooses words; studio.physician_pdf draws them.

It reads exports.snapshot (the encounter's latest done coding round, each line with its own current decision), the
snapshot every customer export has been made from, the TXT and CSV of earlier releases included:
- a draft lists every code line of the round, in stored order, with its status and its current decision if it has one,
  then what still needs a decision (the round's questions and the lines without a saved decision) and its notes;
- an approved report lists only the lines whose current decision is approve (customer.approved_lines), each with who
  approved it and when, and says how many lines of the round it leaves out. An approval made by an automated agent
  carries exports.AGENT_LINE, as the TXT and CSV of earlier releases did.
Nothing is inferred. The record has no patient identifier and no plain-language service label, so neither is printed; a
field the record does not hold prints as not recorded or not given, never a guess. A quotation is printed as stored: a
line's citations are the document's own words (pages where the document has pages); a line without citations falls back
to the coding review's own quotation, and the PDF says so. Text the coding review wrote has been through customer.shown
already (the snapshot's), so no vendor or model name reaches the PDF; no provider, run, usage or log field is read here.
Release 4.7 (the owner's rule of 2026-12-19): a quotation of the coding review's own that is the document's text,
verbatim (customer.verbatim: word for word inside a passage the API cited, on its page), is the document's words too,
printed as the page shows it - as stored, never through said() - and labelled as every quotation of its line is. Which
quotations those are is the page's own decision, made once (customer.quote_verbatim, carried by the snapshot), never
made again here (release 4.7's repair, R47DQ-CLIN-3).
Every time is printed as Dictation prints one, in the zone the report was made in (DA-27: the snapshot's 'zone'), which
it names: "21 Nov 2026, 2:02 PM PST". The day of the latest approval is that zone's too.

Making a report reads saved rows only; it writes nothing (exports.create stores the result as an ExportArtifact and
records export.created).

Release 3 (R3-17; the lead's U-Q4). From the snapshot's 'release_3' (exports.release_3_snapshot), and only when it holds
something to print: a Diagnoses section (letter, code, official title, release, status, evidence, and the official-list
note in the page's own sentence; the approved report lists approved diagnoses only), each code line's letters with the
second check's where they differ and its CPT-line fact, and the sentence that the order and the pointers are the coding
review's suggestion and the biller sets the claim's (D-F-32); the draft's answers found in the document, each passage
printed as the document's words and each reading labelled as the coding review's, with who used, changed, rejected or
withdrew which; the approved report's answers this coding review used - found, typed, chosen - and the sentence that an
answer outside the document is not part of the medical record (with the answer step off for the workspace and every
answer typed, the practice's typed answers alone and the sentence without the choice: INT-PREP's refutation of
2ba08eb7e, finding 2); the corrected date of service. The format is then cpt-studio-customer-export@4. A snapshot with
nothing of it builds release 2's report exactly, @3 (U-Q4) - with release 3.1's two changes and DA-27's times, which every
report carries.

Release 3.1 (R4-7): the ® after "CPT" where the report names the code set - its title ("CPT® coding summary", "Approved
CPT® codes"), the draft's heading and row caption ("CPT® suggestions", "CPT® suggestion") and its sentence for a round
with no code - and the AMA's line on every page, which studio.physician_pdf draws (studio.ama). "CPT STUDIO" and the
footer's "CPT-<ref>" name the product and the encounter, not the code set, and keep none. The format labels stay
@3 and @4: they name what a report holds, and the line is a fixed notice of every report, as the synthetic footer is.

The anesthesia build's S6 (the plan's section 7; ruling R1): a code line of an anesthesia round prints, after its
release-3 lines, its anesthesia details in the page's words (_anesthesia_words: the clinician's role, the kind, the time
segments, the minutes - never units or time units, R3 (a) and (b) -, the physical status as written, the anesthetic,
the line it is an add-on to and its date), CMS's base units of its code beside a Medicare claim, and the second
check's details where they differ - never a quotation, so the approved report's Excel file can carry every line -; its
reason opens with CPT Studio's own (studio.customer.code_reason, S2's R3-CLIN-5). A report that prints any of it - or
a CPT Studio reason on a code line - is cpt-studio-customer-export@5; every other report is @3 or @4 exactly as before.
All of it is an anesthesia round's alone (the lead's D1152): no line of any other round carries anesthesia details or
base units (studio.customer.code_json) and none's reason opens with CPT Studio's (its snapshot part has no
'studio_reasons', exports.release_3_snapshot), so a report of a live category is main 2a9ff087's byte for byte but for
its times (DA-27), its label included (tests/test_live_category_parity.py).

Ruling DA-18: a report made once an addendum was signed to its dictated note says so above its codes, with when, and that
its codes - or, where it lists none, its coding review - were made without it (the snapshot's 'addenda'; exports.create).
One of a coding review that read the note with its addenda (dictation.handoff.code_with_addenda) says that too, with when
they were signed (the snapshot's 'addenda_coded'). Any other report is as before.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from dictation import printzone

from . import customer, decisions, models, pagecheck, specialty
from . import physician_pdf as pdf

DRAFT, APPROVED = models.ExportArtifact.DRAFT, models.ExportArtifact.APPROVED
FORMAT_VERSION = 'cpt-studio-customer-export@3'  # release 2's: a report with no release-3 content (U-Q4)
FORMAT_VERSION_R3 = 'cpt-studio-customer-export@4'  # a report that prints release 3's content (R3-17)
FORMAT_VERSION_ANESTHESIA = 'cpt-studio-customer-export@5'  # the anesthesia build's S6: it prints anesthesia content
# The anesthesia build's S6: a code line's anesthesia details in the page's own words (studio/static/studio/app.js
# ANESTHESIA_KINDS, ANESTHESIA_ROLES, ANESTHETIC_MODES, MINUTES_NOT_GIVEN; tests/test_anesthesia_surfaces.py holds the
# two equal), each line opening with its prefix, which the Excel file's cells rebuild
ANESTHESIA_KIND_WORDS = {'time': 'Paid by anesthesia time', 'no_time': 'No anesthesia time',
                         'qualifying': 'Qualifying circumstance', 'separate': 'Reported apart from the anesthesia'}
ANESTHESIA_ROLE_WORDS = {'anesthesiologist': 'Anesthesiologist', 'crna': 'Nurse anesthetist (CRNA)',
                         'anesthesiologist_assistant': 'Anesthesiologist assistant',
                         'not_documented': "Clinician's role not documented"}
ANESTHETIC_MODE_WORDS = {'general': 'General anesthesia', 'spinal': 'Spinal', 'epidural': 'Epidural',
                         'peripheral_block': 'Peripheral block', 'mac': 'Monitored anesthesia care',
                         'other': 'Another anesthetic', 'not_documented': 'Anesthetic not documented'}
MINUTES_NOT_GIVEN = 'Minutes not given'
ANESTHESIA_PREFIX = 'Anesthesia: '
BASE_UNITS_PREFIX = 'CMS base units (Medicare): '
SECOND_ANESTHESIA_PREFIX = "Second check's anesthesia details: "
AGENT_LINE = 'Agent-executed synthetic review — not clinical approval'
SYNTHETIC_FOOTER = 'Synthetic data · Not for billing or claims'
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
DECISION_WORDS = {models.CodeDecision.APPROVE: 'Approved', models.CodeDecision.REJECT: 'Rejected'}
NO_DECISION = 'No saved decision'
# release 4.6 (R46-6): the coding review's quotation in plain words - "matched to the file" said only of what the API
# could cite (studio.pagecheck's words block)
REVIEW_QUOTE = 'Quoted by the coding review, not matched to the file word for word'
# The review-scope row of a report whose excerpts are the coding review's own (_excerpt_scope): every one (release 4.6's
# words since its repair round, the clinical lens's R46-LENS-8 - release 2's said "not checked against the document"),
# or some of them
SCOPE_QUOTED = "The coding review's own quotations, not matched to the file word for word"
SCOPE_MIXED = "Exact words from the document; marked ones are the coding review's own quotation"
# Release 4.5 (the page warnings; studio.pagecheck): the section a report prints of the round's page check, whatever
# release 3's content (exports.release_3_snapshot's 'pages': its sentences, the server's words as the page shows them).
# Release 4.6 (R46-6) names it as the page's own panel is named, and its side note hedges as the sentences it heads
# do - a quote matched on a hidden-text page was matched to that hidden text, and a sideways page's may be cited - so
# it never says that every quote of those pages "cannot" be matched
PAGE_CHECKS_TITLE = 'Pages to check'
PAGE_CHECKS_SIDE = 'Pages whose quotes may not be matched to the file word for word'
TEXT_LOCATOR = 'Text document · no page numbers'
# The insurance as saved. 'unknown' is stored both for the member's "Not sure" and for no answer at all, so it reads as
# the coding review's prompt and the review page say it: not given. Anything else is not recorded.
INSURANCE_WORDS = {'medicare': 'Medicare', 'medicaid': 'Medicaid', 'commercial': 'Commercial or other',
                   'unknown': 'Not given'}
NO_PAGE = 'Page not given'
# Release 3 (R3-17): the report's own words (spec 2.8 and R3-17), each fixed.
DX_HEADING = 'Diagnoses (ICD-10-CM)'
DX_CAPTION = 'ICD-10-CM diagnosis'
ORDER_SENTENCE = ("The order of the diagnoses and each line's pointers are the coding review's suggestion. The biller "
                  "sets the claim's order and pointers.")
DX_MANY = 'A claim lists at most 12 diagnoses; the biller chooses.'
POINTERS_MANY = 'A claim line points to at most 4 diagnoses; the biller chooses.'
CANNOT_APPROVE = 'This code cannot be approved here.'
NOT_APPROVED = 'not approved'
CHOSEN_LINE = 'Add the chosen reading to the record.'
READ_AS = 'The coding review read this as:'
FOUND_LABEL = 'Found in the document'
CONFLICT_LABEL = 'The document says different things:'
NOT_FOUND_LABEL = 'Not found in the document.'
ADDENDUM = ('An answer given by the practice outside the document, or a choice between passages that say different '
            'things, is not part of the medical record. Where a code depends on one, add it to the record (an addendum).')
USED_NOTE = 'Found in the document, typed or chosen'  # the approved report's answers: the kinds the answer step gives
# INT-PREP's refutation of 2ba08eb7e, finding 2: with the answer step off for the workspace (D-X-140 (3)) no answer is
# found in the document or chosen between passages, so an approved report whose answers were all typed says so, and its
# sentence is ADDENDUM's without the choice (exports.release_3_snapshot's offers False)
TYPED_NOTE = 'Typed by the practice'
TYPED_ADDENDUM = ('An answer given by the practice outside the document is not part of the medical record. Where a '
                  'code depends on one, add it to the record (an addendum).')
ACT_WORDS = {'used': 'Used by {who} on {when}.', 'used_auto': 'Used by {who} on {when}.',
             'rejected': 'Marked not right by {who} on {when}.', 'changed': 'Changed by {who} on {when}.',
             'withdrawn': 'Withdrawn by {who} on {when}.'}


def _day(value: date) -> str:
    return f'{value.day} {MONTHS[value.month - 1]} {value.year}'


def when(value, zone) -> str | None:
    """A saved moment in the zone named ``zone`` (the report's, DA-27): '21 Nov 2026, 2:02 PM PST'. No name is refused:
    printzone reads that as the site's zone, so a caller that lost the practice's would print another without a word."""
    if value is None:
        return None
    if not zone:
        raise ValueError('A time in a report needs the name of its zone.')
    return printzone.stamp(value, zone)


def service_day(value) -> str | None:
    """The saved date of service as the page shows it; the stored text itself if it is not a date; None if absent."""
    if not isinstance(value, str) or not value.strip() or value == 'not given':
        return None
    try:
        return _day(date.fromisoformat(value))
    except ValueError:
        return value


def said(text):
    """Text the coding review wrote, as the PDF prints it: through customer.shown() as written (an invisible character
    between a name and its version or family is a gap there, so the run is replaced whole), then cleaned of what is
    never printed (pdf.clean_text: controls become spaces, invisible format characters go) and through customer.shown()
    again, so an invisible character inside a vendor or model name cannot carry it past the name filter and be joined
    up again by the printing. Since release 4.7's repair (DQLE-2) customer.shown() reads a name past every character
    the printing deletes, so the second pass finds nothing the first did not, and the PDF prints what the page shows.
    Never applied to the document's own words: a citation, or a quotation of the coding review's own that is the
    document's text verbatim (_evidence; the owner's rule of 2026-12-19)."""
    if not isinstance(text, str):
        return text
    return customer.shown(pdf.clean_text(customer.shown(text)))


def present(text) -> bool:
    """``text`` (the coding review's) prints something a reader can see: not nothing, and not only invisible or blank."""
    return isinstance(text, str) and not pdf.blank(said(text))


AGENT_SUFFIX = ' (automated agent)'  # models.User.label for an agent member


def _named(label) -> str:
    """A member's label as the report prints it: a name that prints no ink is not a name (refutation rounds 4 and 5),
    and an agent's stays marked as one."""
    label = '' if label is None else str(label)
    base, suffix = (label[:-len(AGENT_SUFFIX)], AGENT_SUFFIX) if label.endswith(AGENT_SUFFIX) else (label, '')
    return ('Unnamed member' if pdf.blank(base) else base) + suffix


def _label(user) -> str:
    return _named(user.label())


def _unplaced(note):
    """A note of a second-check comment tied to no line (customer.UNPLACED_NOTE, then its reason) whose reason prints
    nothing reads as one with no reason: the note's own words and a full stop, never a dangling colon."""
    head = customer.UNPLACED_NOTE + ':'
    if isinstance(note, str) and note.startswith(head) and not present(note[len(head):]):
        return customer.UNPLACED_NOTE + '.'
    return note


def _plural(count: int, one: str, many: str) -> str:
    return one if count == 1 else many


def _encounter_ref(encounter) -> str:
    return encounter.pk.hex[:8].upper()


def _text_source(encounter) -> bool:
    """True when the document has no pages: pasted text or an uploaded text file."""
    source = customer.original_file(encounter)
    return source is None or source.media_type == customer.TEXT


def _source_words(encounter, round_, coded=None) -> str:
    source = customer.original_file(encounter)
    name = (source.original_name if source is not None and source.original_name
            else customer.DICTATED if customer.signed_note(encounter) else 'Pasted text')
    if coded:  # the text of this revision is the note's and then theirs
        name += f' with its {customer.addenda_word(len(coded))}'
    revision = getattr(round_, 'revision', None)
    number = getattr(revision, 'number', None)
    return f'{name} · revision {number}' if number else name


def _decision_words(decision, zone) -> str:
    if decision is None:
        return NO_DECISION
    word = DECISION_WORDS.get(decision.action, decision.action)
    return f'{word} by {_label(decision.reviewer)} · {when(decision.created_at, zone)}'


def _modifier_words(modifiers) -> str:
    if modifiers is None:
        return 'Modifiers: not given'
    # model-written, so filtered - as one list, so a name replaced mid-list reads 'the system', as in a sentence
    items = [str(item) for item in modifiers if present(str(item))]  # an item that prints nothing is none
    return 'Modifiers: ' + (said(', '.join(items)) if items else 'none')


def _row_state(item) -> str:
    decision = item['decided']
    if decision is not None:
        return DECISION_WORDS.get(decision.action, decision.action)
    if item['status'] == 'needs_answer':
        return 'Answer needed'
    if item['status'] in decisions.DECIDABLE:
        return 'Decision needed'
    return 'Not supported'


def _evidence(item, verified: bool, text_source: bool, note=None, pages=None, words=None, *, written) -> tuple:
    """A line's quotations as printed, each with its locator. Release 4.5: a quote the line's page note covers
    (``note``: the line's, as the page shows it; ``pages``: how many pages the file has) carries short words after its
    locator - its OWN page's (``words``: the snapshot's, pagecheck.quote_words; refutation D976), never the line's
    first kind for every quote, and never "checked" for an uncited line (pagecheck.quote_short) - and never in the
    row's details or its evidence reference, which the Excel file's check compares. Release 4.7 (R47-6): a quote the
    quote check read again carries its second reading's words in their place (pagecheck.read_short: the note's 'reads',
    by the quote's index - the note and item['quotes'] are customer._quoted's, in the same order) - "second reading of
    the page image: ...", never a match with the file. R47B-CLIN-1 (the lead's D1095): never after a quote the name
    filter rewrote as it is printed (said's second pass: a name an invisible character split, joined up by the
    printing) - those printed words were never read; the page's own first pass is customer._quoted's. The owner's
    rule of 2026-12-19: a quote of an uncited line that is the document's own text, verbatim, is printed as a citation
    is - as stored, cleaned only by the printing, never through said() - so it is never rewritten and keeps its
    reading; its locator is its line's, REVIEW_QUOTE included. Release 4.7's repair (R47DQ-CLIN-3, the lead's D1154):
    which quotes those are is the page's decision, made once for each quote it shows (``written``: the line's
    customer.quote_verbatim, carried by the snapshot - its release_3 'verbatim', a diagnosis's own 'verbatim' - in
    item['quotes']'s order) and never made again here, so the page, the API, record.json and the PDF print one form
    of each quote."""
    out = []
    for position, (quote, as_written) in enumerate(zip(item['quotes'], written, strict=True)):
        page = quote.get('page')
        if page:
            locator = f'Page {page}'
        else:
            locator = TEXT_LOCATOR if text_source else NO_PAGE
        if not verified:
            locator = f'{REVIEW_QUOTE} · {locator}'
        # a citation is the document's own words, printed as cleaned, and so is a quotation of the coding review's own
        # the page shows as stored (the document's text verbatim); any other is the coding review's, through said()
        documents = verified or as_written
        printed = quote['text'] if documents else said(quote['text'])
        renamed = not documents and printed != pdf.clean_text(quote['text'])  # R47B-CLIN-1: no reading beside it
        short = (None if renamed else pagecheck.read_short(note, position)) or pagecheck.quote_short(note, words, page,
                                                                                                    pages)
        if short:
            locator = f'{locator} · {short}'
        out.append(pdf.EvidenceItem(quote=printed, locator=locator))
    return tuple(out)


def _note(item, kind) -> str | None:
    parts = []
    if present(item['reason']):
        parts.append(f'Reason: {said(item["reason"])}')
    if kind == DRAFT:
        check = item['second_check']
        verdict = {True: 'agrees', False: 'disagrees'}.get(check['agrees'], 'no verdict')
        parts.append(f'Second check: {verdict}.' + (f' {said(check["reason"])}' if present(check['reason']) else ''))
        if present(item['question']):
            parts.append(f'Question: {said(item["question"])}')
    return ' '.join(parts) or None


def _reviewers(decided) -> str | None:
    # one entry per member, so two members whose names print no ink are two "Unnamed member" entries, not one
    members = dict.fromkeys((decision.reviewer_id, _label(decision.reviewer)) for decision in decided)
    return ', '.join(label for _, label in members) if members else None


def _format_version(items, shown3: bool, r3) -> str:
    """The report's format label: @5 when it prints anesthesia content (the anesthesia build's S6: a code line's
    anesthesia words, or a CPT Studio reason on a code line - exports.release_3_snapshot's 'studio_reasons'), else @4
    with release 3's content printed, else release 2's @3 (U-Q4)."""
    if any(_anesthesia_words(item) for item in items) or r3.get('studio_reasons'):
        return FORMAT_VERSION_ANESTHESIA
    return FORMAT_VERSION_R3 if shown3 else FORMAT_VERSION


def build(snap: dict, *, encounter, round_, all_lines: int) -> pdf.PhysicianReport:
    """The report for ``snap`` (exports.snapshot of ``round_``); ``all_lines`` is how many code lines the round has."""
    kind = snap['kind']
    zone = snap['zone']  # of every time below (DA-27)
    ref = _encounter_ref(encounter)
    number = snap['round']
    title = 'Untitled document' if pdf.blank(snap['title']) else snap['title']  # a title that prints no ink: none
    index = customer.citation_index(round_)
    text_source = _text_source(encounter)
    items = snap['items']
    r3 = snap.get('release_3') or {}
    shown3 = bool(r3.get('shown'))  # release 3 (R3-17): False builds release 2's report (U-Q4), 3.1's line and marks aside
    extras = (r3.get('lines') or {}) if shown3 else {}
    # release 4.5: the round's page check, whatever release 3 prints (None: nothing printed, the report as before). A
    # line's note prints as its quotes' short words alone, never its sentence (D983) - nor the per-line rule's note on
    # an uncited line (the lead's D988), which customer.page_report leaves out: REVIEW_QUOTE labels each of its quotes
    # already, so the note would only say it again, and a report of a round release 4.4 coded is release 4.4's (D991)
    checked = r3.get('pages') if isinstance(r3.get('pages'), dict) else None
    noted = (checked.get('notes') or {}) if checked else {}
    worded = (checked.get('words') or {}) if checked else {}  # each noted quote's short words, from its own page
    total = checked.get('pages') if checked else None
    rows = []
    # release 4.7's repair (R47DQ-CLIN-3): each code line's decision for each of its quotes, the page's
    # (exports.release_3_snapshot's 'verbatim', one per item, in their order)
    for position, (item, written) in enumerate(zip(items, r3['verbatim'], strict=True), start=1):
        decision = item['decided']
        evidence = _evidence(item, customer.cited(item, index), text_source, noted.get(item['line']), total,
                             worded.get(item['line']), written=written)
        if kind == APPROVED:
            details = [when(decision.created_at, zone), f'Line {item["line"]} · {_modifier_words(item["modifiers"])}']
            if decision.reviewer_kind == models.User.AGENT:
                details.append(AGENT_LINE)
            details += _line_words(extras.get(item['line'])) + _anesthesia_words(item)
            row = pdf.CodeRow(code=item['code'], caption='Approved code', label=f'Approved by {_label(decision.reviewer)}',
                              details=tuple(details), status='Approved')
        else:
            details = [f'Line {item["line"]} · {_modifier_words(item["modifiers"])}']
            if decision is not None:
                details.append(_decision_words(decision, zone))
            if decision is not None and decision.action == models.CodeDecision.APPROVE \
                    and decision.reviewer_kind == models.User.AGENT:
                details.append(AGENT_LINE)
            details += _line_words(extras.get(item['line'])) + _anesthesia_words(item)
            row = pdf.CodeRow(code=item['code'], caption='CPT® suggestion', label=item['status_label'],
                              details=tuple(details), status=_row_state(item))
        rows.append(pdf.CodeRow(
            code=row.code, caption=row.caption, label=row.label, details=row.details,
            units=str(item['units']) if item['units'] is not None else None, status=row.status,
            evidence_ref=f'Evidence {position:02d}' if evidence else 'No excerpt', evidence=evidence,
            note=_note(item, kind)))

    # release 3 (R3-17): the diagnoses, numbered on from the code rows; none unless the snapshot prints release 3
    dx = (r3.get('diagnoses') or []) if shown3 else []
    dx_rows = tuple(_diagnosis_row(item, kind, position, index, text_source, noted.get(item['line']), total,
                                   worded.get(item['line']), zone=zone)
                    for position, item in enumerate(dx, start=len(items) + 1))
    corrected = r3.get('corrected') if shown3 else None
    decided = [item['decided'] for item in items if item['decided'] is not None]
    decided += [item['decided'] for item in dx if item['decided'] is not None]
    context = round_.context if isinstance(round_.context, dict) else {}
    approvals = [d for d in decided if d.action == models.CodeDecision.APPROVE]
    agent_approvals = [d for d in approvals if d.reviewer_kind == models.User.AGENT]
    strip = (pdf.LabelledValue('Document', title),
             pdf.LabelledValue('Date of service', service_day(corrected['date'] if corrected else snap['service_date'])),
             pdf.LabelledValue('Insurance', INSURANCE_WORDS.get(context.get('insurance'))),
             pdf.LabelledValue('Specialty', specialty.label(encounter.workspace) or None),  # D572: every one
             pdf.LabelledValue('Encounter', ref))
    review_title, review_items, notes = None, (), ()
    if kind == APPROVED:
        latest = max((decision.created_at for decision in decided), default=None)
        left_out = max(all_lines - len(items), 0)
        # beside an addendum's time, told in that one's own zone, the day says which zone's it is
        beside = latest and (snap.get('addenda') or snap.get('addenda_coded'))
        in_zone = f' ({printzone.local(latest, zone).tzname()})' if beside else ''
        metrics = ((f'{len(items):02d}', _plural(len(items), 'Approved code', 'Approved codes')),
                   (f'{left_out:02d}', 'Not approved, not listed'),
                   (printzone.day(latest, zone) if latest else '—', f'Latest approval{in_zone}'))
        approved_dx = f' · {len(dx)} {_plural(len(dx), "diagnosis", "diagnoses")} approved' if dx else ''
        record = [pdf.LabelledValue('Approved by', _reviewers(decided)),
                  pdf.LabelledValue('Approval record', f'{len(items)} {_plural(len(items), "code", "codes")} approved'
                                                       f'{approved_dx} · latest {when(latest, zone)}' if latest else None)]
        subtitle = f'The codes approved in coding review {number}: only codes with a current approval are listed.'
        codes_heading, side = 'Approved codes', 'Only codes with a current saved approval'
        closing_title = 'A record of saved approvals.'
        closing_text = ('Only codes with a current approval in CPT Studio are listed, each with who approved it and when. '
                        'It is not a submitted claim. Synthetic data, not for billing or claims.')
        empty = 'No code of this coding review has a current approval.'
    else:
        undecided = [item for item in items if item['status'] in decisions.DECIDABLE and item['decided'] is None]
        questions = customer.questions_json(round_)
        # What still needs the practice, one entry per open item, as the page offers it: every question of the round
        # (answering one makes a new coding review, whatever the decisions on its lines) and every decidable line
        # without a saved decision. A line awaiting an answer is finished by answering the round's questions (the page
        # says so on the line), so it is an entry of its own only when the round has no question to answer. The count
        # and the status are read from this list.
        unasked = [] if questions else [item for item in items if item['status'] == 'needs_answer']
        # a question the page offers whose text prints nothing (invisible text) is still a question to answer, counted
        # as the page counts it, and said to be unreadable rather than printed empty (refutation round 4)
        open_entries = [f'Question: {said(question["text"])}' if present(question['text']) else
                        f'Question{" about " + ", ".join(question["codes"]) if question["codes"] else ""}: no readable '
                        'text' for question in questions]
        open_entries += [f'{item["code"]} ({item["line"]}) needs your answer'
                         + (f': {said(item["question"])}' if present(item['question']) else '.') for item in unasked]
        # release 3: every diagnosis a decision can hold, still without one (none unless the snapshot prints release 3)
        undecided_dx = [item for item in dx if item['decidable'] and item['status'] in decisions.DECIDABLE
                        and item['decided'] is None]
        open_count = len(open_entries) + len(undecided) + len(undecided_dx)
        approved_count = sum(1 for d in decided if d.action == models.CodeDecision.APPROVE)
        rejected_count = sum(1 for d in decided if d.action == models.CodeDecision.REJECT)
        metrics = ((f'{len(items):02d}', _plural(len(items), 'Suggested code', 'Suggested codes')),
                   (f'{open_count:02d}', _plural(open_count, 'Open review item', 'Open review items')),
                   ('Pending' if open_count else 'Complete', 'Review status'))
        lines = list(open_entries)
        if undecided:
            codes = ', '.join(f'{item["code"]} ({item["line"]})' for item in undecided)
            lines.append(f'{len(undecided)} code {_plural(len(undecided), "line has", "lines have")} no saved decision: '
                         f'{codes}.')
        if undecided_dx:
            codes = ', '.join(f'{item["code"]} ({item["line"]})' for item in undecided_dx)
            lines.append(f'{len(undecided_dx)} diagnosis {_plural(len(undecided_dx), "line has", "lines have")} no saved '
                         f'decision: {codes}.')
        if lines:
            review_title, review_items = 'What still needs your decision', tuple(lines)
        notes = tuple(said(_unplaced(note)) for note in snap['notes'] if present(note))  # a note printing nothing: none
        record = [pdf.LabelledValue('Reviewer', _reviewers(decided) or 'Not yet reviewed'),
                  pdf.LabelledValue('Approval record',
                                    f'{approved_count} approved · {rejected_count} rejected' if decided
                                    else 'No saved approval')]
        subtitle = f'The codes from coding review {number}, their evidence and what still needs your decision.'
        codes_heading, side = 'CPT® suggestions', 'Status and saved decision of each line'
        closing_title = 'Prepared for a professional decision.'
        closing_text = ('This draft lists the coding review\'s suggestions and the decisions saved so far. It is not a '
                        'coding determination and not a claim: a qualified reviewer must assess each code before use. '
                        'Synthetic data, not for billing or claims.')
        empty = 'The coding review found no CPT® code to report for this document.'
    if agent_approvals:
        # qualified unless the agent made every current decision: a human's approval or rejection beside its own
        # approvals makes the review a mixed one, whose agent approvals are marked on each code
        mixed = any(d.reviewer_kind != models.User.AGENT for d in decided)
        record.append(pdf.LabelledValue(
            'Review type', f'{AGENT_LINE} — {len(agent_approvals)} of {len(approvals)} approvals, marked on each code'
            if mixed else AGENT_LINE))
    sourced = items + dx  # release 3: a diagnosis's quotes are evidence as a code's are (dx is [] for release 2's report)
    quoted = [item for item in sourced if item['quotes']]
    every_cited = all(item['quotes'] and customer.cited(item, index) for item in sourced)
    if every_cited and items:
        evidence_title = 'Every suggestion has a source.' if kind == DRAFT else 'Every approved code has a source.'
    else:
        evidence_title = 'The evidence for each code.'
    generated = snap.get('generated_at') or ''
    as_of = datetime.strptime(generated, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc) if generated else None
    scope = (('Source document', _source_words(encounter, round_, snap.get('addenda_coded')), False),
             ('Coding review', f'Review {number}{snap["trigger"]}, finished {when_text(snap["finished_at"], zone)}', False),
             _excerpt_scope(sourced, quoted, index),
             ('Prepared', f'{when(as_of, zone) or "Not recorded"} by {_named(snap["generated_by"])}', False),
             *((_corrected_scope(corrected, zone),) if corrected else ()),
             ('Report format', f'PDF · {_format_version(items, shown3, r3)}', False))
    identity = f'{title} · {ref} · Coding review {number}'
    agent_closing = ''
    if kind == APPROVED and agent_approvals:
        agent_closing = (f' {AGENT_LINE}.' if len(agent_approvals) == len(approvals) else
                         ' Approvals marked as agent-executed are synthetic reviews, not clinical approval.')
    release_3 = _release_3_sections(r3, kind, dx, dx_rows, extras, text_source, zone) if shown3 else {}
    return pdf.PhysicianReport(
        kind=pdf.APPROVED if kind == APPROVED else pdf.DRAFT,
        status_line='APPROVED CODES' if kind == APPROVED else 'DRAFT · REVIEW REQUIRED',
        identity_line=identity, header_title=title, header_suffix=f'{ref} · Coding review {number}',
        report_ref=f'CPT-{ref} · r{number}', footer_note=SYNTHETIC_FOOTER,
        eyebrow='The encounter, at a glance', title='Approved CPT® codes' if kind == APPROVED else 'CPT® coding summary',
        subtitle=subtitle, strip=strip, metrics=metrics, codes_heading=codes_heading, codes_side_note=side,
        rows=tuple(rows), empty_rows_text=empty, review_title=review_title, review_items=review_items,
        record=tuple(record), evidence_eyebrow='The reasons, in the record', evidence_title=evidence_title,
        evidence_identity=identity, no_evidence_text='No excerpt from the document was saved for this code.',
        scope=scope, closing_title=closing_title,
        closing_text=closing_text + agent_closing,
        document_title=f'CPT Studio {"approved codes" if kind == APPROVED else "draft codes"} {ref} r{number}',
        notes_title='Documentation notes', notes=notes, as_of=as_of, zone=zone, **release_3, **_page_check_fields(checked),
        **_addenda_fields(snap.get('addenda'), codes=bool(rows or dx_rows), coded=snap.get('addenda_coded')))


def _addenda_fields(addenda, *, codes, coded=None) -> dict:
    """What a report says of the signed addenda to its dictated note (PhysicianReport's addenda_note; ruling DA-18): when
    each was signed (customer.signed_stamp; no time named while one cannot be told), and what was made with them
    (``coded``) and without them (``addenda``): its ``codes``, or the coding review that found none. {} when there is
    none, so the report is drawn as before."""
    made, said = 'codes in this report were' if codes else 'coding review was', []
    if coded:
        on = _on(coded)
        said.append(f'The {made} made from the note and its {customer.addenda_word(len(coded))}{on and " signed"}{on}.')
    if addenda:
        head, them = ('An addendum to this note was', 'it') if len(addenda) == 1 else ('Addenda to this note were', 'them')
        said.append(f'{head} signed{_on(addenda)}. The {made} made without {them}.')
    return {'addenda_note': ' '.join(said)} if said else {}


def _on(addenda) -> str:
    stamps = list(dict.fromkeys(one['signed'] for one in addenda))
    return '' if None in stamps else ' ' + ' and '.join(f'on {stamp}' for stamp in stamps)


def _page_check_fields(checked) -> dict:
    """Release 4.5: the report's Page checks section (PhysicianReport's page_checks fields): the check's own sentence
    - why it was not made, or which pages were not read - then each warning's, the server's words as the page shows
    them; {} when the snapshot prints nothing of it, so the report is drawn as before."""
    if not checked:
        return {}
    lines = [checked['text']] if isinstance(checked.get('text'), str) and checked['text'] else []
    lines += [item['text'] for item in checked.get('warnings') or () if isinstance(item, dict) and item.get('text')]
    if not lines:
        return {}
    return {'page_checks_title': PAGE_CHECKS_TITLE, 'page_checks_side_note': PAGE_CHECKS_SIDE,
            'page_checks': tuple(lines)}


# --- release 3 (R3-17) -------------------------------------------------------------------------------------------------

def _pointer_words(pointer) -> str:
    """A pointer as a report prints it, as the page does: the diagnosis's letter (its line from the 13th on) and code;
    "not approved" in the approved report for a diagnosis not approved; the line it names when it names no diagnosis."""
    if pointer.get('code') is None:
        return f'{pointer["line"]} names no diagnosis'
    if pointer.get('approved') is False:
        return NOT_APPROVED
    return f'{pointer.get("letter") or pointer["line"]} {pointer["code"]}'


def _line_words(extra) -> list:
    """What a code line prints in release 3 (exports.release_3_snapshot's 'lines'): its diagnoses as the coding review
    suggests them, the second check's where they differ, the claim's limit when they pass it, its CPT-line fact (D-F-41),
    and - approved - that a chosen answer affects it. [] for a line with none of it."""
    if not extra:
        return []
    out = []
    if extra.get('pointers'):
        out.append('Diagnoses: ' + ' · '.join(_pointer_words(item) for item in extra['pointers']))
    if extra.get('second'):
        out.append('Second check suggests: ' + ' · '.join(_pointer_words(item) for item in extra['second']))
    if len(extra.get('pointers') or ()) > 4 or len(extra.get('second') or ()) > 4:
        out.append(POINTERS_MANY)
    if extra.get('fact'):
        out.append(extra['fact'])
    if extra.get('chosen'):
        out.append(CHOSEN_LINE)
    return out


def minutes_words(minutes) -> str:
    """A block's minutes as the page says them: '27 minutes', '1 minute', or MINUTES_NOT_GIVEN."""
    if type(minutes) is int and minutes >= 0:
        return f'{minutes} {"minute" if minutes == 1 else "minutes"}'
    return MINUTES_NOT_GIVEN


def anesthesia_details(block) -> str:
    """A block (studio.customer.anesthesia_json's) in words, as the page's anesthesiaWords gives them, in the block's
    order: the clinician's role, the kind, the time segments ('08:02 to 08:29', joined by commas), the minutes (on a time
    line, or where given), 'physical status' and the status as written, the anesthetic, 'add-on to' the line, the date;
    each value the server's, a value outside its words left out."""
    times = ', '.join(f'{item.get("start")} to {item.get("stop")}' for item in block.get('segments') or ()
                      if isinstance(item, dict))
    minutes = block.get('minutes')
    status = block.get('physical_status')
    parts = (ANESTHESIA_ROLE_WORDS.get(block.get('role'), ''), ANESTHESIA_KIND_WORDS.get(block.get('kind'), ''),
             times, minutes_words(minutes) if block.get('kind') == 'time' or type(minutes) is int else '',
             f'physical status {said(status).strip()}' if present(status) else '',
             ANESTHETIC_MODE_WORDS.get(block.get('mode'), ''),
             f'add-on to {block["add_on_to"]}' if isinstance(block.get('add_on_to'), str) else '',
             block['date'] if isinstance(block.get('date'), str) else '')
    return ' · '.join(part for part in parts if part)


def _anesthesia_words(item) -> list:
    """What a code line of an anesthesia round prints after its release-3 lines (module docstring): its details, CMS's
    base units of its code (a Medicare claim's), and the second check's details where they differ; [] for a line with
    none of them - every line of every other round."""
    out = []
    mine, theirs = item.get(customer.fable_result.ANESTHESIA_BLOCK), item.get('second_check_anesthesia')
    if isinstance(mine, dict):
        out.append(ANESTHESIA_PREFIX + anesthesia_details(mine))
    if type(item.get('base_units')) is int:
        out.append(f'{BASE_UNITS_PREFIX}{item["base_units"]}')
    if isinstance(theirs, dict):
        out.append(SECOND_ANESTHESIA_PREFIX + anesthesia_details(theirs))
    return out


def _diagnosis_state(item) -> str:
    decision = item['decided']
    if decision is not None:
        return DECISION_WORDS.get(decision.action, decision.action)
    if not item['decidable']:
        return 'Not supported'
    if item['status'] == 'needs_answer':
        return 'Answer needed'
    if item['status'] in decisions.DECIDABLE:
        return 'Decision needed'
    return 'Not supported'


def _diagnosis_row(item, kind, position, index, text_source, note=None, pages=None, words=None, *, zone) -> pdf.CodeRow:
    """One diagnosis as a report row (R3-17): its letter and code, its official title, its line, its release, the
    official list's note in the page's own sentence (D435), its decision, and its evidence and reasons as a code row's.
    The approved report's carries who approved it; a diagnosis no decision can hold says so (D-F-51)."""
    decision = item['decided']
    head = f'{item["letter"]} {item["code"]}' if item.get('letter') else item['code']
    details = [f'Official title: {item["title"]}' if item.get('title') else None,
               f'Line {item["line"]}' + (f' · ICD-10-CM {item["release"]}' if item.get('release') else ''),
               (item.get('reference') or {}).get('text') or None]
    if kind == APPROVED:
        details.insert(0, when(decision.created_at, zone))
        label, status = f'Approved by {_label(decision.reviewer)}', 'Approved'
    else:
        label, status = item['status_label'], _diagnosis_state(item)
        if decision is not None:
            details.append(_decision_words(decision, zone))
        if not item['decidable']:
            details.append(CANNOT_APPROVE)
    if decision is not None and decision.action == models.CodeDecision.APPROVE \
            and decision.reviewer_kind == models.User.AGENT:
        details.append(AGENT_LINE)
    evidence = _evidence(item, customer.cited(item, index), text_source, note, pages, words, written=item['verbatim'])
    return pdf.CodeRow(code=head, caption=DX_CAPTION, label=label, details=tuple(d for d in details if d),
                       units=None, status=status, evidence_ref=f'Evidence {position:02d}' if evidence else 'No excerpt',
                       evidence=evidence, note=_note(item, kind), units_shown=False, compact_code=True)


def _locator(quote, text_source, prefix='') -> str:
    """Where a passage is: its page, or what the document has instead (a text has no pages)."""
    page = quote.get('page')
    if page:
        return f'{prefix} (page {page})' if prefix else f'Page {page}'
    return prefix or (TEXT_LOCATOR if text_source else NO_PAGE)


def _passages(quotes, text_source, prefix='') -> tuple:
    """The document's own words an answer rests on, each printed exactly, as a quotation with its locator."""
    return tuple(pdf.EvidenceItem(quote=item['text'], locator=_locator(item, text_source, prefix)) for item in quotes)


def _acts_words(acts, zone) -> list:
    return [ACT_WORDS[act['action']].format(who=_named(act['by']), when=when(act['at'], zone) or 'a time not recorded')
            for act in acts if act.get('action') in ACT_WORDS]


def _chosen_words(entry, zone) -> str:
    pages = entry.get('pages') or []
    where = f' (pages {", ".join(str(page) for page in pages)})' if pages else ''
    return (f'Chosen by {_named(entry["by"])} on {when(entry["at"], zone) or "a time not recorded"} between passages that '
            f'say different things{where}')


def _question(text) -> str:
    return f'Question: {said(text)}' if present(text) else 'Question: no readable text'


def _reading(text) -> str | None:
    return f'{READ_AS} {said(text)}' if present(text) else None


def _found_entry(entry, text_source, zone) -> pdf.AnswerEntry:
    """One of the draft's answers found in the document (exports._found_entries)."""
    if entry['kind'] == 'chosen':
        return pdf.AnswerEntry(question=_question(entry['question']), lines=(_chosen_words(entry, zone),),
                               evidence=_passages([entry['quote']] if entry.get('quote') else [], text_source))
    state_ = entry.get('state')
    head = {customer.FOUND: FOUND_LABEL, customer.CONFLICTING: CONFLICT_LABEL,
            customer.NOT_FOUND: NOT_FOUND_LABEL}.get(state_) if entry['kind'] != 'acted' else None
    lines = ([head] if head else []) + _acts_words(entry.get('acts') or [], zone)
    return pdf.AnswerEntry(question=_question(entry['question']), lines=tuple(lines),
                           evidence=_passages(entry.get('quotes') or [], text_source),
                           reading=_reading(entry.get('reading')))


def _used_entry(entry, text_source, zone) -> pdf.AnswerEntry:
    """One of the approved report's answers this coding review used (exports._used): a found one as its passages, each
    "Found in the document (page N)", with the reading labelled apart; a typed one with who answered and when; a chosen
    one with who chose it, when, and the pages of the passages it was chosen among."""
    if entry['kind'] == 'found':
        lines = [ACT_WORDS['used'].format(who=_named(entry['by']), when=when(entry['at'], zone) or 'a time not recorded')]
        if entry.get('withdrawn'):
            lines.append(ACT_WORDS['withdrawn'].format(who=customer.OPERATOR, when=when(entry['withdrawn'], zone)))
        return pdf.AnswerEntry(question=_question(entry['question']), lines=tuple(lines),
                               evidence=_passages(entry.get('quotes') or [], text_source, FOUND_LABEL),
                               reading=_reading(entry.get('reading')))
    if entry['kind'] == 'chosen':
        return pdf.AnswerEntry(question=_question(entry['question']), lines=(_chosen_words(entry, zone),),
                               evidence=_passages([entry['quote']] if entry.get('quote') else [], text_source))
    answer = entry.get('answer') if isinstance(entry.get('answer'), str) else ''
    return pdf.AnswerEntry(question=_question(entry['question']),
                           lines=(f'Answer: {answer}',
                                  f'Answered by {_named(entry["by"])} on '
                                  f'{when(entry["at"], zone) or "a time not recorded"}'))


def _corrected_scope(corrected, zone) -> tuple:
    """The review-scope row of a corrected date of service, in the page's sentence (spec 2.8): its first date named by
    where it came from, as the page names it - entered at upload, read from the note, or entered by a person on a batch
    file's card (exports._corrected's ``how``; REFUTE-12's R12-MERGE-3)."""
    typed = service_day(corrected.get('typed')) or 'not given'
    how = corrected.get('how') or 'entered at upload'
    return ('Date of service', f'Corrected by {_named(corrected["by"])} on '
                               f'{when(corrected["at"], zone) or "a time not recorded"}: {service_day(corrected["date"])} '
                               f'({how}: {typed})', True)


def _release_3_sections(r3, kind, dx, dx_rows, extras, text_source, zone) -> dict:
    """The report's release-3 sections (PhysicianReport's fields): the Diagnoses section - when the report lists a
    diagnosis or a line's pointers - with the order sentence, and the answers section with, in the approved report, the
    addendum sentence when it lists an answer typed or chosen outside the document - the kinds the answer step gives
    named as such unless the step was off and every answer typed (the snapshot's offers False): then the practice's
    typed answers alone, and the sentence without the choice."""
    out: dict = {}
    pointers = any(extra.get('pointers') or extra.get('second') for extra in extras.values())
    if dx or pointers:
        out.update(diagnoses_heading=DX_HEADING,
                   diagnoses_side_note=('Only diagnoses with a current saved approval' if kind == APPROVED
                                        else 'Status and saved decision of each diagnosis'),
                   diagnoses_note=ORDER_SENTENCE + (f' {DX_MANY}' if len(dx) > 12 else ''),
                   diagnosis_rows=dx_rows,
                   empty_diagnoses_text=('No diagnosis of this coding review has a current approval.' if kind == APPROVED
                                         else 'The coding review listed no diagnosis.'))
    if kind == APPROVED:
        used = r3.get('used') or []
        if used:
            typed_only = r3.get('offers') is False  # the answer step off, every answer typed (release_3_snapshot)
            out.update(answers_title='Answers this coding review used',
                       answers_side_note=TYPED_NOTE if typed_only else USED_NOTE,
                       answers=tuple(_used_entry(entry, text_source, zone) for entry in used),
                       answers_closing=(TYPED_ADDENDUM if typed_only else ADDENDUM)
                       if any(entry['kind'] in ('typed', 'chosen') for entry in used) else '')
    else:
        found = r3.get('found') or []
        if found:
            out.update(answers_title='Answers found in the document',
                       answers_side_note="The document's own words, and the coding review's reading apart",
                       answers=tuple(_found_entry(entry, text_source, zone) for entry in found))
    return out


def quote_words() -> tuple:
    """Every word a report prints of the quotes the API cited none of - REVIEW_QUOTE on each one's locator, and the
    review-scope rows (SCOPE_QUOTED, SCOPE_MIXED) - read now: what a report's state marks of them (release 4.6, the
    clinical lens's R46-LENS-7: studio.customer.quote_mark), so a report printed with other words is made again."""
    return REVIEW_QUOTE, SCOPE_QUOTED, SCOPE_MIXED


def _excerpt_scope(items, quoted, index) -> tuple:
    """The review-scope row about the excerpts, true of the excerpts actually printed (none, unchecked or unpaged)."""
    if not items:
        return ('Source excerpts', 'No code was found, so none is shown', False)
    if not quoted:
        return ('Source excerpts', 'None was saved for these codes', True)
    cited = [item for item in quoted if customer.cited(item, index)]
    if not cited:
        return ('Source excerpts', SCOPE_QUOTED, True)
    if len(cited) < len(quoted):
        return ('Source excerpts', SCOPE_MIXED, True)
    paged = all(quote.get('page') for item in quoted for quote in item['quotes'])
    return ('Source excerpts', 'Exact words from the document' + (', with their pages' if paged else ''), False)


def when_text(stamp: str, zone) -> str:
    """A snapshot timestamp ('2026-11-21T14:02:09Z') as when() prints it; 'not recorded' when empty."""
    if not stamp:
        return 'not recorded'
    return when(datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc), zone) or 'not recorded'


def render(snap: dict, *, encounter, round_) -> bytes:
    """The PDF bytes of ``snap``. Reads saved rows only; calls no provider; writes nothing."""
    report = build(snap, encounter=encounter, round_=round_, all_lines=len(customer.line_rows(round_)))
    return pdf.render_report(report)
