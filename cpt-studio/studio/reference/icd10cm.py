"""What the official ICD-10-CM lists say about a code on a date of service (RELEASE-3 R3-5; D-F-3, D-F-4, D-F-31,
D-F-40, D-F-42; D-X-46). This module is in tests/test_request_identity.py's blob table: its rendered facts can enter
the checker's request (ICD10=checker, the owner's yes, D435), so any change to it is a request change - new pins, and a
gate document it touched retires to DEV (D-F-42). The importer lives apart (studio.reference.icd10cm_import, not
pinned), so a fix to the reading of an archive never re-pins a request (D-X-46).

    release_for(service_date)          the installed release in force on a date of service: among the releases whose
                                       window [effective_start, fiscal_year_end] holds the date, the one with the latest
                                       effective_start; None outside every one (B2: never a nearest year)
    check_codes(codes, service_date)   {written code: fact} for each code as written - a string, or a stored line's
                                       'code' - read against every installed release in one statement: its state, the
                                       sentence the screen shows (spec 2.8), and every installed release whose state
                                       differs, valid codes included (D-F-31)
    not_checked(codes, service_date)   the facts of codes whose lookup failed when the round was coded (a database
                                       error, R3-8, D-X-53): state not_checked, with its own sentence
    recheck(stored, service_date)      the facts to show for stored facts: each stored not_checked, not_installed or
                                       no_release_for_date fact checked again with the round's date, all of them in one
                                       statement, its sentence ending "Checked when this page was opened."; nothing
                                       stored is changed (D-F-40)
    checker_facts(labelled)            what the checker is told, with ICD10=checker only (D-F-4): the heading, then per
                                       diagnosis its label, its code as written, the sentence and the official title
    release_added(service_date)        what both reads of a round coded with ICD-10 on are told of the release in force
                                       (the lead's D-X-123): RELEASE_HEADING, then each code it added against the
                                       installed release before it, with its official title; '' when there is none

A fact is a dict of FACT_KEYS, each key always present (None, or [] for ``releases``, where it does not apply):
``state`` (one of STATES); ``text``, the sentence; ``written``, the code as written; ``dotted``, its dotted reading
(None when it is no code shape); ``date``, the date of service used (ISO, or None); ``release``, the version in force,
and ``codes_sha256``, its codes member's sha256; ``title``, the official title (the code's in the release in force, or
in the newest release when no date was entered); ``valid_under`` (a header's valid codes, all of them up to
HEADER_LIST), ``valid_under_total``, and ``next_level`` (beyond HEADER_LIST, the level below instead); ``releases``,
every installed release with the days it is in force and its state for the code ('valid', 'header' or 'absent').
recheck adds ``checked_on_read``. No fact holds a key a coded line holds (code, status, ...), so one stored beside a
line never overwrites it.

Nothing here reads anything at import, holds a code list, or changes a code, a status, the combination or an approval
(D358; D435 is the owner's exception for this identity fact only, D-F-4, which the lead's D-X-123 widens to one more
block, release_added's, for both reads: facts of the release in force read from the installed lists and the date alone,
never from the note). A code is read as written: a dotless code of the diagnosis shape is compared dotted (the dot
always follows the third character), and nothing is folded, trimmed or corrected. Every judgement stays the coding
review's.
"""
from __future__ import annotations

import copy
import datetime as dt
import re
from collections import namedtuple
from collections.abc import Mapping

from django.db import connection
from django.db.models import Exists, OuterRef

from studio import models

STATES = ('valid', 'header', 'not_in_release', 'not_icd10cm', 'not_a_shape', 'no_release_for_date', 'date_unknown',
          'not_installed', 'not_checked')
RECHECKED = ('not_checked', 'not_installed', 'no_release_for_date')  # D-F-40: the stored states reading checks again
FACT_KEYS = ('state', 'text', 'written', 'dotted', 'date', 'release', 'codes_sha256', 'title', 'valid_under',
             'valid_under_total', 'next_level', 'releases')
