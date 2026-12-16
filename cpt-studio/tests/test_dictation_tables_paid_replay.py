"""THE PAID WRITER TEST'S 20 REAL ANSWERS, REPLAYED FREE (lane B's B6c: the lead's D833 (B-1) and (B-6), on D832's
answers). tests/dictation_paid_lab_answers.json holds, for each of the paid lab's 20 made-up vein duplex dictations
(paid-lab/pairs: generated from known tables, made-up words only), the writer's answer text exactly as its final
message held it (no thinking, no signature, no id) - the text-form answer where the first came back EMPTY and the stage
wrote it again (D700, D734), with that empty first answer - and the sha256 of each request the lab sent, the lab's own
request file's canonical sha256, equal to its ledger's request_sha256 of the real send (built from 0ead2e3df).

B-1: the writer's request is the one the paid test measured - each dictation's note written by lane T's own
write_note, the real answers returned in turn: its first send's request sha256 is the paid one, its text form's where
the paid one was sent, and nothing else is sent (no labelling read); the draft stored is the answer the lab read.

B-6: the claim the code keeps, pinned on real writer output - each answer read as the stage reads it and checked as
compose.load checks it (no act, the vein practice's other templates): every dictated word printed, set aside by the
writer with its reason, or asked exactly once (N17); nothing printed that was not dictated (every printed word a located
word of its sentence's or cell's own sources); each table cell printing exactly the words its sources cite (the
writer's table, as the paid test scored it); no row marked, asked about or said checked or not checked; and the
questions asked, counted. Nothing is sent anywhere.

MOVED by lane B's B6j (the lead's D885 (1)), deliberately. A table template's request is now LABELLED word by word, and
the reader refuses an untagged table answer. So: (1) the 20 recorded requests' sha256 stay pinned as WHAT WAS PAID
(PAID: the lab's own request files, equal to its ledger's real sends) and are no longer rebuilt - this head builds
another; (2) the labelled request this head builds for each of the 26 paid table documents - these 20 and the Dictation
test's six end-to-end table documents (the fixture's e2e_table_documents) - is pinned as BUILT, NOT YET SENT
(BUILT_NOT_SENT), and lane T's own write_note sends exactly it, the recorded answer labelled as a labelled writer would
give it (tests/dictation_table_support.tag) stored as note-answer@3; (3) B-6 evaluates the 20 recorded answers as their
FROZEN note-answer@2 stored forms (tests/dictation_table_support.frozen: what B6i's reader stored, byte for byte), which
the checks still read as they always did.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from django.test import SimpleTestCase

from dictation import library
from dictation import models as dm
from dictation import views
from dictation.note import checks
from dictation.note import labels as note_labels
from dictation.note import request as note_request
from dictation.note import schema
from studio.fable import client as fable_client
from studio.fable.document import canonical_text
from tests import dictation_table_support as tables
from tests.test_dictation_empty_retry import FakeWriter, TableAnswerCase
from tests.test_dictation_stage import message

FIXTURE = json.loads(Path(__file__).with_name('dictation_paid_lab_answers.json').read_text(encoding='utf-8'))
DOCUMENTS = FIXTURE['documents']
TEMPLATE = ('vein.duplex', 3)
SPECIALTY = 'vascular-surgery-vein'
ROW_MARK_KINDS = {checks.STRETCH, checks.LEFT_OUT, checks.QUESTION, checks.RUN, 'row'}
# per document: (words dictated, printed, set aside by the writer, left out unplaced, questions asked about words) -
# measured on this branch's head with the gate off; the questions are the list's must-act entries, each one run asked
# once (every one a set-aside entry of the writer's: the writer left no other word out of these 20 notes)
COUNTS = {
    'p01-short': (103, 103, 0, 0, 0), 'p01-realistic': (307, 307, 0, 0, 0),
    'p02-short': (59, 59, 0, 0, 0), 'p02-realistic': (160, 160, 0, 0, 0),
    'p03-short': (75, 75, 0, 0, 0), 'p03-realistic': (213, 213, 0, 0, 0),
    'p04-short': (63, 63, 0, 0, 0), 'p04-realistic': (168, 168, 0, 0, 0),
    'p05-short': (62, 57, 5, 0, 2), 'p05-realistic': (177, 155, 22, 0, 5),
    'p06-short': (79, 79, 0, 0, 0), 'p06-realistic': (208, 208, 0, 0, 0),
    'p07-short': (67, 67, 0, 0, 0), 'p07-realistic': (165, 165, 0, 0, 0),
    # lane B's B6j (the lead's D885 (2)): p08's and p09's cell sources said more than once in their segment print
    # nothing and their set-asides said more than once claim nothing - those words listed where they were said
    'p08-short': (70, 64, 2, 4, 4), 'p08-realistic': (210, 184, 4, 22, 11),
    'p09-short': (43, 37, 3, 3, 2), 'p09-realistic': (153, 139, 2, 12, 5),
    'p10-short': (57, 57, 0, 0, 0), 'p10-realistic': (175, 169, 6, 0, 4),
}
# the sentence marks release 4.2 holds for every sentence, a cell included (N2 not found, N6 used twice, N15 joined),
# raised on these answers: one - p10-short's vein cell prints 'Small saphenous' and 'on the right', the diameter's
# 'four millimeters' between them (the writer's layout of a side-by-side statement, D832 pair 10): a cell joined from
# two places, his to Edit or Delete; no row mark; and since lane B's B6j (the lead's D885 (2)) each cell of p08's
# and p09's whose words are said more than once in the segment it names, NOT PINNED (N2: asked, its place named)
SENTENCE_MARKS = {'p10-short': ['joined'], 'p08-short': ['not_found'] * 2, 'p08-realistic': ['not_found'] * 8,
                  'p09-short': ['not_found'] * 2, 'p09-realistic': ['not_found'] * 8}
# the lead's D885 brief, step 5's acceptance on these 20 (fable-check-d884/critic-synth/out/occ20.out, its 20 paid lines):
# the cell sources NOT PINNED, the section sentences' sources unlocated by repetition, the set-aside entries said more
# than once - each (affected, all)
OCC20 = {'cell': (20, 475), 'sentence': (0, 126), 'set_aside': (4, 21)}
# lane B's B6j: each of the 20 documents' (first send's, text form's) request sha256 AS PAID - the lab's request file's
# canonical sha256, equal to its ledger's request_sha256 of the real send (built from 0ead2e3df) - never rebuilt;
# and each of the 26 paid table documents' LABELLED request this head builds (first send's, text form's where the lab sent
# one), BUILT, NOT YET SENT: the lead's paid validation sends them (D885 (9))
PAID = {
    'p01-realistic': ('76f5f66eb49f8153cc935d71e267707d02f51d496a2686c581f1f4b6a363858d',
                     None),
    'p01-short': ('d47746a000d6f20604021303236625da82ee1b6ec6985af2616e9e000c6583f2',
                 '1ef1313f50cbd6764c0083bba31f3c67a2c08d8ce1197c1bf7c27c89b6ac6052'),
    'p02-realistic': ('c902ae577bc142073eec608b9ce5542a0dc469e2abeb16cceed549cb2da1022e',
                     None),
    'p02-short': ('823b8333b33f24b9d4fb4bc4eaadd95bdb3d5809943d3b2a10cd5950d8bc81f6',
                 '1600387fcbb69e4e7b94a0dad34b88b1be3f55e7ea4f96ea7610556122921f47'),
    'p03-realistic': ('b8aa6fc43fc306d18d4dc34bad92d6558a3c5ed74a07830956dcefce12158950',
                     None),
    'p03-short': ('200a02bbb34d2c351517b00626e936095fbd57fbe92c57822c47fafbd4a9f111',
                 None),
    'p04-realistic': ('ddbc9659df1bbd047861075c154b38692103c9a9be319d260f447113f9ad41f4',
                     None),
    'p04-short': ('5fd9069bcca3a760e55c216cbe2f683121cc7b9ff25465330b5a4cd55b91ec27',
                 None),
    'p05-realistic': ('57fc3bf85ba2859556b705de145e0090a1a9b60644e8a4848f616561314d773b',
                     None),
    'p05-short': ('1b2eccb0ae9bc5d41d7fa442d9b0fabf213ee4ccd9fca18e3cfbacdd701e1eac',
                 None),
    'p06-realistic': ('53dfa241053d499093db06ce2368f57791df057630a308d9b27f9988ca13bc17',
                     None),
    'p06-short': ('88abe4eb0a6ed1115fa737c54aa0b7938642ce84004fcef18868ce369b140199',
                 None),
    'p07-realistic': ('c232fb4c4a91c5a1e255afe0359c0070089e42092e8b28c55ace7a4a8195016b',
                     None),
    'p07-short': ('0e527f5a4dfaf2b29d6ea0914f099f45f85918d58c6f6b4534abd7e4ed0d6ddf',
                 None),
    'p08-realistic': ('9aa954c691133dd1ede2c360496abb977be0f02792756f4eceb14c56d682f9bc',
                     None),
    'p08-short': ('8bf84d6759eb7b8a3840946a6a2a7f64a62fade5a7228bdcaf18c92d2d60a0f8',
                 None),
    'p09-realistic': ('6c2863f930dcbe9a67b9f42f4a44df7f7ec46a4893edd99f0f817e8b3414c0a7',
                     None),
    'p09-short': ('df7e48024e45e60f50baebc9ab67b50a445af3e53e8fa67f8ce5a5b711443940',
                 None),
    'p10-realistic': ('974dab3d5bd4b013faf0ec76f0a9c637b7f2a9b24bb71dd81fdeefee9d9c7486',
                     None),
    'p10-short': ('1482edd7c4ad05b0d29fcfd66b06aab7dc3016310a502d4c6c5b31cefc37351d',
                 None),
}

# MOVED by release 4.5 (the lead's D958), deliberately: all 26 - the table template's request now carries MARK_RULES
# after LABEL_RULES in its own text and a required `value` {first, last} on every cell and `opener` on every row in its
# answer schema (tests/test_dictation_note_request.py's TABLE_REQUEST_PINS moved with them); nothing else, and still
# none of them is what was paid
BUILT_NOT_SENT = {
    'gv03-realistic': ('b520118ec2a5c756e11149b10866c633424e748d05b74f746715772c5cb45dc1',
                      None),
    'gv03-realistic-spoken': ('f45cb5b4cebbd5ced333cc27d1fc4a5060459c1b701f3214e6ca61bbcf43ae45',
                             None),
    'gv03-short': ('9df45739a2fb21dc1ab94d41c1d4bf63ad735287b98aef139d61b4638c33e8d8',
                  None),
    'gv03-short-spoken': ('25247d1af06e5289b80d0750239fd14c33501e4b705f78b32adfb37089965acd',
                         None),
    'gv09-realistic': ('36bc7413bad857e6952f6e67225c5e843b579c06976e5d6d90376bee48c94b3f',
                      None),
    'gv09-short': ('731eda4aec63836cf5421760e173ec7af5aaa997340c4609ac894422bb65cf94',
                  None),
    'p01-realistic': ('06b9eff4354a5bd4af24236bf04b543a78d50e077628d9646549f2abbff7c205',
                     None),
    'p01-short': ('8a30aeee556cb677f253afeef5934330f841cb98727f3678491fb83a96051340',
                 '1b1df9eef40ee1e7b219b731e795fa0603f15b24dd81a6860dfed4fdaa395eee'),
    'p02-realistic': ('af80d78f44f481a3b76717f09bf938329b552dd22e5de9753b2e1524e3764e1c',
                     None),
    'p02-short': ('45755efa42a671637c9af4b651585a5c84df9634d1652b510f808ed4b20d5f7c',
                 '4479ad93fcbf0175c949a17ecdc202199947bdaa0667754a1df31f733448affa'),
    'p03-realistic': ('b406a59256f4488dc661b2191d0ddc48d3de4a06de1fde0e7347cf7a0d27d079',
                     None),
    'p03-short': ('5fa455b6fd0e2431d3c6e661a543f50ca41f4c726dfec70b7b1b3d9357637ca9',
                 None),
    'p04-realistic': ('ac2ba84781feeb5344bea157ea147354bd58eb3c991ca72a667de7a614324236',
                     None),
    'p04-short': ('e7fd82c50881f53898d2c871caad220bd924c05cccefad8502349af5377831d8',
                 None),
    'p05-realistic': ('1ac3ab6e36777c148fdc433c8d7dd5e0f3a9a26509fa70682212bc2eca1121d2',
                     None),
    'p05-short': ('9abbbd59c23eb620162ffc5fb922b6e02d2e9b05eda75f9ec453c156c4411d9e',
                 None),
    'p06-realistic': ('288c0a63c21f3c4ae75af9144d0f97e7db1867d779344d88f17503ce154537b4',
                     None),
    'p06-short': ('eeb7eee5a336fa096a2cf7b3a77345d70959faea13371c4c9610833a5560b5ac',
                 None),
    'p07-realistic': ('7117c62e8f29aab815cb2df2f6c29d4c13b17516fa6b28c2a620a11bfe60785b',
                     None),
    'p07-short': ('31b4210e99a0f985a5934da1cb4fe37641eddec680d19730a53e31e08b92476c',
                 None),
    'p08-realistic': ('382b596a96f45d23f6c773ecea8c659a17b425469a95b9a3939eb7920990f621',
                     None),
    'p08-short': ('ff19ef0368a92546c070fab1a3f97c3be9847c7468312ba27ba8a3af9d4e6346',
                 None),
    'p09-realistic': ('1221bcaaf6c959e77094818b2ff965c97d46ec5b85ab9016d3f78e59ef22ee61',
                     None),
    'p09-short': ('e38cb9b1ad7bbdb1bc64c7b4d1e4ad306b65e3b6aa27a86225f4a74770a4226c',
                 None),
    'p10-realistic': ('ddc61193147a7ff19f2d1040d8f37b6d89cd9e0e33b0a104c139a60597e4bb34',
                     None),
    'p10-short': ('468ebabeffc4b0430b1b238acd66fbd5b526f2e4e1ee3150fe92c45cd1538635',
                 None),
}


def segments_of(text):
    """The confirm route's stored segments for ``text`` (dictation.views: canonical_text, then the doctor transcript's
    segments@1 cut), as the lab cut them."""
    return views.doctor_transcript(canonical_text(text), SimpleNamespace(words=[]))['segments']


def stored_answer(document, template, others):
    """The answer as B6i's stage stored it, FROZEN (lane B's B6j: the writer answered these untagged, before the
    labelled request; tests/dictation_table_support.frozen - note-answer@2, byte for byte what B6i's reader stored): a
    first answer read as it comes; a text-form answer with its one fence stripped and held to the template and the
    request's other templates (D734)."""
    if document['form'] == 'text':
        raw = json.loads(note_request.text_form_answer(document['answer_text']))
        tables.frozen(raw, template, [other.id for other in others])
        return tables.frozen(raw)
    return tables.frozen(json.loads(document['answer_text']))


