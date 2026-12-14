"""The two narrow reads of the lead's D811 (3) - THE AI ONLY ADDS MARKS - on the made-up @4 table fixture
(tests/dictation_table_support.py) with Superficial veins' row 2 leaving 'no reflux.' out (a row item). Replay only:
every answer is built here and stored where lane T's replay writer reads it; nothing is sent anywhere; made-up words.

- CONTENT, folded into the check over each row (dictation.note.linecheck): each row item's left-out words listed by row,
  and one question asked of each - "Do the left-out words say anything about the patient that the printed row does
  not?" - answered yes, no or unsure (unsure counts as yes); a measurement, a yes or no, another segment's name,
  'occluded' and 'not seen' named as examples only. It REPLACES the clause D807 added to D803 (2)'s sentence; the rest
  of that sentence stays. A note without a row item is asked exactly what it was asked, less that clause.
- ROW STARTS, asked WITHOUT the note: "Where does the doctor start each new segment?" over the tables' dictated part;
  its quotes located by position, in order; made in D609's loop beside the check, once a draft (one more call a table
  note), and again only while it has not been read; a read that fails is recorded not read and said on the items.
"""
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation.note import checks, compose, linecheck
from tests import dictation_line_check as lc
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests.test_dictation_line_check_principles import asked_now
from tests.test_dictation_line_check_stage import LineCheckCase
from tests.dictation_table_support import AutomaticRowCheck  # D833 (B): (A) is tested with its gate on

ROW_2_PRINTS = 'Vein and segment: Mid thigh; Diameter: five millimeters'
STARTS = ['Great saphenous vein at the junction', 'Mid thigh', 'Perforator at the mid calf']


def left_out_answer():
    """The fixture's answer with row 2's Reflux cell left out: 'no reflux.' is said in row 2's part and printed nowhere."""
    raw = tables.table_answer()
    raw['tables']['superficial']['rows'][1]['cells'] = raw['tables']['superficial']['rows'][1]['cells'][:2]
    return raw


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# the sha256 of each new fixed text sent to Fable (measured by test_the_texts_are_pinned on the text as written, and
# pinned so that any change of a word is a change of this file too)
TEXT_PINS = {
    'ROWS_PARAGRAPH': '28ee2d668879e6aa199dc9e24f87af81363edeb55fa7cf7ee9aef3e0dc7a82c1',
    'PARTS_TITLE': 'bbf0572145de180338ba73b038a3346c672aec4cc2d125264cb2fcd05328a033',
    'PARTS_PARAGRAPH': 'e1f9a9bef06e286e82e44a5be47fd3320875ad127c225790c0c41ca5bd82979a',
    'PARTS_INSTRUCTION': 'dd2d6a93fe0775ad92f3b83505300fc7dbbc6780d71ecc4b40159b37cdd62397',
    'STARTS_SYSTEM': 'f5b180431e4fdf85fcc10dba4f607d0f2eb826603b4b8fa72da5a6b38ebc6b91',
    'STARTS_TITLE': '4162b90b69c76879fc2904dfd1a24e0be3ed2d5c8cdf05e03f4bdb915cf2a63d',
    'STARTS_INSTRUCTION': 'd22daf94449ef18f68c80a0876f80951a9f35ebb144ccc4cbded3cbe86eb685d',
}


class TheRowCheckAsksTheContentQuestionTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_d807s_clause_is_replaced_and_the_rest_of_d803s_sentence_kept(self):
        self.assertTrue(linecheck.ROWS_PARAGRAPH.endswith(
            "Look especially at a word at the start or end of a row that belongs to the neighbouring row (a 'no', a "
            "side, a unit), and at a row whose parts break the pattern the other rows follow."))
        self.assertNotIn('left out of it that hold a finding', linecheck.ROWS_PARAGRAPH)
        self.assertEqual(linecheck.ROWS_PARAGRAPH.count('Look especially'), 1)

    def test_the_question_names_its_examples_as_examples_only(self):
        paragraph = linecheck.PARTS_PARAGRAPH
        self.assertIn('Do the left-out words say anything about the patient that the printed row does not?', paragraph)
        self.assertIn('unsure counts as yes', paragraph)
        for example in ('a measurement', 'a yes or no', "another segment's name", '"occluded"', '"not seen"'):
            self.assertIn(example, paragraph)
        self.assertIn('examples only', paragraph)

    def test_a_note_with_a_row_item_lists_its_left_out_words_and_asks_the_question_once_each(self):
        session = tables.TableSession(left_out_answer())
        evaluation = session.evaluation()
        self.assertEqual([item['id'] for item in evaluation.open if item['kind'] == checks.LEFT_OUT], ['left_out:i4'])
        request, lines, rows, _context = asked_now(session)
        parts = linecheck.asked_parts(evaluation)
        self.assertEqual([(part['id'], part['row'], part['text'], part['words']) for part in parts],
                         [('left_out:i4', 'i4', ROW_2_PRINTS, 'no reflux.')])
        params = request.params
        self.assertEqual(params['system'], linecheck.SYSTEM + '\n\n' + linecheck.ROWS_PARAGRAPH + '\n\n'
                         + linecheck.PARTS_PARAGRAPH)
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'text', 'document', 'document', 'text'])
        self.assertEqual(content[1]['text'], linecheck.PARTS_TITLE + '\nP1 | R2 | no reflux.')
        self.assertEqual(content[4]['text'], linecheck.PARTS_INSTRUCTION)
        schema_ = params['output_config']['format']['schema']
        self.assertEqual((schema_['required'], set(schema_['properties'])), (['rows', 'parts'], {'rows', 'parts'}))
        entry = schema_['properties']['parts']['items']
        self.assertEqual((entry['required'], entry['additionalProperties']), (['id', 'says'], False))
        self.assertEqual(entry['properties'], {'id': {'type': 'string', 'enum': ['P1']},
                                               'says': {'type': 'string', 'enum': ['yes', 'no', 'unsure']}})

    def test_a_note_without_a_row_item_asks_no_question_and_lists_no_left_out_words(self):
        session = tables.TableSession()
        self.assertEqual(linecheck.asked_parts(session.evaluation()), [])
        request, _lines, _rows, _context = asked_now(session)
        self.assertEqual(request.params['system'], linecheck.SYSTEM + '\n\n' + linecheck.ROWS_PARAGRAPH)
        self.assertNotIn('parts', request.params['output_config']['format']['schema']['properties'])
        self.assertNotIn(linecheck.PARTS_TITLE, json.dumps(request.params))

    def test_the_answer_is_read_strictly_and_unsure_counts_as_yes(self):
        session = tables.TableSession(left_out_answer())
        evaluation = session.evaluation()
        _request, lines, rows, _context = asked_now(session)
        parts = linecheck.asked_parts(evaluation)
        base = {'rows': [{'id': f'R{at}', 'wrong': False, 'quote': ''} for at in range(1, len(rows) + 1)]}
        segments = ns.segs(*session.texts)
        for says in ('yes', 'no', 'unsure'):
            _l, _r, read = linecheck.read_full(json.dumps(dict(base, parts=[{'id': 'P1', 'says': says}])), lines, rows,
                                               parts, segments, evaluation)
            self.assertEqual(read, [{'id': 'left_out:i4', 'text': ROW_2_PRINTS, 'left_out': [37, 38], 'answer': says}])
        for bad in ([], [{'id': 'P1', 'says': 'maybe'}], [{'id': 'P2', 'says': 'no'}],
                    [{'id': 'P1', 'says': 'no'}, {'id': 'P1', 'says': 'no'}], [{'id': 'P1', 'says': 'no', 'quote': ''}]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    linecheck.read_full(json.dumps(dict(base, parts=bad)), lines, rows, parts, segments, evaluation)
        with self.assertRaises(ValueError):  # parts asked: an answer without them is no answer
            linecheck.read_full(json.dumps(base), lines, rows, parts, segments, evaluation)


class TheRowStartReadTests(AutomaticRowCheck, SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def request(self, session):
        template = session.template
        return linecheck.build_starts(f'{template.id}@{template.version}', template.sha256, session.evaluation())

    def test_the_request_holds_the_tables_dictated_part_and_never_the_note(self):
        session = tables.TableSession(left_out_answer())
        request = self.request(session)
        params = request.params
        self.assertEqual(set(params), {'model', 'max_tokens', 'system', 'messages', 'output_config'})
        self.assertEqual((params['model'], params['max_tokens'], params['system']),
                         (linecheck.note_request.NOTE_MODEL, linecheck.STARTS_MAX_TOKENS, linecheck.STARTS_SYSTEM))
        content = params['messages'][0]['content']
        self.assertEqual([part['type'] for part in content], ['text', 'document', 'text'])
        self.assertEqual(content[0]['text'], linecheck.STARTS_TITLE + '\nVein and segment\nPerforator and site')
        self.assertEqual(content[1]['title'], 'Dictation')
        self.assertEqual(content[1]['source']['data'], '\n'.join([
            'S3 | Great saphenous vein at the junction six millimeters with reflux of two seconds.',
            'S4 | Mid thigh five millimeters no reflux.', 'S5 | The small saphenous vein is not dilated.',
            'S6 | Perforator at the mid calf three millimeters with reflux.']))
        self.assertEqual(content[2]['text'], 'Where does the doctor start each new segment?')
        self.assertEqual(linecheck.STARTS_INSTRUCTION, 'Where does the doctor start each new segment?')
        self.assertEqual(params['output_config']['format']['schema'], {
            'type': 'object', 'additionalProperties': False, 'required': ['starts'],
            'properties': {'starts': {'type': 'array', 'items': {'type': 'string'}}}})
        sent = json.dumps(params)
        for never in ('Note', 'Vein and segment: Mid thigh', 'ZZPATIENTZZ', 'Venous duplex of the right leg', 'Um,',
                      'Reflux in the great saphenous vein.'):
            with self.subTest(never=never):
                self.assertNotIn(never, sent.replace('"Dictation"', ''))
        self.assertEqual(request.sha256, hashlib.sha256(linecheck.note_request.canonical(params)).hexdigest())

    def test_its_quotes_are_located_by_position_in_order(self):
        session = tables.TableSession(left_out_answer())
        evaluation = session.evaluation()
        starts = linecheck.read_starts(json.dumps({'starts': STARTS + ['no reflux']}), evaluation)
        self.assertEqual(starts, [20, 33, 37, 46])
        # a name said again is located after the start before it
        again = linecheck.read_starts(json.dumps({'starts': ['Great saphenous vein', 'reflux', 'reflux']}), evaluation)
        self.assertEqual(again, [20, 29, 38])
        # a quote's words said EARLIER too, not quoted: the copy after the start before it (B5's mutation batch: m3f2,
        # the cursor never moved, survived without it - row 1's 'reflux' is no start of S4)
        self.assertEqual(linecheck.read_starts(json.dumps({'starts': ['Mid thigh', 'reflux']}), evaluation), [33, 38])
        with self.assertRaises(ValueError):  # R5-READS-1 (lane B's B6b): an answer naming no start is no read
            linecheck.read_starts(json.dumps({'starts': []}), evaluation)
        # a name inside the name said before it (D811's femoral / common femoral): the next start is looked for after
        # the words quoted before it, never inside them - 'saphenous vein' is S5's, not the one inside S3's quote
        contained = linecheck.read_starts(json.dumps({'starts': ['Great saphenous vein', 'saphenous vein']}), evaluation)
        self.assertEqual(contained, [20, 41])
        with self.assertRaises(ValueError):  # a quote found only inside another quote's words: no start of its own
            linecheck.read_starts(json.dumps({'starts': ['Mid thigh five', 'thigh five']}), evaluation)

    def test_a_quote_not_found_or_an_answer_of_another_shape_is_a_failed_read(self):
        evaluation = tables.TableSession(left_out_answer()).evaluation()
        for bad in ({'starts': ['the patient was standing']}, {'starts': 'Mid thigh'}, {'starts': [1]}, {},
                    {'starts': [], 'more': 1}, ['Mid thigh'], {'starts': ['']},
                    {'starts': ['Venous duplex']}):  # S1 is outside the tables' part
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    linecheck.read_starts(json.dumps(bad), evaluation)
        with self.assertRaises(ValueError):
            linecheck.read_starts('not json', evaluation)

    def test_the_texts_are_pinned(self):
        measured = {name: sha(getattr(linecheck, name)) for name in TEXT_PINS}
        print('\nTEXT_PINS measured:', json.dumps(measured, indent=1))
        self.assertEqual(measured, TEXT_PINS)


def stored(dictation, *, parts=None, starts=None, directory=None):
    """The answers to the check the loop sends now (every line and row agrees; each row item answered as ``parts`` says,
    'no' by default) and, when ``starts`` is given, to the row-start read - stored for the replay writer."""
    folder = Path(directory or settings.NOTE_REPLAY_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    request, lines, rows, _ = lc.request_now(dictation)
    loaded = compose.load(dictation)
    asked_parts = linecheck.asked_parts(loaded.evaluation)
    answer = lc.answer_for(lines, {}, rows)
    if asked_parts:
        answer['parts'] = [{'id': f'P{at}', 'says': (parts or {}).get(part['id'], 'no')}
                           for at, part in enumerate(asked_parts, 1)]
    (folder / f'{request.sha256}.json').write_text(json.dumps(lc.message(answer)), encoding='utf-8')
    if starts is not None:
        draft = loaded.draft
        read = linecheck.build_starts(f'{draft.template_id}@{draft.template_version}', draft.template_sha256,
                                      loaded.evaluation)
        (folder / f'{read.sha256}.json').write_text(json.dumps(lc.message({'starts': starts})), encoding='utf-8')


class TheReadsInTheLoopTests(AutomaticRowCheck, tables.RouteMixin, LineCheckCase):
    """Through lane N's route and lane W's loop: a table note with a row item is checked before Sign, and beside its
    check the row-start read is made once - one more call a table note - its answer recorded with the check's."""

    def check(self, dictation, **answers):
        self.asked(dictation)
        stored(dictation, **answers)
        return lc.run_queued(dictation, store=False)

    def latest(self, dictation):
        return dm.NoteEdit.objects.filter(draft__dictation=dictation, op__op=checks.LINE_CHECK).order_by('-id').first().op

    def left_out(self, dictation):
        return [item for item in self.payload(dictation)['items'] if item['kind'] == checks.LEFT_OUT]

    def test_a_table_note_with_a_row_item_is_read_once_per_draft_beside_its_check(self):
        dictation = self.table(left_out_answer())
        self.assertEqual([item['id'] for item in self.left_out(dictation)], ['left_out:i4'])
        self.assertEqual(self.check(dictation, starts=STARTS + ['no reflux']), dm.DictationJob.SUCCEEDED)
        op = self.latest(dictation)
        self.assertEqual(op['starts'], {'state': 'read', 'kind': '', 'positions': [20, 33, 37, 46]})
        self.assertEqual(op['parts'], [{'id': 'left_out:i4', 'text': ROW_2_PRINTS, 'left_out': [37, 38],
                                        'answer': 'no'}])
        runs = list(dm.DictationRun.objects.filter(dictation=dictation).order_by('created_at')
                    .values_list('purpose', 'adapter_version', 'state'))
        self.assertEqual([run for run in runs if run[0] == dm.DictationRun.CHECK_LINES], [
            (dm.DictationRun.CHECK_LINES, linecheck.REQUEST_VERSION, dm.DictationRun.SUCCEEDED),
            (dm.DictationRun.CHECK_LINES, linecheck.STARTS_VERSION, dm.DictationRun.SUCCEEDED)])
        (item,) = self.left_out(dictation)
        self.assertIn(checks.LEFT_OUT_WORDS['start'], item['detail'])
        # the row edited: the check is asked again - and the read, made, is not sent again
        cell = next(line for line in self.payload(dictation)['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        self.act(dictation, {'op': 'edit', 'sentence': cell['cells'][1]['sentences'][0]['id'], 'text': 'six millimeters'})
        self.assertEqual(self.payload(dictation)['line_check']['state'], 'needed')
        self.assertEqual(self.check(dictation), dm.DictationJob.SUCCEEDED)
        self.assertNotIn('starts', self.latest(dictation))
        self.assertEqual(dm.DictationRun.objects.filter(dictation=dictation, adapter_version=linecheck.STARTS_VERSION)
                         .count(), 1)
        (item,) = self.left_out(dictation)
        self.assertIn(checks.LEFT_OUT_WORDS['start'], item['detail'], 'the read made stands for the draft')

    def test_a_failed_read_is_recorded_not_read_said_on_the_item_and_made_again_at_the_next_check(self):
        dictation = self.table(left_out_answer())
        self.assertEqual(self.check(dictation), dm.DictationJob.SUCCEEDED, 'no answer stored for the read: not sent')
        self.assertEqual(self.latest(dictation)['starts']['state'], 'not_read')
        (item,) = self.left_out(dictation)
        self.assertIn(checks.LEFT_OUT_WORDS['starts_unread'], item['detail'])
        self.assertNotIn(checks.LEFT_OUT_WORDS['start'], item['detail'])
        cell = next(line for line in self.payload(dictation)['lines'] if line['kind'] == 'row' and line['item'] == 'i4')
        self.act(dictation, {'op': 'edit', 'sentence': cell['cells'][1]['sentences'][0]['id'], 'text': 'six millimeters'})
        self.assertEqual(self.check(dictation, starts=STARTS), dm.DictationJob.SUCCEEDED)
        self.assertEqual(self.latest(dictation)['starts']['state'], 'read')
        (item,) = self.left_out(dictation)
        self.assertNotIn(checks.LEFT_OUT_WORDS['starts_unread'], item['detail'])

    def test_the_content_answer_marks_the_row_item_through_the_loop(self):
        dictation = self.table(left_out_answer())
        self.assertEqual(self.check(dictation, parts={'left_out:i4': 'unsure'}, starts=STARTS), dm.DictationJob.SUCCEEDED)
        (item,) = self.left_out(dictation)
        self.assertIn(checks.LEFT_OUT_WORDS['content_row'], item['detail'])
        payload = self.payload(dictation)
        self.assertEqual(self.refusal(self.post(dictation, 'sign', {'shown_sha256': payload['shown_sha256']})), 'open')

    def test_a_table_note_without_a_row_item_makes_no_read(self):
        dictation = self.table()
        self.assertEqual(self.check(dictation, starts=STARTS), dm.DictationJob.SUCCEEDED)
        self.assertNotIn('starts', self.latest(dictation))
        self.assertFalse(dm.DictationRun.objects.filter(adapter_version=linecheck.STARTS_VERSION).exists())