HEADER_LIST = 12  # R3-5: a header's valid codes, all of them up to this many; beyond it, their total and the level below
WRITTEN_SHOWN = 60  # how much of a code that is no code shape its sentence repeats
# The diagnosis shape (R3-7, QuillMD's): a letter, two letters or digits, then optionally a dot and 1-4 more
SHAPE = re.compile(r'([A-Z][A-Z0-9]{2})(?:\.?([A-Z0-9]{1,4}))?')
DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
VALID, HEADER, ABSENT = 'valid', 'header', 'absent'
NOT_INSTALLED = 'The ICD-10-CM code lists are not installed yet; this code was not checked.'
NOT_CHECKED = 'The ICD-10-CM code lists could not be read when this was coded; this code was not checked.'
NOT_ICD10CM = 'Not a code in any installed ICD-10-CM release.'
CHECKED_ON_READ = 'Checked when this page was opened.'
FACTS_HEADING = ("Official ICD-10-CM facts for the date of service (from CDC's code files; facts to check the list "
                 'against, not advice):')
# D-X-123: the heading of what release_added tells both reads - the release in force, the date it is in force for, the
# release before it - framed as facts, as FACTS_HEADING frames its own
RELEASE_HEADING = ('ICD-10-CM {release} is the release in force for the date of service {day}. The codes it added '
                   'against {earlier}, the release before it, each with its official title (official facts from the '
                   'code files, not advice):')
# a release named by its year alone, beside another of that year, is named with the month it starts (_label): written
# out, so no locale can change a sentence
MONTH_NAMES = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
               'November', 'December')

_Release = namedtuple('_Release', 'id version fiscal_year effective_start fiscal_year_end codes_sha256')


# --- the release in force -------------------------------------------------------------------------------------------

def release_for(service_date):
    """The installed DiagnosisRelease in force on ``service_date`` (a date, or 'YYYY-MM-DD'): among the releases whose
    window [effective_start, fiscal_year_end] holds it, the one with the latest effective_start. This is QuillMD's table
    exactly (D-F-3): 2025-09-30 none; 2025-10-01 to 2026-03-31 FY2026-October; 2026-04-01 to 2026-09-30 FY2026-April;
    2026-10-01 to 2027-09-30 FY2027; 2027-10-01 none until FY2028 is installed. None for no date, a date no installed
    release covers, or a value that is no date. One statement."""
    day = _date(service_date)
    if day is None:
        return None
    return (models.DiagnosisRelease.objects.filter(effective_start__lte=day, fiscal_year_end__gte=day)
            .order_by('-effective_start').first())


# --- the official-list check ----------------------------------------------------------------------------------------

def check_codes(codes, service_date) -> dict:
    """{written code: fact} (the module docstring) for ``codes`` - an iterable of codes as written, or of stored lines
    whose 'code' alone is read; one code, or one line, passed alone is taken as itself - on ``service_date``, the round's
    date of service: the date a member corrected when there is one, else the date typed at upload, as the caller chooses
    it (R3-5, D-F-31). One statement reads every code in the diagnosis shape; none runs when no code has that shape.
    Nothing passed in is changed."""
    if isinstance(codes, (str, Mapping)):
        codes = [codes]
    day = _date(service_date)
    written = _written(codes)
    dotted = {code: _dotted(code) for code in written}
    candidates = sorted({reading for reading in dotted.values() if reading is not None})
    releases, rows = _lookup(candidates) if candidates else ([], {})
    facts = {}
    for code in written:
        if dotted[code] is None:
            facts[code] = _fact(state='not_a_shape', text=f'Written as {_shown(code)}: not an ICD-10-CM code shape.',
                                written=code, date=_iso(day))
        else:
            facts[code] = _read(code, dotted[code], day, releases, rows)
    return facts


def not_checked(codes, service_date=None) -> dict:
    """{written code: fact} of codes whose lookup failed when the round was coded (R3-8: a database error, caught by the
    caller in its own savepoint, D-X-53): state not_checked and its sentence. Read again when shown (recheck)."""
    if isinstance(codes, (str, Mapping)):
        codes = [codes]
    day = _date(service_date)
    return {code: _fact(state='not_checked', text=NOT_CHECKED, written=code, dotted=_dotted(code), date=_iso(day))
            for code in _written(codes)}


