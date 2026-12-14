"""Table sections' test support (lane B's B1; BUILD-PLAN 3.1-3.4; the lead's D777). Not a test module: the suite tool
runs tests/test_*.py only. Synthetic only: template words and a made-up dictation, no patient.

- table_data(): a made-up template of format `dictation-template@4`, vein.duplex@2's released data made over - never
  a released or offered template (the build's own table content is vein.duplex@3, T9): its id `vein.duplex_tables` at
  version 1, every section given `table_columns` ([] unless a table), Superficial veins and Perforator veins tables of
  three columns each (BUILD-PLAN 3.2's columns), their cues naming the columns in the order to say them.
- table_template(): that data validated and built as the library builds a released template's record.
- TABLE_SEGMENTS and table_answer(): a made-up confirmed transcript and a note writer's answer for it holding `tables` -
  two superficial rows, one perforator row, the superficial section's own sentence after its table (BP-6), a filler
  set aside; every word of a row in one of its cells (D777's partition rule), each cell's sources its own words.
- stored(raw, template) and TableSession: a table draft through the pure checks (dictation.note.checks) exactly as lane
  N's Session drives one (tests/dictation_note_support.py) - the answer stored as the review reads it, strictly and with
  its template, every act validated on the state it would change. Since lane B's B6j (the lead's D885 (1)) the reader
  stores a table answer only LABELLED (note-answer@3, its tags as the writer gave them) and refuses an untagged one; an
  untagged table answer here - every table test written before B6j, and the paid writer's 20 recorded answers - is stored
  FROZEN as B6i's reader stored it (frozen(): note-answer@2, no tag), which the checks still read as they always did.
- review_dictation(membership, ...): a dictation in review whose live draft is a table draft stored so, its confirmed
  transcript and its note run in the database - lane N's review_dictation for a library record (BUILD-PLAN T6, T7: the
  check over each row and its acts through lane N's routes); RouteMixin, for lane N's route cases, one whose every open
  part his typed words answered.
- AutomaticRowCheck (lane B's B6c, the lead's D833 (B)): (A)'s automatic row check is parked behind ONE gate,
  dictation.note.checks.AUTOMATIC_ROW_CHECK, off as it ships; a test class of (A) holds it with the gate on.
"""
from __future__ import annotations

import copy
import json
from unittest import mock

from dictation import library
from dictation.note import checks, schema
from tests import dictation_note_support as note_support

FORMAT_4 = 'dictation-template@4'  # written out: the format's tests read its name, never only the module's constant
CATEGORY = 'vascular-surgery-vein'
TABLE_ID = 'vein.duplex_tables'
# each table's columns (key, title), in order; the tables in the template's print order
SUPERFICIAL = [('vein', 'Vein and segment'), ('diameter', 'Diameter'), ('reflux', 'Reflux')]
PERFORATORS = [('perforator', 'Perforator and site'), ('diameter', 'Diameter'), ('reflux', 'Reflux')]
TABLES = {'superficial': SUPERFICIAL, 'perforators': PERFORATORS}
CUES = {'superficial': 'By leg: each vein and segment, then its diameter, then its reflux.',
        'perforators': 'Each refluxing perforator: its site, then its diameter, then its reflux.'}
# lane B's B6b (D828 (1)): each table's one-line definition of a row, said only to the labelling read (made-up words)
ROW_DEFINITIONS = {'superficial': 'One row is one superficial vein segment of one leg, named with its level, then its '
                                  'values.',
                   'perforators': 'One row is one perforator vein of one leg at one site, then its values.'}


def table_data(*, row_definitions=False) -> dict:
    """The @4 fixture's data, fresh each call (see the module) - vein.duplex@3's words under the fixture's id; with
    ``row_definitions`` each table also carries its `table_row` (B6b, D828 (1): what one of its rows is, said only to
    the labelling read; no released template carries one yet - the fixture without it is the released words)."""
    data = copy.deepcopy(library.load('vein.duplex', 2).as_data())
    data.update(schema=FORMAT_4, id=TABLE_ID, version=1, title='Venous duplex tables',
                print_title='Venous Duplex Tables Report')
    for section in data['sections']:
        columns = TABLES.get(section['key'], ())
        section['table_columns'] = [{'key': key, 'title': title} for key, title in columns]
        if columns:
            section['shape'] = 'table'
            section['speak'] = CUES[section['key']]
            if row_definitions:
                section['table_row'] = ROW_DEFINITIONS[section['key']]
    return data


def table_template(data=None):
    """``data`` (table_data() by default) validated and built into its record, as the loader builds a released one."""
    data = table_data() if data is None else data
    library.validate(data)
    return library.build(data, library.sha256_hex(library.canonical(data)))