class Fresh(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = library.load(*TEMPLATE)
        self.others = library.other_templates(self.template, [SPECIALTY])
        self.titles = {other.id: other.print_title or other.title for other in self.others}

    def evaluation(self, document):
        segments = segments_of(document['text'])
        return checks.evaluate(self.template, stored_answer(document, self.template, self.others), segments, acts=(),
                               typed={}, name_to_print='', username='', other_templates=self.titles, practice_name='')


class TheFixtureTests(Fresh):
    def test_it_holds_the_20_documents_the_paid_test_sent_each_once(self):
        self.assertEqual(len(DOCUMENTS), 20)
        self.assertEqual(sorted(document['doc'] for document in DOCUMENTS), sorted(COUNTS))
        self.assertEqual(sorted(document['doc'] for document in DOCUMENTS if document['form'] == 'text'),
                         ['p01-short', 'p02-short'], "the two whose first answer came back EMPTY (D832)")
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                self.assertRegex(document['request_sha256'], r'^[0-9a-f]{64}$')
                self.assertEqual('text_form_request_sha256' in document, document['form'] == 'text')


class EveryWordIsPrintedOrAskedOnceTests(Fresh):
    """B-6: the claim the code keeps, on real writer output."""

    def test_every_dictated_word_is_printed_set_aside_or_asked_exactly_once(self):
        totals = [0, 0, 0, 0, 0]
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                evaluation = self.evaluation(document)
                self.assertTrue(evaluation.readable, evaluation.reason)
                listed = {}
                for entry in evaluation.list_entries:
                    for position in entry['positions']:
                        listed[position] = listed.get(position, 0) + 1
                words = len(evaluation.transcript.words)
                for position in range(words):
                    self.assertEqual((position in evaluation.printed) + listed.get(position, 0), 1, position)
                set_aside = [entry for entry in evaluation.entries if entry.kind == checks.SET_ASIDE and entry.listed]
                unplaced = [entry for entry in evaluation.entries if entry.kind == checks.UNPLACED and entry.listed]
                for entry in set_aside:
                    self.assertIn(entry.reason, checks.REASON_LABELS, 'set aside with its reason')
                asked = [item for item in evaluation.open if item['kind'] == 'entry']
                self.assertEqual(len(asked), len(set_aside) + len(unplaced), 'each one run, asked once')
                measured = (words, len(evaluation.printed), sum(len(e.listed) for e in set_aside),
                            sum(len(e.listed) for e in unplaced), len(asked))
                self.assertEqual(measured, COUNTS[document['doc']])
                totals = [a + b for a, b in zip(totals, measured)]
        self.assertEqual(totals, [2614, 2529, 44, 41, 33])  # B6j: was [2614, 2566, 48, 0, 21]

    def test_nothing_is_printed_that_was_not_dictated(self):
        for document in DOCUMENTS:
            evaluation = self.evaluation(document)
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences:
                        with self.subTest(doc=document['doc'], sentence=sentence.id):
                            self.assertEqual(sentence.kind, checks.DICTATED, 'no act: nothing typed')
                            located = set()
                            for source in sentence.raw_sources:
                                for run in checks.occurrences(evaluation.transcript, source):
                                    located.update(run)
                            self.assertLessEqual(sentence.positions, located)

    def test_each_cell_prints_exactly_the_words_its_sources_cite(self):
        cells = not_pinned = 0
        for document in DOCUMENTS:
            evaluation = self.evaluation(document)
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences if item.row else ():
                        cells += 1
                        with self.subTest(doc=document['doc'], cell=sentence.id):
                            # lane B's B6j (the lead's D885 (2)): each source its only copy in the segment it names, or
                            # NOT PINNED - said more than once there, it prints nothing
                            located = [checks.occurrences(evaluation.transcript, source) for source in sentence.raw_sources]
                            for found, run in zip(located, sentence.sources):
                                self.assertEqual(run, found[0] if len(found) == 1 else None)
                                not_pinned += run is None
                            runs = [run for run in sentence.sources if run is not None]
                            self.assertEqual(set().union(*runs), sentence.positions, 'every cited word, no other')
        self.assertEqual((cells, not_pinned), (448, 20))

    def test_the_coded_copy_rules_are_out_occ20s_figures_for_these_20(self):
        """Lane B's B6j (the lead's D885 (2), its brief's step 5 acceptance - it replaces test_dictation_tables_copies'
        ThePaidAnswersDoNotChangeTests, which pinned B6e's copy by surface on these answers): a cell's source said more
        than once in the segment it names is NOT PINNED and asked, its N2 item naming its place; no section sentence of
        these answers cites words said more than once; a set-aside said more than once claims nothing. The figures are the
        critic's own count of these answers' citations (occ20.out), reproduced by the code that reads them."""
        tally = {key: [0, 0] for key in OCC20}
        self.assertIn('not_pinned', checks.SENTENCE_MARKS)
        words = checks.SENTENCE_MARKS['not_pinned'].split('{place}', 1)[1]
        for document in DOCUMENTS:
            evaluation = self.evaluation(document)
            asked = {item['sentence']: item['label'] for item in evaluation.review()['items'] if item['kind'] == 'not_found'}
            for key in evaluation.template.section_keys:
                for item in evaluation.sections[key]:
                    for sentence in item.sentences:
                        kind = 'cell' if item.row else 'sentence'
                        for source, run in zip(sentence.raw_sources, sentence.sources):
                            tally[kind][1] += 1
                            if len(checks.occurrences(evaluation.transcript, source)) > 1:
                                self.assertIsNone(run, (document['doc'], sentence.id))
                                self.assertTrue(asked[sentence.id].endswith(words), asked[sentence.id])
                                tally[kind][0] += 1
            for entry in evaluation.answer['set_aside']:
                tally['set_aside'][1] += 1
                if len(checks.occurrences(evaluation.transcript, entry)) > 1:
                    tally['set_aside'][0] += 1
                    self.assertFalse([each for each in evaluation.entries if each.writer_id == entry['id']])
        self.assertEqual({key: tuple(value) for key, value in tally.items()}, OCC20)

    def test_no_row_is_marked_asked_about_or_said_checked(self):
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                evaluation = self.evaluation(document)
                review = evaluation.review()
                self.assertTrue(evaluation.by_eye)
                self.assertEqual([item['kind'] for item in evaluation.open if item['kind'] in ROW_MARK_KINDS], [])
                self.assertFalse(any(item.get('marks') for item in evaluation.open))
                self.assertEqual({section['starts_unread'] for section in review['sections']
                                  if section['shape'] == 'table'}, {''})
                self.assertEqual({entry['within'] for entry in review['not_in_note']} - {''}, set())
                marks = sorted(item['kind'] for item in evaluation.open
                               if item['kind'] in ('not_found', 'used_twice', 'joined'))
                self.assertEqual(marks, SENTENCE_MARKS.get(document['doc'], []))


class TheRecordedRequestsArePinnedAsPaidTests(SimpleTestCase):
    """Lane B's B6j: the 20 requests the paid writer test sent are pinned as what was paid - the fixture's recorded
    sha256 of each first send and text form - and never rebuilt here: this head labels a table template's request."""

    def test_the_20_recorded_request_shas_are_the_ones_paid(self):
        self.assertEqual({document['doc']: (document['request_sha256'], document.get('text_form_request_sha256'))
                          for document in DOCUMENTS}, PAID)


class TheLabelledRequestsAreBuiltNotYetSentTests(TableAnswerCase):
    """Lane B's B6j: the labelled request this head builds for each of the 26 paid table documents, pinned as built and
    not yet sent; and lane T's own write_note sends exactly it - nothing else (no labelling read) - and stores the
    recorded answer, labelled as a labelled writer would give it, as note-answer@3."""

    def outcome(self, text):
        return fable_client.message_outcome(message(text), sent=True)

    def test_each_paid_table_documents_labelled_request_is_built_and_not_yet_sent(self):
        others = library.other_templates(self.template, [SPECIALTY])
        answer_schema = schema.answer_schema(self.template, tuple(other.id for other in others))
        built = {}
        for document in DOCUMENTS:
            request = note_request.build(self.template, others, segments_of(document['text']), answer_schema)
            built[document['doc']] = (request.sha256,
                                      note_request.text_form(request).sha256 if document['form'] == 'text' else None)
        for document in FIXTURE['e2e_table_documents']:
            built[document['doc']] = (note_request.build(self.template, others, document['segments'],
                                                         answer_schema).sha256, None)
        self.assertEqual(built, BUILT_NOT_SENT)
        self.assertEqual(len(built), 26)
        self.assertFalse(set(PAID.values()) & set(BUILT_NOT_SENT.values()))  # what was paid is not what is built

    def test_write_note_sends_exactly_the_built_request_and_stores_the_labelled_answer(self):
        for document in DOCUMENTS:
            with self.subTest(doc=document['doc']):
                segments = segments_of(document['text'])
                texts = [each['text'] for each in segments]
                dictation, _transcript, job = self.table_dictation(segments=texts)
                labelled = json.dumps(tables.tag(json.loads(note_request.text_form_answer(document['answer_text'])
                                                            if document['form'] == 'text' else document['answer_text']),
                                                 texts))
                answers = [labelled] if document['form'] == 'first' else [document['empty_first_answer_text'], labelled]
                writer = FakeWriter(dictation, [self.outcome(text) for text in answers])
                self.assertEqual(self.loop(writer, job), dm.DictationJob.SUCCEEDED)
                # lane B's B6k: each table draft is stored with its table check queued, which the loop claims first (the
                # doctor waits at Sign); not this test's subject (test_dictation_table_checker_*): set aside, never sent
                dm.DictationJob.objects.filter(kind=dm.DictationJob.CHECK_TABLE,
                                               state=dm.DictationJob.QUEUED).update(state=dm.DictationJob.CANCELLED)
                if document['form'] == 'text':  # the EMPTY first answer: the stage queued its write again (D700, D734)
                    again = self.claimed(writer, dictation)
                    self.assertEqual(self.loop(writer, again), dm.DictationJob.SUCCEEDED)
                first, text_form = BUILT_NOT_SENT[document['doc']]
                self.assertEqual([request.sha256 for request in writer.sends], [first] + ([text_form] if text_form else []))
                self.assertFalse(any(request.params['system'] == note_labels.LABELS_SYSTEM
                                     for request in writer.sends), 'no labelling read')
                [draft] = self.drafts(dictation)
                self.assertEqual(draft.answer['schema'], 'note-answer@3')
                self.assertEqual(draft.answer_sha256, schema.answer_sha256(schema.read_answer(labelled)))