def recheck(stored, service_date) -> list:
    """The facts to show for ``stored`` facts, in their order, on ``service_date`` (the round's date, D-F-40): a stored
    not_checked, not_installed or no_release_for_date fact is checked again - one statement for all of them, none when
    none is - and its sentence ends with CHECKED_ON_READ; any other is shown as stored. Each fact shown is a copy with
    ``checked_on_read``; nothing stored is changed (the stored row is never rewritten). A database error is left to the
    caller, whose read path decides what it serves (this opens no savepoint, so it adds one statement and no more)."""
    stored = list(stored)
    shown = [dict(copy.deepcopy(dict(fact)), checked_on_read=False) if isinstance(fact, Mapping) else fact
             for fact in stored]
    again = [index for index, fact in enumerate(stored)
             if isinstance(fact, Mapping) and fact.get('state') in RECHECKED and isinstance(fact.get('written'), str)]
    if not again:
        return shown
    fresh = check_codes([stored[index]['written'] for index in again], service_date)
    for index in again:
        fact = fresh[stored[index]['written']]
        shown[index] = {**fact, 'text': f"{fact['text']} {CHECKED_ON_READ}", 'checked_on_read': True}
    return shown


def checker_facts(labelled) -> str:
    """The official facts the checker is told, with ICD10=checker only (D-F-4, D435; lane C decides when): the heading,
    then one line per (label, fact) in the order given - the label, the code as written, the fact's sentence, and the
    official title when there is one. '' when there is nothing to tell. Made from the facts alone, so the request it
    joins is the same for the same facts (its pins, D-F-42)."""
    lines = [f"{label} {_shown(str(fact.get('written', '')))}: {fact.get('text')}"
             + (f" Official title: {fact['title']}." if fact.get('title') else '')
             for label, fact in labelled]
    return '\n'.join([FACTS_HEADING, *lines]) if lines else ''


def release_added(service_date) -> str:
    """What both reads of a round coded with ICD-10 on are told of the release in force (the lead's D-X-123, widening
    D435's exception to this one block): RELEASE_HEADING, naming the installed release in force on ``service_date``
    (release_for's rule: the latest effective_start among the releases whose window holds it) and the installed release
    before it (the latest that starts before it, as the importer reads its delta), then one line per code valid for
    submission in the release in force and not in the one before it - new, or a header then, as the importer counts
    'added' - in the order file's order, each with its official title in the release in force.

    Read from the installed lists and ``service_date`` alone - the round's date of service as the caller chooses it, the
    date a member corrected when there is one: no note, no context and no answer reaches it. '' when there is no date
    (or one _date cannot read), no installed release covers it, no release before it is installed, or the release added
    no code. Two statements (the releases, then the codes), one when no release covers the date or none is before it,
    none without a date. Nothing is changed."""
    day = _date(service_date)
    if day is None:
        return ''
    releases = [_Release(*row) for row in
                models.DiagnosisRelease.objects.order_by('effective_start').values_list(*_Release._fields)]
    in_force = _in_force(releases, day)
    if in_force is None:
        return ''
    before = [release for release in releases if release.effective_start < in_force.effective_start]
    if not before:
        return ''
    earlier = before[-1]
    valid_then = models.DiagnosisCode.objects.filter(release_id=earlier.id, valid=True, code=OuterRef('code'))
    added = list(models.DiagnosisCode.objects.filter(release_id=in_force.id, valid=True).filter(~Exists(valid_then))
                 .order_by('order_number', 'code').values_list('code', 'title'))
    if not added:
        return ''
    heading = RELEASE_HEADING.format(release=_named(in_force, releases), day=day.isoformat(),
                                     earlier=_named(earlier, releases))
    return '\n'.join([heading, *(f'{code} {_on_one_line(title)}' for code, title in added)])