def other_ids(template) -> list:
    """The ids the note writer is told of for ``template`` in CATEGORY (its better_template's enum less '')."""
    return [other.id for other in library.other_templates(template, CATEGORY)]


# A made-up confirmed transcript under the fixture (S1..S7): the study, the deep veins (a filler first), two superficial
# rows, a superficial sentence that is no row's values, a perforator row, an impression.
TABLE_SEGMENTS = (
    'Venous duplex of the right leg for reflux.',
    'Um, the common femoral and femoral veins are compressible with no reflux.',
    'Great saphenous vein at the junction six millimeters with reflux of two seconds.',
    'Mid thigh five millimeters no reflux.',
    'The small saphenous vein is not dilated.',
    'Perforator at the mid calf three millimeters with reflux.',
    'Reflux in the great saphenous vein.',
)


def source(segment, words=''):
    return {'segment': segment, 'words': words}


def sentence(segment, words=''):
    return {'text': words or 'writer text', 'sources': [source(segment, words)]}


def cell(column, segment, words):
    return {'column': column, 'text': words, 'sources': [source(segment, words)]}


def fact(key, status, *sources):
    return {'fact': key, 'item': 0, 'status': status, 'sources': [source(*pair) for pair in sources],
            'missing': '' if status == 'dictated' else 'Not said in this dictation.'}


def table_answer(**changes) -> dict:
    """The writer's raw answer for TABLE_SEGMENTS under table_template(): a fresh copy, ``changes`` replacing its keys."""
    answer = {
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [
            {'section': 'study', 'items': [{'sentences': [sentence('S1')]}]},
            {'section': 'deep', 'items': [{'sentences': [
                sentence('S2', 'the common femoral and femoral veins are compressible with no reflux.')]}]},
            {'section': 'superficial', 'items': [{'sentences': [sentence('S5')]}]},
            {'section': 'impression', 'items': [{'sentences': [sentence('S7')]}]},
        ],
        'facts': [fact('legs', 'dictated', ('S1', 'right leg')), fact('extent', 'not_dictated'),
                  fact('reflux_position', 'not_dictated'),
                  fact('reflux_times', 'dictated', ('S3', 'reflux of two seconds.')),
                  fact('diameters', 'dictated', ('S3', 'six millimeters')), fact('clot_notified', 'not_dictated')],
        'set_aside': [{'segment': 'S2', 'words': 'Um,', 'why': 'filler', 'kept_as': []}],
        'tables': {
            'superficial': {'rows': [
                {'cells': [cell('vein', 'S3', 'Great saphenous vein at the junction'),
                           cell('diameter', 'S3', 'six millimeters'),
                           cell('reflux', 'S3', 'with reflux of two seconds.')]},
                {'cells': [cell('vein', 'S4', 'Mid thigh'), cell('diameter', 'S4', 'five millimeters'),
                           cell('reflux', 'S4', 'no reflux.')]},
            ]},
            'perforators': {'rows': [
                {'cells': [cell('perforator', 'S6', 'Perforator at the mid calf'),
                           cell('diameter', 'S6', 'three millimeters'), cell('reflux', 'S6', 'with reflux.')]},
            ]},
        },
    }
    answer.update(copy.deepcopy(changes))
    return copy.deepcopy(answer)