def _named(release, releases) -> str:
    """A release as RELEASE_HEADING names it: its version, and a version that is its year's name alone ('FY2027': an
    October release named before its year had an April update) with the month it starts ('FY2027-October') when another
    installed release is of the same fiscal year - _label's rule for a release that is not read alike (refutation round
    1, R-r1-read-4) - so the whole year's name never stands for one of its releases. The stored version is unchanged."""
    year = f'FY{release.fiscal_year}'
    if release.version != year or not any(other.fiscal_year == release.fiscal_year and other.id != release.id
                                          for other in releases):
        return release.version
    return f'{year}-{MONTH_NAMES[release.effective_start.month - 1]}'


# --- reading ----------------------------------------------------------------------------------------------------------

def _date(value):
    """A date of service as a date: a date (never a datetime), or the text 'YYYY-MM-DD'. Anything else - no date entered,
    or one that cannot be read - is None, and the check then reads every installed release: no other date (the
    upload's, today's) is ever put in its place (B1)."""
    if isinstance(value, dt.datetime):
        return None
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and DATE.fullmatch(value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _iso(day):
    return day.isoformat() if day is not None else None


def _dotted(written):
    """The dotted reading of a code written in the diagnosis shape ('K635' and 'K63.5' both read 'K63.5'), else None."""
    if not isinstance(written, str):
        return None
    match = SHAPE.fullmatch(written)
    if match is None:
        return None
    head, tail = match.groups()
    return f'{head}.{tail}' if tail else head


def _written(codes) -> list:
    """Each code as written, in order and once: a string as it is; a mapping's 'code' (a stored line: nothing else of it
    is read, and nothing is written to it); anything else as its str."""
    seen = {}
    for item in codes if codes is not None else ():
        value = item.get('code') if isinstance(item, Mapping) else item
        seen.setdefault(value if isinstance(value, str) else str(value), None)
    return list(seen)


def _shown(written) -> str:
    """A code as a sentence repeats it: as written when it is printable, else with its unprintable characters escaped
    (a line break in a written code must neither break the sentence nor start a line of the checker's facts); at most
    WRITTEN_SHOWN characters. The code itself is never changed."""
    shown = written if written.isprintable() else written.encode('unicode_escape').decode('ascii')
    return shown if len(shown) <= WRITTEN_SHOWN else shown[:WRITTEN_SHOWN] + '\N{HORIZONTAL ELLIPSIS}'


def _on_one_line(title) -> str:
    """An official title as release_added's line repeats it: as stored when it is printable, else with each of its
    unprintable characters escaped and every other character as stored (lane DX repair, request-3). The importer
    refuses every character that can break a line (a control character, a line or paragraph separator:
    icd10cm_import.UNPRINTED), but not a no-break or zero-width space, a soft hyphen or another format, private-use or
    unassigned character, which str.isprintable also calls unprintable: so no title can break its line or start a line
    of its own, and such a title keeps its letters. The stored title is never changed."""
    return title if title.isprintable() else ''.join(
        character if character.isprintable() else character.encode('unicode_escape').decode('ascii')
        for character in title)


def _fact(**values) -> dict:
    fact = dict.fromkeys(FACT_KEYS)
    fact['releases'] = []
    fact.update(values)
    return fact


def _lookup(dotted):
    """One statement (R3-5: one indexed query per lookup): every installed release, each joined to its rows of these
    codes and of the codes under them (a prefix read, which icd10cm_code_prefix serves), titles for the codes themselves
    only. (releases in effective_start order, {release id: {code: (valid, title)}}). The LATERAL read ends with OFFSET 0,
    which keeps the planner from flattening it into a join: flattened, it read the whole codes table, as neither index
    serves the OR'd prefixes without the release that leads it (F12 over the three real releases: 116.8 ms for twenty
    codes); kept per release, each release's rows are read through icd10cm_code_prefix (about 1.2 ms of execution)."""
    quote = connection.ops.quote_name
    releases_table = quote(models.DiagnosisRelease._meta.db_table)
    codes_table = quote(models.DiagnosisCode._meta.db_table)
    release_column = quote(models.DiagnosisCode._meta.get_field('release').column)
    prefixes = ' OR '.join(['c.code LIKE %s'] * len(dotted))
    sql = (f'SELECT r.id, r.version, r.fiscal_year, r.effective_start, r.fiscal_year_end, r.codes_sha256, '
           f'm.code, m.valid, m.title FROM {releases_table} r LEFT JOIN LATERAL (SELECT c.code, c.valid, '
           f'CASE WHEN c.code = ANY(%s) THEN c.title END AS title FROM {codes_table} c '
           f'WHERE c.{release_column} = r.id AND ({prefixes}) OFFSET 0) m ON TRUE')
    releases, rows = {}, {}
    with connection.cursor() as cursor:
        cursor.execute(sql, [list(dotted), *(code + '%' for code in dotted)])
        for release_id, version, fiscal_year, start, end, sha256, code, valid, title in cursor.fetchall():
            releases.setdefault(release_id, _Release(release_id, version, fiscal_year, start, end, sha256))
            if code is not None:
                rows.setdefault(release_id, {})[code] = (valid, title)
    return sorted(releases.values(), key=lambda release: release.effective_start), rows


def _state(rows_of_release, dotted) -> str:
    row = rows_of_release.get(dotted)
    return ABSENT if row is None else VALID if row[0] else HEADER


def _in_force(releases, day):
    """release_for's rule over releases already read: the latest effective_start among those whose window holds day."""
    covering = [release for release in releases if release.effective_start <= day <= release.fiscal_year_end]
    return max(covering, key=lambda release: release.effective_start) if covering else None


def _windows(releases) -> list:
    """[(release, first day, last day)] in effective_start order: the days release_for answers each release for - from
    its effective_start to the day before the next release starts, when that is inside its window, else to its
    fiscal_year_end."""
    out = []
    for index, release in enumerate(releases):
        last = release.fiscal_year_end
        if index + 1 < len(releases) and releases[index + 1].effective_start <= last:
            last = releases[index + 1].effective_start - dt.timedelta(days=1)
        out.append((release, release.effective_start, last))
    return out


def _label(release, releases, states) -> str:
    """A release as a sentence names it: its fiscal year ('FY2026') when every installed release of that year reads the
    code alike, else its own version ('FY2026-April'), so two releases of one year that read it differently are never
    named as one; and a version that is the year's name alone ('FY2027': an October release named before its year had
    an April update) with the month it starts ('FY2027-October'), so the whole year's name never stands for one of its
    releases that reads the code apart (refutation round 1, R-r1-read-4). The stored version is unchanged."""
    year = f'FY{release.fiscal_year}'
    alike = {states[other.id] for other in releases if other.fiscal_year == release.fiscal_year}
    if len(alike) == 1:
        return year
    return release.version if release.version != year else f'{year}-{MONTH_NAMES[release.effective_start.month - 1]}'


def _groups(windows, releases, states) -> list:
    """[(label, first day, last day, state)] in window order: adjacent releases sharing their label and state - one
    fiscal year's releases that read the code alike - joined into one."""
    groups = []
    for release, first, last in windows:
        label, state = _label(release, releases, states), states[release.id]
        if (groups and groups[-1][0] == label and groups[-1][3] == state
                and groups[-1][2] + dt.timedelta(days=1) == first):
            groups[-1] = (label, groups[-1][1], last, state)
        else:
            groups.append((label, first, last, state))
    return groups


def _part(label, first, last, state) -> str:
    """One release's state as a sentence names it (spec 2.8): 'Valid in FY2026 (2025-10-01 to 2026-09-30).'"""
    days = f'{label} ({first.isoformat()} to {last.isoformat()})'
    if state == VALID:
        return f'Valid in {days}.'
    if state == HEADER:
        return f'A category in {days}, not valid for submission.'
    return f'Not in {days}.'


def _under(dotted, rows_of_release):
    """(every valid code under a header, sorted; the level below it, sorted) in one release's rows."""
    below = sorted(code for code in rows_of_release if code != dotted and code.startswith(dotted))
    if not below:
        return [], []
    depth = min(len(code) for code in below)
    return [code for code in below if rows_of_release[code][0]], [code for code in below if len(code) == depth]


def _under_text(valid, next_level, where='') -> str:
    """A header's valid codes as its sentence lists them ('Valid codes under it: ...', spec 2.8): all of them up to
    HEADER_LIST, else their total and the level below."""
    head = f'Valid codes under it{where}:'
    if not valid:
        return f'{head} none.'
    if len(valid) <= HEADER_LIST:
        return f'{head} {", ".join(valid)}.'
    return f'{head} {len(valid)} in all; the level below: {", ".join(next_level)}.'


def _header_values(dotted, rows_of_release):
    """(valid codes under it, the level below, the fact's header keys) of a header in one release's rows."""
    valid, next_level = _under(dotted, rows_of_release)
    listed = len(valid) <= HEADER_LIST
    return valid, next_level, {'valid_under': valid if listed else None, 'valid_under_total': len(valid),
                               'next_level': None if listed else next_level}


def _read(written, dotted, day, releases, rows) -> dict:
    """The fact of one code in the diagnosis shape on ``day`` (a date, or None), from what _lookup read."""
    base = {'written': written, 'dotted': dotted, 'date': _iso(day)}
    if not releases:
        return _fact(state='not_installed', text=NOT_INSTALLED, **base)
    windows = _windows(releases)
    states = {release.id: _state(rows.get(release.id, {}), dotted) for release in releases}
    base['releases'] = [{'version': release.version, 'first': first.isoformat(), 'last': last.isoformat(),
                         'state': states[release.id]} for release, first, last in windows]
    in_force = _in_force(releases, day) if day is not None else None
    if day is not None and in_force is None:
        return _fact(state='no_release_for_date', text=f'No installed ICD-10-CM release covers {day.isoformat()}.',
                     **base)
    if set(states.values()) == {ABSENT}:
        return _fact(state='not_icd10cm', text=NOT_ICD10CM, **base)
    if day is None:
        return _undated(dotted, releases, rows, windows, states, base)
    state, own = states[in_force.id], rows.get(in_force.id, {})
    label = _label(in_force, releases, states)
    parts = [_part(*group) for group in _groups(windows, releases, states) if group[3] != state]
    values = {'release': in_force.version, 'codes_sha256': in_force.codes_sha256}
    if state == VALID:
        kind, main = 'valid', f'Valid for submission in ICD-10-CM {label} (date of service {day.isoformat()}).'
        values['title'] = own[dotted][1]
    elif state == HEADER:
        valid, next_level, header = _header_values(dotted, own)
        kind, main = 'header', f'A category in {label}, not valid for submission. {_under_text(valid, next_level)}'
        values.update(header, title=own[dotted][1])
    else:
        kind, main = 'not_in_release', f'Not in {label}.'
    return _fact(state=kind, text=' '.join([main, *parts]), **base, **values)


def _undated(dotted, releases, rows, windows, states, base) -> dict:
    """No date of service was entered (R3-5 date_unknown): every installed release read. The code is in at least one."""
    newest = releases[-1]
    own = rows.get(newest.id, {})
    title = own[dotted][1] if dotted in own else None
    kinds = set(states.values())
    if kinds == {VALID}:
        return _fact(state='date_unknown', text='No date of service was entered: valid in every installed release.',
                     title=title, **base)
    if kinds == {HEADER}:
        valid, next_level, header = _header_values(dotted, own)
        text = ('No date of service was entered: a category in every installed release, not valid for submission. '
                + _under_text(valid, next_level, f' in {_label(newest, releases, states)}'))
        return _fact(state='date_unknown', text=text, title=title, **base, **header)
    parts = [_part(*group) for group in _groups(windows, releases, states)]
    return _fact(state='date_unknown', text=' '.join(['No date of service was entered: it depends on the date.',
                                                      *parts]), title=title, **base)