def label(position) -> str:
    """The letter label of word ``position`` as this support gives it (two letters to 'zz', three after): a test's own,
    never the product's (dictation.note.request.word_label is what it checks)."""
    letters = 'abcdefghijklmnopqrstuvwxyz'
    if position < 676:
        return letters[position // 26] + letters[position % 26]
    rest = position - 676
    return letters[rest // 676 % 26] + letters[rest // 26 % 26] + letters[rest % 26]


def tag(raw, texts=TABLE_SEGMENTS) -> dict:
    """``raw`` labelled as a labelled writer (lane B's B6j) gives it for the dictation ``texts``: a copy in which every
    well-formed source and set-aside entry (a mapping with `segment` and `words` strings) also carries `tags` - the labels
    of its words' copy in the segment it names, the first copy no source before it in the answer's order took there (a
    whole segment's: []; words its segment does not hold: none). Nothing else is touched: a malformed source stays as
    malformed as it was, for the reader to refuse."""
    from collections.abc import Mapping

    from dictation.note import checks
    read = checks.Transcript([(f'S{number}', text) for number, text in enumerate(texts, start=1)])
    taken = set()

    def labelled(source):
        if not (isinstance(source, Mapping) and isinstance(source.get('segment'), str)
                and isinstance(source.get('words'), str)):
            return
        number, words, tags = read.segment_of(source['segment']), source['words'], []
        if number is not None and words.strip():
            own = read.segment_words[number]
            keys = [checks.word_key(token) for token in words.split()]
            runs = [[own[start + at].position for at in range(len(keys))] for start in range(len(own) - len(keys) + 1)
                    if all(own[start + at].key == keys[at] for at in range(len(keys)))]
            run = next((each for each in runs if not taken.intersection(each)), runs[0] if runs else [])
            taken.update(run)
            tags = [label(position) for position in run]
        source['tags'] = tags

    def each(sources):
        for source in sources if isinstance(sources, list) else ():
            labelled(source)
    made = copy.deepcopy(raw)
    for section in made.get('sections', []) if isinstance(made.get('sections'), list) else ():
        for item in section.get('items', []) if isinstance(section, Mapping) and isinstance(section.get('items'), list) else ():
            for sentence in item.get('sentences', []) if isinstance(item, Mapping) and isinstance(item.get('sentences'), list) else ():
                if isinstance(sentence, Mapping):
                    each(sentence.get('sources'))
    tables_ = made.get('tables')
    for table in tables_.values() if isinstance(tables_, Mapping) else ():
        for row in table.get('rows', []) if isinstance(table, Mapping) and isinstance(table.get('rows'), list) else ():
            for cell in row.get('cells', []) if isinstance(row, Mapping) and isinstance(row.get('cells'), list) else ():
                if isinstance(cell, Mapping):
                    each(cell.get('sources'))
    for fact in made.get('facts', []) if isinstance(made.get('facts'), list) else ():
        if isinstance(fact, Mapping):
            each(fact.get('sources'))
    for entry in made.get('set_aside', []) if isinstance(made.get('set_aside'), list) else ():
        if isinstance(entry, Mapping):
            labelled(entry)
            each(entry.get('kept_as'))
    return made


def without_tags(raw) -> dict:
    """A copy of ``raw`` with every `tags` key taken off - what a writer without labels answers (lane B's B6j)."""
    def strip(value):
        if isinstance(value, dict):
            return {key: strip(item) for key, item in value.items() if key != 'tags'}
        if isinstance(value, list):
            return [strip(item) for item in value]
        return value
    return strip(raw)


def untagged(raw) -> bool:
    """Whether ``raw`` is a table answer with no tag anywhere - written before lane B's B6j labelled table requests."""
    return isinstance(raw, dict) and 'tables' in raw and '"tags"' not in json.dumps(raw)


def frozen(raw, template=None, others=None) -> dict:
    """An UNTAGGED table answer's stored form exactly as B6i's reader stored it (note-answer@2), frozen (lane B's B6j):
    read by today's reader with every source and set-aside entry given empty tags - nothing else differs between the two
    readings - and those tags then taken off and the stored form named note-answer@2. One reader, no copy of its rules;
    with ``template`` held to it as stored() holds every answer."""
    tagged = copy.deepcopy(raw)

    def tag(source):
        source['tags'] = []
    for key in ('sections',):
        for section in tagged.get(key, []):
            for item in section.get('items', []):
                for sentence in item.get('sentences', []):
                    for source in sentence.get('sources', []):
                        tag(source)
    for fact in tagged.get('facts', []):
        for source in fact.get('sources', []):
            tag(source)
    for entry in tagged.get('set_aside', []):
        tag(entry)
        for source in entry.get('kept_as', []):
            tag(source)
    for table in (tagged.get('tables') or {}).values():
        for row in table.get('rows', []):
            for cell in row.get('cells', []):
                for source in cell.get('sources', []):
                    tag(source)
    kwargs = {} if template is None else {'template': template, 'other_template_ids': list(others or [])}
    read = schema.read_answer(json.dumps(tagged), **kwargs)

    def untag(source):
        source.pop('tags', None)
    for section in read['sections']:
        for item in section['items']:
            for sentence in item['sentences']:
                for source in sentence['sources']:
                    untag(source)
    for fact in read['facts']:
        for source in fact['sources']:
            untag(source)
    for entry in read['set_aside']:
        untag(entry)
        for source in entry['kept_as']:
            untag(source)
    read['schema'] = schema.STORED_SCHEMA_TABLES
    return read


def stored(raw, template=None, others=None) -> dict:
    """``raw`` stored as the review reads a draft's answer: strictly, with ``template`` (table_template() by default)
    and the ids of the other templates it is told of (``others``; other_ids by default - lane N's route cases fake the
    library's list, tests/dictation_note_support.FakeLanes, and name its ids). An untagged table answer is stored frozen
    (frozen(): B6i's note-answer@2), a labelled one as the reader stores it (note-answer@3)."""
    template = table_template() if template is None else template
    others = other_ids(template) if others is None else list(others)
    if untagged(raw):
        return frozen(raw, template, others)
    return schema.read_answer(json.dumps(raw), template=template, other_template_ids=others)


class TableSession(note_support.Session):
    """Lane N's Session for a draft of ``template`` (a library record; table_template() by default): ``raw``
    (table_answer() by default) stored as stored() stores it, written from ``texts`` (TABLE_SEGMENTS by default), the
    other templates CATEGORY is offered beside it named by their print titles; every act validated as the route does."""

    def __init__(self, raw=None, texts=TABLE_SEGMENTS, *, template=None, typed=None, name=note_support.NAME,
                 username=note_support.USERNAME, practice=note_support.PRACTICE):
        self.template = table_template() if template is None else template
        self.texts = list(texts)
        self.answer = stored(table_answer() if raw is None else raw, self.template)
        self.typed = dict(note_support.ds.TYPED if typed is None else typed)
        self.name, self.username, self.practice = name, username, practice
        self.others = {other.id: other.print_title for other in library.other_templates(self.template, CATEGORY)}
        self.acts, self.edits, self.decisions = [], 0, 0


def review_dictation(membership, raw=None, texts=TABLE_SEGMENTS, *, template=None, typed=None, others=None):
    """(dictation, draft): a dictation of ``membership``'s doctor in review whose live draft is ``raw`` (table_answer() by
    default) of ``template`` (table_template() by default) stored as stored() stores it (``others`` the other templates'
    ids), written from ``texts`` - as tests/dictation_note_support.review_dictation makes one of a template written as a
    mapping."""
    import uuid

    from dictation import models as dm
    from tests import dictation_support as ds
    template = table_template() if template is None else template
    made = ds.dictation(membership, state=dm.Dictation.REVIEW, template_id=template.id,
                        template_version=template.version, typed=typed)
    dm.Dictation.objects.filter(pk=made.pk).update(template_sha256=template.sha256)
    made.refresh_from_db()
    confirmed = dm.TranscriptVersion.objects.create(
        dictation=made, kind=dm.TranscriptVersion.DOCTOR, text=' '.join(texts), sha256=ds.sha(' '.join(texts)),
        segments=[{'label': f'S{number}', 'text': text} for number, text in enumerate(texts, start=1)],
        created_by=membership.user)
    run = dm.DictationRun.objects.create(
        dictation=made, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC,
        state=dm.DictationRun.SUCCEEDED, sent=True, request_sha256=ds.sha(uuid.uuid4().hex),
        requested_by=membership.user, worst_case_units=134_000_000)
    answer = stored(table_answer() if raw is None else raw, template, others)
    draft = dm.NoteDraft.objects.create(dictation=made, run=run, transcript=confirmed, template_id=template.id,
                                        template_version=template.version, template_sha256=template.sha256,
                                        answer=answer, answer_sha256=schema.answer_sha256(answer))
    return made, draft


class RouteMixin:
    """For lane N's route cases (tests/dictation_note_support.make_route_case, its library faked by FakeLanes): the
    made-up @4 template in the case's library, and table(): a table dictation in review whose every open part his typed
    words answered through the note route - each list entry Leave it out, each gap and each question typed - so no
    fixed line is chosen and only the check of its rows stands before Sign."""

    def setUp(self):
        self.template = table_template()  # made from lane T's vein.duplex@2 before the case fakes the library
        super().setUp()
        self.lanes.templates[(self.template.id, self.template.version)] = self.template

    def table(self, raw=None):
        dictation, _draft = review_dictation(self.membership, raw, template=self.template,
                                             others=[note_support.COLONOSCOPY['id'], note_support.EGD['id']])
        for _ in range(30):
            payload = self.payload(dictation)
            entry = next((entry for entry in payload['not_in_note'] + payload['used_and_set_aside']
                          if any(choice['choice'] == 'leave_out' for choice in entry['choices'])), None)
            if entry is not None:
                self.act(dictation, {'op': 'decide', 'start': entry['start'], 'end': entry['end'], 'choice': 'leave_out'})
                continue
            item = next((item for item in payload['items'] if item['kind'] in ('gap', 'flag')), None)
            if item is None:
                return dictation
            choice = next(choice for choice in item['choices'] if choice['text'])
            self.act(dictation, dict(choice['op'], **{choice['text']: 'Typed words.'}))
        raise AssertionError('the answers do not end')

    def row_items(self, dictation):
        return [item for item in self.payload(dictation)['items'] if item['kind'] == 'row']


class AutomaticRowCheck:
    """The lead's D833 (B): (A)'s automatic row check - the anchored row rule, the row items and their reads, the check
    over each row, the labelling read and its grouping - is parked behind dictation.note.checks.AUTOMATIC_ROW_CHECK, off
    as it ships. A test class of (A) holds it with the gate on: set before the class's own set-up (setUpTestData and the
    live server's included) and put back after the class, whatever happens."""

    @classmethod
    def setUpClass(cls):
        gate = mock.patch.object(checks, 'AUTOMATIC_ROW_CHECK', True)
        gate.start()
        cls.addClassCleanup(gate.stop)
        super().setUpClass()
