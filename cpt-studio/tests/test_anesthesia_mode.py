"""Ruling R1 (the owner's D960; the anesthesia build plan's S1): the anesthesia mode a round is made with.

A round made in an anesthesia workspace with ICD-10 on keeps context['anesthesia_mode'] = 'anesthesia@1' (studio.jobs.
context_snapshot, from studio.features.anesthesia_for asked in modes_for), and is coded by it - jobs.round_anesthesia
reads it from the round alone - never by the live workspace or the settings: only a new round takes the mode in force.
A round made with ICD-10 off, outside the features' scope, or in any other category never carries the key, so its
context is as before, and the snapshot costs no statement more.

The build's S2: a marked round is sent the anesthesia reader and checker texts in place of the DX pair (S1's test that
it was sent a gastroenterology round's requests is replaced on purpose), on every path to a coded round - the first
round, the answered round, a Retry, a Resume reusing its paid reader, Code it after the specialty check's stop, the
automatic round - and its reader and checker always come from the same mode: a paid reader sent another mode's text
fails the round before any checker is sent, both ways, while every other round's reused reader is read as before. Its
checker is listed each reader line's block, its rows carry them, and no output schema is sent. Every other round is sent
its own texts. Through the shipped job path with the shared fake coder, answering an anesthesia round with each line's
block (tests.support.rounds' READER_ANES, CHECKER_ANES), the official lists stood in for at jobs' four seams as
tests/test_r3_dx_job.py stands them in. The anesthesia category is made here as provisioning makes it ('anesthesia',
'Anesthesia', 'fable-coding@1'). S2's second clinical refutation (the lead's Clarification 2, "waiting stays waiting"):
through the same path, a waiting line the checker disputes and a missed code it lists needs_answer keep waiting - the
encounter awaits the office's answer and no approval is recorded - unless the round asked the office nothing, while a
gastroenterology practice's round reads the same answers as before (WaitingStaysWaitingThroughTheJobTests). S2's third
clinical re-attack (the lead's D1057), R3-CLIN-2: an anesthesia workspace's answer step is always off, whatever
AUTO_ANSWER says (studio.features.for_workspace), so the direction facts are only ever the office's answers - with
'auto' and 'show' no finder request is sent, no found answer kept and no automatic round made, the encounter awaits
the office's answer and no approval is recorded before it, while a gastroenterology practice's round runs the step as
before (AnswerStepOffTests: the lens's probe J2 kept as a regression test); EveryPathSendsThePairTests' automatic round
is amended on purpose (an anesthesia workspace makes none). R3-CLIN-4: the never-asked hold applies only in a round
made before the office answered anything - the round's own context's answers -, so in the answered round a waiting
line that names no question waits on CPT Studio's own question exactly as a gastroenterology practice's does, the
encounter awaiting the answer and no approval recorded (AnsweredRoundThroughTheJobTests: the lens's probe J1 kept as
a regression test). S2's fourth repair, R4-CLIN-1: a waiting line is a needs_answer row, so the question the second
check writes on the line's own review with no id is asked about it - round 1 waits on it, decisions.record refuses the
line's approval and the office's answer makes the answered round (ReviewQuestionThroughTheJobTests: the lens's
job-path probe kept as a regression test). R4-CLIN-3: in round 1 a ready time line waits for the office too, so
UnreadBlockThroughTheJobTests' ready line whose block reads waits (amended on purpose). S2's fifth repair, R5-CLIN-1
(the lead's D1072; Clarification 4): the floor reads the kind as the block is written, so a near miss that declares a
time line waits as one that reads does - decisions.record refuses its approval in round 1 - and in a round that asked
nothing goes to a person with CPT Studio's never-asked reason (NearMissTimeBlockThroughTheJobTests: the lens's job-path
probe and its third shape kept as regression tests). R5BI-1: the coding stage reads ``answered`` for every round, a
stored context that is not an object read as {}, so such a round is coded exactly as main codes it, never failed
(NonObjectContextTests: the byte-identity lens's probe kept as a regression test). S2's eighth repair (the lead's
D1096, the rulings' Clarification 7): an anesthesia round reads a final answer that lacks a key its form requires as
that part unread, so the answers these tests give the shared fake coder are formed - every key they leave out given as
present and empty (tests.support.coding.formed), which reads as its absence was read - amended on purpose where each
fake is built (tests/test_anesthesia_result.py, MissingKeyTests, reads the keys left out); and a key left out of the
diagnosis part leaves the round's diagnoses unread for its corrections and its citations as for its combination
(MissingKeyThroughTheJobTests). S2's ninth repair (the lead's D1103, the rulings' Clarification 8), R9-1: a gap never
makes a readable review disappear - a reader's not_supported diagnosis that a complete, placed review of the checker
disputes is stored needs_review, a member able to approve or reject it, whichever key of the checker's diagnosis part
the answer leaves out, in round 1 and in the answered round, the corrections and the citations as the eighth repair
left them (GapNeverErasesAReadableReviewThroughTheJobTests: the ninth re-attack's job probe kept as a regression
test); formed gives each line's block key as null where it is left out (R9-4; amended on purpose where it was read).
S2's tenth repair (the lead's D1105, the rulings' Clarification 9), R10-1: an anesthesia round's sections are read past
the gaps - a reply written as a coder writes it, every section under its own marker for the complete answer, whose
final answer leaves out, renames or writes as no list its missed diagnoses or missed codes, or leaves out or renames
E1's code, names in its analysis a line the gap took, and that marker is the gap's: D2 stored needs_review, approve and
reject allowed, in round 1 and in the answered round, the corrections and the citations taking the same reading; a
marker naming a line no gap took still leaves the sections unread, D-X-134 as before
(SectionsReadPastTheGapsThroughTheJobTests: the tenth re-attack's job probe kept as a regression test).
S2's eleventh repair (the lead's D1108, the rulings' Clarification 10), R11-1: a list a gap broke has lost its places
from the first item the gap took on - a reply written for the complete answer whose final answer writes its missed
diagnoses as one of the four broken lists (wrapped in one more list, one item whose code lists every code, one text
naming every code, a leading item that is no object) is read past the break: D2 (the rich fixture: D3 and D4) stored
needs_review with approve and reject, in round 1 and in the answered round; the missed codes so broken fail the round
Unreadable, as before; the reader's diagnoses so broken place each review on its own code alone
(ABrokenListLosesItsPlacesThroughTheJobTests: the eleventh re-attack's repro probe kept as a regression test).
The anesthesia build's S5, item 1 (the plan's section 6): studio.jobs gives combine the round's own date of service -
the date a member corrected, else the one typed at upload - so a ready line whose block gives another date is held,
CPT Studio's sentence naming both, and a gastroenterology practice's round of the same answers reads no block
(BlockDateThroughTheJobTests).
S8's repair (the lead's D1176 (1), the rulings' Clarification 11), L1-CLIN-1 and L4-2: through the shipped job path,
a partial answer - the end time answered and the direction facts not, or a diagnosis answered and CPT Studio's own
question about the line not - keeps the line waiting in the next round, CPT Studio's reason saying why, the encounter
awaiting the office and its approval refused; every question answered releases it; and past a failed round between them
(Retry) the previous round is the one the office answered (PartialAnswerThroughTheJobTests: the refutation's job-path
probe kept as a regression test).
Synthetic data only; nothing is sent."""
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from studio import decisions, features, jobs, models, state
from studio.fable import client as fable_client
from studio.fable import prompts
from studio.fable import result
from tests.support import coding as f
from tests.support import rounds as r
from tests.test_anesthesia_result import (BROKEN_LISTS, DISPUTES, MARKER_CUTS, TOWARD, broken_lists,
                                         disputed_diagnosis_cuts, disputed_diagnosis_round, marker_cuts, rich_round,
                                         with_missed_code, with_missed_diagnoses, written_whole)
from tests.test_r3_dx_job import facts_text, lists_answer, not_checked_answer

Round, Run = models.CodingRound, models.ProviderRun
# the context's key - not the category's slug (S1's refutation, F2) - and the mode a new round is made with (ruling R1)
KEY, MODE = 'anesthesia_mode', 'anesthesia@1'
ALL_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
ALL_CHECKER = override_settings(ICD10='checker', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
LISTED_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('anesthesia',))
ALL_OFF = override_settings(ICD10='off', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
GI_ONLY_ON = override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('gastroenterology',))
ALL_AUTO = override_settings(ICD10='on', AUTO_ANSWER='auto', FEATURE_SPECIALTIES=('all',))
ALL_SHOW = override_settings(ICD10='on', AUTO_ANSWER='show', FEATURE_SPECIALTIES=('all',))
# what the reader and the checker of a round dated 2026-10-05, as the documents below are, are told as their system
ANES = [f.year_system(text, '2026-10-05') for text in (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES)]
DX = [f.year_system(text, '2026-10-05') for text in (prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX)]
RELEASE_2 = [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM]
RELEASE_2_KEYS = {'service_date', 'insurance', 'answers'}


def anesthesia_workspace(name='Synthetic anesthesia group'):
    """A practice of the anesthesia category, the category made as provisioning makes it."""
    category, _ = models.Category.objects.get_or_create(
        slug='anesthesia', defaults={'name': 'Anesthesia', 'profiles_version': 'fable-coding@1'})
    return models.Workspace.objects.create(name=name, category=category)


class ModeCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._originals = tempfile.TemporaryDirectory()
        cls._override = override_settings(ORIGINALS_DIR=Path(cls._originals.name))
        cls._override.enable()

    @classmethod
    def tearDownClass(cls):
        cls._override.disable()
        cls._originals.cleanup()
        super().tearDownClass()

    def setUp(self):
        for name, effect in (('_icd10_check', lists_answer), ('_icd10_not_checked', not_checked_answer),
                             ('_icd10_installed', lambda: True), ('_icd10_facts', facts_text)):
            patcher = mock.patch.object(jobs, name, side_effect=effect)
            self.addCleanup(patcher.stop)
            patcher.start()
        self.ws = anesthesia_workspace()
        self.user = f.member(self.ws)

    def document(self, ws=None):
        """A new document of ``ws`` (the anesthesia practice by default): (the encounter, its revision, its member)."""
        ws = ws or self.ws
        user = self.user if ws.pk == self.ws.pk else f.member(ws)
        enc = f.encounter(ws, user, service_date='2026-10-05', insurance='medicare')
        return enc, f.upload(enc, user), user

    @staticmethod
    def made(enc, rev, user, trigger=Round.UPLOAD):
        """A new round of ``enc``, queued with its context as it is now (jobs.start_round)."""
        return jobs.start_round(enc, rev, trigger, user)

    @staticmethod
    def fake_for(round_, **answers):
        """A fake coder answering the texts ``round_``'s own modes send: an anesthesia round with each line's block
        (READER_ANES, CHECKER_ANES), a DX round as release 3 answers, any other as release 2."""
        if jobs.round_anesthesia(round_) is not None:
            reader, checker = r.dx_reader_message(r.READER_ANES), r.dx_checker_message(r.CHECKER_ANES)
        elif jobs.round_icd10(round_) is not None:
            reader, checker = r.dx_reader_message(r.READER_DX), r.dx_checker_message(r.CHECKER_DX)
        else:
            reader, checker = r.reader_message(r.READER), r.checker_message(r.CHECKER)
        return f.FakeCoder(reader=f.succeeded(reader), checker=f.succeeded(checker), **answers)

    def code_job(self, round_, fake=None):
        """Run the queued job of ``round_`` with ``fake`` - by default one answering the texts its own modes send:
        (the round read again, done; the fake)."""
        fake = fake or self.fake_for(round_)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual(round_.state, Round.DONE)
        return round_, fake

    def stopped(self):
        """A round of the anesthesia practice made with ICD-10 on whose member pressed Stop while its reader was sending:
        cancelled, its one run the anesthesia reader's, succeeded (what a Resume reuses)."""
        enc, rev, user = self.document()
        round_ = self.made(enc, rev, user)

        def reader(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
            return f.succeeded(r.dx_reader_message(r.READER_ANES))
        fake = f.FakeCoder(reader=reader)
        with mock.patch.object(fable_client, 'coder', return_value=fake):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.assertEqual((round_.state, systems(fake)), (Round.CANCELLED, ANES[:1]))
        return enc, round_

    def coded(self, ws=None):
        """Round 1 of a new document of ``ws``, made and run under the settings in force."""
        enc, rev, user = self.document(ws)
        return self.code_job(self.made(enc, rev, user))


class MarkedWithIcd10OnTests(ModeCase):
    def test_a_round_made_in_an_anesthesia_workspace_with_icd10_on_is_marked_and_with_it_off_is_not(self):
        for override, icd10 in ((ALL_ON, 'on'), (ALL_CHECKER, 'checker'), (LISTED_ON, 'on')):
            with self.subTest(settings=override.options), override:
                round_, _fake = self.coded()
                self.assertEqual((round_.context.get('icd10'), round_.context.get(KEY)), (icd10, MODE))
                self.assertEqual(jobs.round_anesthesia(round_), MODE)
        # the control, the same practice: ICD-10 off, or the practice outside the features' scope - no mark, and the
        # context release 2's exactly
        for override in (ALL_OFF, GI_ONLY_ON):
            with self.subTest(settings=override.options), override:
                round_, _fake = self.coded()
                self.assertNotIn(KEY, round_.context)
                self.assertEqual(set(round_.context), RELEASE_2_KEYS)
                self.assertIsNone(jobs.round_anesthesia(round_))

    @ALL_CHECKER
    def test_no_other_category_is_ever_marked(self):
        added = models.Category.objects.create(slug='cardiology', name='Synthetic cardiology',
                                               profiles_version='synthetic@1')
        others = [f.workspace(f'Synthetic {slug} practice', slug=slug)
                  for slug in (f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.EYES)]  # S6: main's eyes
        others += [f.workspace('Synthetic practice'), models.Workspace.objects.create(name='Synthetic cardiology',
                                                                                     category=added)]
        for ws in others:
            with self.subTest(category=ws.category.slug):
                round_, _fake = self.coded(ws)
                self.assertEqual(round_.context.get('icd10'), 'checker')
                self.assertNotIn(KEY, round_.context)
                self.assertIsNone(jobs.round_anesthesia(round_))


class NewRoundsOnlyTests(ModeCase):
    def test_the_mode_is_fixed_when_the_round_is_made_not_when_it_is_run(self):
        # made with ICD-10 on, run after it went off: marked, and coded with the anesthesia texts it was made for
        enc, rev, user = self.document()
        with ALL_ON:
            queued = self.made(enc, rev, user)
        with ALL_OFF:
            round_, fake = self.code_job(queued)
        self.assertEqual((round_.context.get(KEY), jobs.round_anesthesia(round_)), (MODE, MODE))
        self.assertEqual([request.params['system'] for _role, request in fake.calls], ANES)
        # made with ICD-10 off, run after it went on: never marked
        enc, rev, user = self.document()
        with ALL_OFF:
            queued = self.made(enc, rev, user)
        with ALL_ON:
            round_, fake = self.code_job(queued)
        self.assertNotIn(KEY, round_.context)
        self.assertIsNone(jobs.round_anesthesia(round_))
        self.assertEqual([request.params['system'] for _role, request in fake.calls],
                         [prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM])

    def test_only_a_new_round_takes_the_mode_in_force(self):
        enc, rev, user = self.document()
        with ALL_OFF:
            first, _ = self.code_job(self.made(enc, rev, user))
        with ALL_ON:
            second, _ = self.code_job(self.made(enc, rev, user, Round.RETRY))
            first.refresh_from_db()
            self.assertIsNone(jobs.round_anesthesia(first))  # the round made before keeps what it was made with
            self.assertNotIn(KEY, first.context)
        self.assertEqual((second.number, second.context.get(KEY), jobs.round_anesthesia(second)), (2, MODE, MODE))
        with ALL_OFF:
            third, _ = self.code_job(self.made(enc, rev, user, Round.RETRY))
            second.refresh_from_db()
            self.assertEqual(jobs.round_anesthesia(second), MODE)  # and keeps it after the switch went off
        self.assertEqual(third.number, 3)
        self.assertNotIn(KEY, third.context)
        self.assertIsNone(jobs.round_anesthesia(third))


def systems(fake) -> list:
    """The system text of each send ``fake`` was sent, in order."""
    return [request.params['system'] for _role, request in fake.calls]


class SentTheAnesthesiaPairTests(ModeCase):
    """S2: a marked round is sent the anesthesia pair, every other round its own pair."""

    def test_a_marked_round_is_sent_the_anesthesia_pair_and_every_other_round_its_own(self):
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        for override, expected in ((ALL_ON, {'anesthesia': ANES, 'gi': DX}), (ALL_CHECKER, {'anesthesia': ANES, 'gi': DX}),
                                   (ALL_OFF, {'anesthesia': RELEASE_2, 'gi': RELEASE_2})):
            with self.subTest(settings=override.options), override:
                for name, ws in (('anesthesia', self.ws), ('gi', gi)):
                    round_, fake = self.coded(ws)
                    self.assertEqual(fake.roles(), ['reader', 'checker'])
                    self.assertEqual(systems(fake), expected[name])

    @ALL_ON
    def test_its_checker_is_listed_each_block_and_its_rows_carry_them_with_no_schema_sent(self):
        round_, fake = self.coded()
        (_r, reader), (_c, checker) = fake.calls
        text = checker.params['messages'][0]['content'][1]['text']
        lines = json.loads(text[text.index('(JSON):\n') + len('(JSON):\n'):text.index("\n\nThe first coder's diagnoses")])
        self.assertEqual([line['anesthesia'] for line in lines], [item['anesthesia'] for item in r.READER_ANES['codes']])
        self.assertEqual([row['anesthesia'] for row in round_.codes], [item['anesthesia'] for item in r.READER_ANES['codes']])
        self.assertNotIn('studio_reason', round_.codes[0])
        # no output schema: the anesthesia requests take exactly the keys a DX round's do
        gi_round, gi_fake = self.coded(f.workspace('Synthetic digestive care', slug=f.GI))
        for (_role, request), (_gi_role, gi_request) in zip(fake.calls, gi_fake.calls):
            self.assertEqual(sorted(request.params), sorted(gi_request.params))
            self.assertNotIn('output_format', request.params)
        self.assertNotIn('anesthesia', json.dumps(gi_round.codes))

    @ALL_ON
    def test_a_reader_answer_with_no_block_holds_its_ready_line_keeps_the_other_and_fails_nothing(self):
        # the shared fake answering an anesthesia round with DX answers - no block on any line: the ready line L1 to a
        # person, and the line L2 waiting on its question still waiting (S2's clinical refutation, S2-CLIN-1: S2 pinned
        # both to needs_review here, which promoted L2; replaced on purpose), each with CPT Studio's reason
        enc, rev, user = self.document()
        # S2's eighth repair (the lead's D1096; amended on purpose): the DX answers formed as the anesthesia form
        # requires them but for the blocks, so the block's own rule is what this reads. S2's ninth repair (the lead's
        # D1103, R9-4; amended on purpose): the block key is required too, and formed gives it as null - no block, as
        # its absence was read until then -, so the block's own rule is still what this reads (a block key left out is
        # a gap: tests/test_anesthesia_result.py, BlockKeyTests)
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(r.READER_DX, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(r.CHECKER_DX, 'checker'))))
        round_, fake = self.code_job(self.made(enc, rev, user), fake)
        self.assertEqual(systems(fake), ANES)
        self.assertEqual([item['status'] for item in r.READER_DX['codes']], ['ready', 'needs_answer'])
        self.assertEqual([(row['status'], row['studio_reason'], row['anesthesia']) for row in round_.codes],
                         [('needs_review', result.ANESTHESIA_UNREAD, None),
                          ('needs_answer', result.ANESTHESIA_UNREAD, None)])
        self.assertEqual(round_.problems[-2:], [f"L{number} {item['code']} anesthesia details as written: null"
                                                for number, item in enumerate(r.READER_DX['codes'], start=1)])
        self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)


# S2's clinical refutation, S2-CLIN-1: the lens's job-path probe (verify-s2-clinical/test_probe_s2_e2e.py), kept as a
# regression test. Synthetic values in the code shape, never coding advice
TIME, CANDIDATE, OTHER = '00812', '00811', '00813'
DIRECTION = ('Who personally performed, directed or supervised the anesthesia, the most cases directed at once, and '
             'was every condition of medical direction met?')


class UnreadBlockThroughTheJobTests(ModeCase):
    """Round 1 as ruling R3 (e) makes it, through the shipped job path: L1 a time line waiting on the direction question
    (a pricing modifier written before the office answered), L2 a candidate the reader rules not_supported (A2), L3 a
    ready line; the checker agrees with each exactly. With unread blocks - L1's minutes with a unit, none on L2 or L3 -
    the ready line alone goes to a person: the encounter still awaits the office's answer, and decisions.record refuses
    to approve L1 or L2, exactly as for the same answers with blocks that read - where L3, a ready time line in round 1,
    waits for the office's answer too (S2's fourth repair, R4-CLIN-3)."""

    @staticmethod
    def answers(block_on_time, block_on_candidate, block_on_ready):
        lines = [{'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': 'needs_answer',
                  'question_ids': ['Q1'], 'block': block_on_time},
                 {'code': CANDIDATE, 'units': None, 'modifiers': [], 'status': 'not_supported', 'question_ids': [],
                  'block': block_on_candidate},
                 {'code': OTHER, 'units': None, 'modifiers': ['P2'], 'status': 'ready', 'question_ids': [],
                  'block': block_on_ready}]
        items = []
        for line in lines:
            block = line.pop('block')
            item = {**line, 'reason': 'Synthetic.', 'evidence': [{'quote': 'removed by cold snare', 'page': 1}],
                    'diagnosis_pointers': ['D1']}
            items.append(item if block is None else {**item, 'anesthesia': block})
        reader = f.reader_result(items, diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')],
                                 questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}])
        reviews = [{**r.review(f'L{number}', item['code'], 'agree', status=item['status']), 'correct_units': None,
                    'correct_modifiers': list(item['modifiers']), 'correct_diagnosis_pointers': ['D1']}
                   for number, item in enumerate(items, start=1)]
        checker = f.checker_result(reviews, diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def approving(self, enc, user, round_, line, code):
        """decisions.record's answer to an approval of ``line`` by ``user``: the Refused (status, message), or None when
        it was recorded."""
        membership = models.Membership.objects.get(user=user, workspace=self.ws)
        try:
            decisions.record(enc, user, membership, round_number=round_.number, line=line, code=code,
                             action=decisions.APPROVE, acknowledgement=decisions.acknowledgement_for(user))
        except decisions.Refused as exc:
            return exc.status, exc.message
        return None

    def coded_with(self, fake):
        enc, rev, user = self.document()
        round_, fake = self.code_job(self.made(enc, rev, user), fake)
        self.assertEqual(jobs.round_anesthesia(round_), MODE)
        self.assertEqual(systems(fake), ANES)
        return models.Encounter.objects.get(pk=enc.pk), round_, user

    @ALL_ON
    def test_an_unread_block_holds_the_ready_line_alone_and_approval_is_refused_as_with_blocks_that_read(self):
        for name, blocks in (('unread', ({**f.anesthesia(), 'minutes': '27 min'}, None, None)),
                             ('read', (f.anesthesia(), f.anesthesia(), f.anesthesia()))):
            with self.subTest(blocks=name):
                enc, round_, user = self.coded_with(self.answers(*blocks))
                rows = {row['line']: row for row in round_.codes}
                # S2's fourth repair, R4-CLIN-3 (amended on purpose): with blocks that read, L3 - a ready time line in
                # round 1 - waits for the office's answer too, on CPT Studio's own question (it stayed ready); with an
                # unread block it keeps the unread block's rule, a person deciding it
                self.assertEqual([(row['line'], row['status']) for row in round_.codes],
                                 [('L1', 'needs_answer'), ('L2', 'not_supported'),
                                  ('L3', 'needs_review' if name == 'unread' else 'needs_answer')])
                self.assertEqual([(q['text'], q['lines']) for q in round_.questions],
                                 [(DIRECTION, ['L1'])] if name == 'unread'
                                 else [(DIRECTION, ['L1']), (result.UNASKED_QUESTION.format(code=OTHER), ['L3'])])
                self.assertEqual(rows['L1']['modifiers'], ['QK', 'P2'])  # the line as written, never changed
                self.assertEqual({line: rows[line].get('studio_reason') for line in rows},
                                 dict.fromkeys(rows, result.ANESTHESIA_UNREAD if name == 'unread' else None))
                self.assertEqual(enc.state, state.AWAITING_ANSWER)
                self.assertEqual(self.approving(enc, user, round_, 'L1', TIME),
                                 (409, decisions.NOT_DECIDABLE['needs_answer']))
                self.assertEqual(self.approving(enc, user, round_, 'L2', CANDIDATE),
                                 (409, decisions.NOT_DECIDABLE['not_supported']))
                if name == 'read':  # the waiting time line is refused as L1 is
                    self.assertEqual(self.approving(enc, user, round_, 'L3', OTHER),
                                     (409, decisions.NOT_DECIDABLE['needs_answer']))
                self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())


class WaitingStaysWaitingThroughTheJobTests(ModeCase):
    """S2's second clinical refutation, R2-CLIN-1 and R2-CLIN-2 (the lead's Clarification 2, "waiting stays waiting"):
    the lens's job-path probes (verify-r2-clinical/test_probe_r2_e2e.py, tests 3 to 5) kept as regression tests. Round 1
    as ruling R3 (e) makes it, through the shipped job path with the shared fake coder: a line waiting on the direction
    question whose pricing modifier the checker disputes - as its text orders -, and the second provider's line the
    checker adds waiting on the same question, keep waiting, so the encounter awaits the office's answer and
    decisions.record refuses to approve either, exactly as it refuses the waiting line the checker agrees with (the
    control); a round that asked the office nothing holds them for a person, with CPT Studio's reason. The same answers in
    a gastroenterology practice's round are read as release 3.2 reads them. Synthetic values in the code shape, never
    coding advice."""

    DISPUTE = 'The pricing modifier rests on who directed the anesthesia, which the office has not answered.'

    @staticmethod
    def line(code, status, modifiers, question_ids=(), provider='crna'):
        """A reader line - or, given to the checker, a missed code - with its block, readable."""
        return {'code': code, 'units': None, 'modifiers': list(modifiers), 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': list(question_ids),
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider=provider)}

    @staticmethod
    def agreeing(label, line):
        return {**r.review(label, line['code'], 'agree', status=line['status']), 'correct_units': None,
                'correct_modifiers': list(line['modifiers']), 'correct_diagnosis_pointers': ['D1'],
                'question_ids': list(line['question_ids'])}

    def disputing(self, label, line, question_ids=('Q1',)):
        """The review CHECKER_SYSTEM_ANES orders of a round-1 pricing modifier: disagree, the modifier left out, the
        line still needing its answer."""
        return {**r.review(label, line['code'], 'disagree', status='needs_answer', reason=self.DISPUTE),
                'correct_units': None, 'correct_modifiers': line['modifiers'][1:], 'correct_diagnosis_pointers': ['D1'],
                'question_ids': list(question_ids)}

    @staticmethod
    def fake(items, reviews, missed=(), asks=True):
        reader = f.reader_result(items, diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')],
                                 questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}] if asks else [])
        checker = f.checker_result(reviews, missed=list(missed), diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def coded_with(self, coder, ws=None):
        """Round 1 of a new document of ``ws`` (the anesthesia practice by default) answered by ``coder``: (the
        encounter read again, the round, its member, the texts sent)."""
        enc, rev, user = self.document(ws)
        round_, coder = self.code_job(self.made(enc, rev, user), coder)
        return models.Encounter.objects.get(pk=enc.pk), round_, user, systems(coder)

    @staticmethod
    def approving(enc, user, round_, line, code):
        """decisions.record's answer to an approval of ``line``: the Refused (status, message), or None when it was
        recorded."""
        membership = models.Membership.objects.get(user=user, workspace_id=enc.workspace_id)
        try:
            decisions.record(enc, user, membership, round_number=round_.number, line=line, code=code,
                             action=decisions.APPROVE, acknowledgement=decisions.acknowledgement_for(user))
        except decisions.Refused as exc:
            return exc.status, exc.message
        return None

    def assert_waiting(self, enc, user, round_, lines):
        """Each of ``lines`` (label, code) needs an answer, the encounter awaits it, and no approval is recorded."""
        rows = {row['line']: row for row in round_.codes}
        self.assertEqual([rows[label]['status'] for label, _code in lines], ['needs_answer'] * len(lines))
        self.assertEqual(enc.state, state.AWAITING_ANSWER)
        for label, code in lines:
            self.assertEqual(self.approving(enc, user, round_, label, code),
                             (409, decisions.NOT_DECIDABLE['needs_answer']))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())
        self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)

    @ALL_ON
    def test_3_control_the_checker_agrees_with_the_waiting_line(self):
        waiting = self.line(TIME, 'needs_answer', ['QK', 'P2'], ['Q1'])
        enc, round_, user, sent = self.coded_with(self.fake([waiting], [self.agreeing('L1', waiting)]))
        self.assertEqual((jobs.round_anesthesia(round_), sent), (MODE, ANES))
        self.assert_waiting(enc, user, round_, [('L1', TIME)])

    @ALL_ON
    def test_4_the_checker_disputes_the_round_one_pricing_modifier_and_the_line_keeps_waiting(self):
        # R2-CLIN-1: release 2's rule sent the disputed line to a person, who could approve it before the office
        # answered who directed the anesthesia; it waits, its disagreement beside it as its second check
        waiting = self.line(TIME, 'needs_answer', ['QK', 'P2'], ['Q1'])
        enc, round_, user, sent = self.coded_with(self.fake([waiting], [self.disputing('L1', waiting)]))
        self.assertEqual(sent, ANES)
        (row,) = round_.codes
        self.assertEqual(row['modifiers'], ['QK', 'P2'])  # the line as written, never changed
        self.assertEqual((row['second_check']['agrees'], row['second_check']['verdict'],
                          row['second_check']['correct_modifiers'], row['second_check']['reason']),
                         (False, 'disagree', ['P2'], self.DISPUTE))
        self.assertEqual([(q['text'], q['lines']) for q in round_.questions], [(DIRECTION, ['L1'])])
        self.assertNotIn('studio_reason', row)
        self.assert_waiting(enc, user, round_, [('L1', TIME)])

    @ALL_ON
    def test_5_the_second_provider_s_line_the_checker_adds_waits_on_the_same_question(self):
        # R2-CLIN-2: the checker lists the second provider's line as a missed code, needs_answer on the reader's
        # question - stored needs_answer, not release 2's needs_review, the question naming it
        waiting = self.line(TIME, 'needs_answer', ['QK', 'P2'], ['Q1'], provider='anesthesiologist')
        missed = self.line(TIME, 'needs_answer', ['QX', 'P2'], ['Q1'])
        enc, round_, user, sent = self.coded_with(self.fake([waiting], [self.agreeing('L1', waiting)], [missed]))
        self.assertEqual(sent, ANES)
        self.assertEqual([(row['line'], row['modifiers'], row['anesthesia']['provider']) for row in round_.codes],
                         [('L1', ['QK', 'P2'], 'anesthesiologist'), ('M1', ['QX', 'P2'], 'crna')])
        self.assertEqual([(q['text'], q['lines']) for q in round_.questions], [(DIRECTION, ['L1', 'M1'])])
        self.assertEqual(round_.codes[1]['question'], DIRECTION)
        self.assert_waiting(enc, user, round_, [('L1', TIME), ('M1', TIME)])

    @ALL_ON
    def test_a_round_that_asked_the_office_nothing_holds_the_waiting_lines_for_a_person(self):
        waiting = self.line(TIME, 'needs_answer', ['QK', 'P2'])
        missed = self.line(TIME, 'needs_answer', ['QX', 'P2'])
        coder = self.fake([waiting], [self.disputing('L1', waiting, question_ids=())], [missed], asks=False)
        enc, round_, user, sent = self.coded_with(coder)
        self.assertEqual(sent, ANES)
        self.assertEqual([(row['line'], row['status'], row['studio_reason']) for row in round_.codes],
                         [('L1', 'needs_review', result.DIRECTION_UNASKED),
                          ('M1', 'needs_review', result.DIRECTION_UNASKED)])
        self.assertEqual(round_.questions, [])
        self.assertEqual(enc.state, state.NEEDS_REVIEW)
        self.assertIsNone(self.approving(enc, user, round_, 'L1', TIME))  # a person decides it

    @ALL_ON
    def test_a_gastroenterology_practice_s_round_reads_the_same_answers_as_before(self):
        # every other category: release 3.2's combination - the disputed line and the missed code go to a person
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        waiting = self.line(TIME, 'needs_answer', ['QK', 'P2'], ['Q1'])
        missed = self.line(TIME, 'needs_answer', ['QX', 'P2'], ['Q1'])
        enc, round_, user, sent = self.coded_with(
            self.fake([waiting], [self.disputing('L1', waiting)], [missed]), gi)
        self.assertEqual((jobs.round_anesthesia(round_), sent), (None, DX))
        self.assertEqual([(row['line'], row['status']) for row in round_.codes],
                         [('L1', 'needs_review'), ('M1', 'needs_review')])
        self.assertFalse(any('anesthesia' in row or 'studio_reason' in row for row in round_.codes))
        self.assertEqual(enc.state, state.NEEDS_REVIEW)
        self.assertIsNone(self.approving(enc, user, round_, 'L1', TIME))


class AnsweredRoundThroughTheJobTests(ModeCase):
    """S2's third clinical re-attack, R3-CLIN-4 (the lead's D1057; the rulings' Clarification 3): the never-asked hold
    applies only in a round made before the office answered anything. The lens's job-path probe J1
    (verify-r3-clinical/test_probe_r3_jobs.py) kept as a regression test, through the shipped job path: round 1 asks
    the direction question and the line waits on it; the office answers it; round 2 lists the line needs_answer on round
    1's question id and writes no question again, the checker agreeing - so round 2 asked the office nothing. The line
    waits on CPT Studio's own question, the encounter awaits the answer and decisions.record refuses it, exactly as a
    gastroenterology practice's answered round of the same answers reads it (a DX round's, read alike). Synthetic
    values in the code shape, never coding advice."""

    ANSWER = 'Dr. A personally performed it; no trainee.'

    @staticmethod
    def fake(questions):
        """The reader lists L1 waiting on Q1 - asking ``questions`` - and the checker agrees, naming Q1."""
        item = {'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': 'needs_answer', 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': ['Q1'],
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider='anesthesiologist')}
        reader = f.reader_result([item], diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')],
                                 questions=questions)
        review = {**r.review('L1', TIME, 'agree', status='needs_answer'), 'correct_units': None,
                  'correct_modifiers': ['QK', 'P2'], 'correct_diagnosis_pointers': ['D1'], 'question_ids': ['Q1']}
        checker = f.checker_result([review], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def answered(self, ws=None):
        """Round 1 of a new document of ``ws`` (the anesthesia practice by default), its direction question answered by
        the office, and round 2 coded: (the encounter read again, round 2, its member)."""
        enc, rev, user = self.document(ws)
        first, _fake = self.code_job(self.made(enc, rev, user),
                                     self.fake([{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}]))
        self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)
        (asked,) = decisions.round_questions(first)
        second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user, [(asked[0], self.ANSWER)])
        second, fake = self.code_job(second, self.fake([]))  # round 2 writes no question again
        self.assertEqual((second.number, second.trigger, second.context['answers'][0]['answer']),
                         (2, Round.ANSWERS, self.ANSWER))
        return models.Encounter.objects.get(pk=enc.pk), second, user

    @ALL_ON
    def test_j1_the_answered_round_s_waiting_line_waits_on_cpt_studio_s_own_question(self):
        enc, second, user = self.answered()
        self.assertEqual(jobs.round_anesthesia(second), MODE)
        # the lens's probe J1: DIRECTION_UNASKED held this line for a person in round 2, which a member then approved
        # though both reads kept it waiting; it waits, on CPT Studio's own question
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in second.codes],
                         [('L1', 'needs_answer', None)])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in second.questions],
                         [(result.UNASKED_QUESTION.format(code=TIME), ['L1'], 'studio')])
        self.assertEqual(enc.state, state.AWAITING_ANSWER)
        self.assertEqual(WaitingStaysWaitingThroughTheJobTests.approving(enc, user, second, 'L1', TIME),
                         (409, decisions.NOT_DECIDABLE['needs_answer']))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())

    @ALL_ON
    def test_it_is_read_as_a_gastroenterology_practice_s_answered_round_of_the_same_answers(self):
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        enc, second, _user = self.answered(gi)
        anes_enc, anes, _anes_user = self.answered()
        self.assertEqual((jobs.round_anesthesia(second), jobs.round_anesthesia(anes)), (None, MODE))
        # the round's own block set aside, and with it the second check's copy of the details its review states
        # (the anesthesia build's S6; amended on purpose)
        def plain(row):
            out = {key: value for key, value in row.items() if key != 'anesthesia'}
            if isinstance(out.get('second_check'), dict):
                out['second_check'] = {key: value for key, value in out['second_check'].items() if key != 'anesthesia'}
            return out
        self.assertEqual([plain(row) for row in anes.codes], second.codes)
        self.assertEqual(anes.questions, second.questions)
        self.assertEqual((anes_enc.state, enc.state), (state.AWAITING_ANSWER, state.AWAITING_ANSWER))


class ReviewQuestionThroughTheJobTests(ModeCase):
    """S2's fourth repair, R4-CLIN-1 (the lead's decision): a waiting line is a needs_answer row, so the question the
    second check writes on its review, with no id, is asked about it. The lens's job-path probe
    (verify-r4-clinical/test_probe_r4_unasked_job.py) kept as a regression test, through the shipped job path with the
    shared fake coder: round 1 of an anesthesia record whose reader lists the time line needs_answer and asks nothing,
    and whose second check disputes the line's guessed pricing modifier and writes the direction question on its own
    review. The third repair's reorder sent the line to a person with DIRECTION_UNASKED and no question, and a member's
    approval was recorded before any office answer; now the line waits on that question, the encounter awaits the answer,
    decisions.record refuses the approval, and the office can answer it - its answer makes the answered round. As
    installed (ICD10=checker) and with ICD10=on. Synthetic values in the code shape, never coding advice."""

    ASKED = ("Who personally performed, directed or supervised the anesthesia, the most cases directed at once across "
             "all patients and payers, whether every condition of medical direction was met, and any trainee's part?")
    ANSWER = 'Dr. A medically directed the nurse anesthetist, one case at a time; every condition was met; no trainee.'

    @classmethod
    def fake(cls):
        item = {'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': 'needs_answer', 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': [],
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider='anesthesiologist')}
        reader = f.reader_result([item], diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')], questions=[])
        review = {**r.review('L1', TIME, 'disagree', status='needs_answer', question=cls.ASKED), 'correct_units': None,
                  'correct_modifiers': ['QK', 'P2'], 'correct_diagnosis_pointers': ['D1'], 'question_ids': []}
        checker = f.checker_result([review], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def assert_round_one_waits_and_the_office_can_answer(self):
        enc, rev, user = self.document()
        first, coder = self.code_job(self.made(enc, rev, user), self.fake())
        enc = models.Encounter.objects.get(pk=enc.pk)
        self.assertEqual((jobs.round_anesthesia(first), systems(coder), first.context['answers']), (MODE, ANES, []))
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in first.codes],
                         [('L1', 'needs_answer', None)])
        self.assertEqual(first.codes[0]['second_check']['verdict'], 'disagree')  # the disagreement beside the line
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in first.questions],
                         [(self.ASKED, ['L1'], 'checker')])
        self.assertEqual(enc.state, state.AWAITING_ANSWER)
        self.assertEqual(WaitingStaysWaitingThroughTheJobTests.approving(enc, user, first, 'L1', TIME),
                         (409, decisions.NOT_DECIDABLE['needs_answer']))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())
        # the office can answer it: the page lists it, about the line, and the answer makes the answered round
        (asked,) = decisions.round_questions(first)
        self.assertEqual((asked[1]['text'], asked[1]['lines']), (self.ASKED, ['L1']))
        second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user, [(asked[0], self.ANSWER)])
        self.assertEqual((second.number, second.trigger), (2, Round.ANSWERS))
        self.assertEqual([(item['question'], item['answer']) for item in second.context['answers']],
                         [(self.ASKED, self.ANSWER)])
        self.assertEqual(jobs.round_anesthesia(second), MODE)

    @ALL_CHECKER
    def test_round_one_as_installed_waits_on_the_review_s_question(self):
        self.assert_round_one_waits_and_the_office_can_answer()

    @ALL_ON
    def test_round_one_with_icd10_on_waits_on_the_review_s_question(self):
        self.assert_round_one_waits_and_the_office_can_answer()


class NearMissTimeBlockThroughTheJobTests(ModeCase):
    """S2's fifth repair, R5-CLIN-1 (the lead's D1072; the rulings' Clarification 4): the round-1 floor reads a time
    line's kind from its block as written, whether or not the rest of the block reads. The lens's job-path probe
    (verify-r5-clinical/test_probe_r5_job.py) and its third shape kept as regression tests, through the shipped job path
    with the shared fake coder, as installed (ICD10=checker) and with ICD10=on: round 1 of an anesthesia record whose L2
    - the second provider's time line - is listed ready on a guessed pricing modifier, its block a near miss that still
    declares the kind 'time' (the provider written in the record's own capitals), beside the control whose block reads.
    (a) L1 waits on the direction question naming L1 alone, and L2's one review, stating needs_answer, is placed on no
    line; (b) the direction question names both lines. Before the repair the near miss's L2 went to a person and
    decisions.record recorded its approval before the office answered; now it waits as the control does - the
    encounter awaits the answer and decisions.record refuses the approval. (c) The round asks nothing: the near miss's
    line goes to a person with CPT Studio's never-asked reason, as the control's does (Clarification 2), where it had
    the unread block's. Synthetic values in the code shape, never coding advice."""

    BLOCKS = (('reads (control)', f.anesthesia(provider='crna')),
              ('a near miss: the provider "CRNA"', {**f.anesthesia(provider='crna'), 'provider': 'CRNA'}))

    @staticmethod
    def fake(second_block, shape):
        first = {'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': 'needs_answer',
                 'question_ids': ['Q1'], 'reason': 'Synthetic.',
                 'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'diagnosis_pointers': ['D1'],
                 'anesthesia': f.anesthesia(provider='anesthesiologist')}
        second = {'code': TIME, 'units': None, 'modifiers': ['QX', 'P2'], 'status': 'ready',
                  'question_ids': ['Q1'] if shape == 'b' else [], 'reason': 'Synthetic.',
                  'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'diagnosis_pointers': ['D1'],
                  'anesthesia': second_block}
        items = [second] if shape == 'c' else [first, second]
        questions = [] if shape == 'c' else [{'id': 'Q1', 'question': DIRECTION,
                                              'affects': ['L1', 'L2'] if shape == 'b' else ['L1']}]
        reader = f.reader_result(items, diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')],
                                 questions=questions)
        reviews = []
        for number, item in enumerate(items, start=1):
            review = {**r.review(f'L{number}', item['code'], 'agree', status=item['status']), 'correct_units': None,
                      'correct_modifiers': list(item['modifiers']), 'correct_diagnosis_pointers': ['D1']}
            if item is second and shape == 'a':  # P2: stating needs_answer, placed on no line
                review = {key: value for key, value in review.items() if key != 'line'}
                review.update(verdict='disagree', correct_status='needs_answer')
            reviews.append(review)
        checker = f.checker_result(reviews, diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def assert_the_near_miss_waits_as_its_control(self):
        approving = WaitingStaysWaitingThroughTheJobTests.approving
        for shape in ('a', 'b', 'c'):
            label = 'L1' if shape == 'c' else 'L2'
            seen = {}
            for name, block in self.BLOCKS:
                with self.subTest(shape=shape, block=name):
                    enc, rev, user = self.document()
                    round_, coder = self.code_job(self.made(enc, rev, user), self.fake(block, shape))
                    enc = models.Encounter.objects.get(pk=enc.pk)
                    self.assertEqual((jobs.round_anesthesia(round_), systems(coder), round_.context['answers']),
                                     (MODE, ANES, []))
                    rows = {row['line']: row for row in round_.codes}
                    self.assertEqual(rows[label]['modifiers'], ['QX', 'P2'])  # the line as written, never changed
                    seen[name] = ([(row['line'], row['status']) for row in round_.codes],
                                  [(q['text'], q['lines'], q['source']) for q in round_.questions], enc.state)
                    near = name != 'reads (control)'
                    if shape == 'c':  # a person decides it, with CPT Studio's never-asked reason
                        self.assertEqual((rows['L1']['status'], rows['L1']['studio_reason'], enc.state),
                                         ('needs_review', result.DIRECTION_UNASKED, state.NEEDS_REVIEW))
                    else:  # it waits: the encounter awaits the answer and its approval is refused, nothing recorded
                        self.assertEqual((rows['L2']['status'], rows['L2'].get('studio_reason'), enc.state),
                                         ('needs_answer', result.ANESTHESIA_UNREAD if near else None,
                                          state.AWAITING_ANSWER))
                        self.assertEqual(approving(enc, user, round_, 'L2', TIME),
                                         (409, decisions.NOT_DECIDABLE['needs_answer']))
                        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())
                    self.assertEqual(rows[label]['anesthesia'], None if near else block)
                    self.assertEqual(any(problem.startswith(f'{label} {TIME} anesthesia details as written: ')
                                         for problem in round_.problems), near)
            with self.subTest(shape=shape, compared='the near miss against its control'):
                self.assertEqual(seen.get(self.BLOCKS[1][0]), seen.get(self.BLOCKS[0][0]))

    @ALL_CHECKER
    def test_as_installed_the_near_miss_s_time_line_waits_as_its_control_does(self):
        self.assert_the_near_miss_waits_as_its_control()

    @ALL_ON
    def test_with_icd10_on_the_near_miss_s_time_line_waits_as_its_control_does(self):
        self.assert_the_near_miss_waits_as_its_control()


class EveryPathSendsThePairTests(ModeCase):
    """S2: wherever a round is coded - the first round, the answered round, a Retry, a Resume, Code it - a marked round
    is sent the anesthesia pair, by its own mark; and no automatic round is ever made in an anesthesia workspace, its
    answer step being off whatever AUTO_ANSWER says (S2's third clinical re-attack, R3-CLIN-2)."""

    @ALL_ON
    def test_the_answered_round_and_a_retry(self):
        enc, rev, user = self.document()
        first, _fake = self.code_job(self.made(enc, rev, user))
        answered, fake = self.code_job(self.made(enc, rev, user, Round.ANSWERS))
        self.assertEqual((answered.number, answered.trigger, jobs.round_anesthesia(answered), systems(fake)),
                         (2, Round.ANSWERS, MODE, ANES))
        Round.objects.filter(pk=answered.pk).update(state=Round.FAILED, failure_kind=jobs.FAILED)
        jobs.retry(models.Encounter.objects.get(pk=enc.pk), user)
        retried = jobs.latest_round(enc)
        retried, fake = self.code_job(retried)
        self.assertEqual((retried.number, retried.trigger, jobs.round_anesthesia(retried), systems(fake)),
                         (3, Round.RETRY, MODE, ANES))

    @ALL_ON
    def test_code_it_after_the_specialty_check_s_stop(self):
        enc, rev, user = self.document()
        first, _fake = self.code_job(self.made(enc, rev, user))
        Round.objects.filter(pk=first.pk).update(state=Round.FAILED, failure_kind=state.SPECIALTY_STOP)
        jobs.retry(models.Encounter.objects.get(pk=enc.pk), user)  # "Code it": a person at the practice
        coded = jobs.latest_round(enc)
        self.assertEqual((coded.trigger, coded.specialty_check['person']['after']), (Round.RETRY, first.number))
        coded, fake = self.code_job(coded)
        self.assertEqual((jobs.round_anesthesia(coded), systems(fake)), (MODE, ANES))

    @ALL_ON
    def test_a_resume_reuses_the_paid_reader_and_sends_the_checker_of_the_round_s_own_mode(self):
        enc, round_ = self.stopped()
        fake = self.fake_for(round_)
        self.assertIsNotNone(jobs.resume(models.Encounter.objects.get(pk=enc.pk), self.user))
        round_, fake = self.code_job(round_, fake)
        self.assertEqual((fake.roles(), systems(fake)), (['checker'], ANES[1:]))
        reader_run = Run.objects.get(scope__round=str(round_.pk), purpose=jobs.READER)
        self.assertEqual(reader_run.request_body['system'], ANES[0])
        self.assertEqual(round_.reader_run_id, reader_run.pk)

    @ALL_AUTO
    def test_no_automatic_round_is_made_in_an_anesthesia_workspace(self):
        # S2's test made an automatic round here, from the answer step's found answer, and showed it was sent the
        # anesthesia pair; the answer step is never run in an anesthesia workspace now (R3-CLIN-2, the lead's D1057), so
        # none is made (amended on purpose): round 1 is sent the anesthesia pair alone, nothing searched
        enc, rev, user = self.document()
        first = self.made(enc, rev, user)
        fake = self.fake_for(first, answer_finder=f.succeeded(r.finder_message([r.found('q1')])),
                             answer_checker=f.succeeded(r.answer_checker_message([r.verdict('q1')])))
        first, fake = self.code_job(first, fake)
        self.assertEqual((fake.roles(), systems(fake)), (['reader', 'checker'], ANES))
        self.assertEqual((first.automatic_from_id, first.answer_result), (None, None))
        self.assertEqual(list(Round.objects.filter(encounter=enc).values_list('number', flat=True)), [1])


class AnswerStepOffTests(ModeCase):
    """S2's third clinical re-attack, R3-CLIN-2 (the lead's D1057; the rulings' Clarification 3): an anesthesia
    workspace's answer step is always off - studio.features.for_workspace gives it auto_answer 'off' whatever
    AUTO_ANSWER says - so the direction facts are only ever the office's answers, never read from the record (ruling
    R3 (e)). The lens's job-path probe J2 (verify-r3-clinical/test_probe_r3_jobs.py) kept as a regression test, with
    AUTO_ANSWER 'auto' and 'show': round 1 waits on the direction question, and the finder, were it asked, would read
    an answer to it from the record; no finder request is sent, no found answer kept and no automatic round made, the
    encounter awaits the office's answer and decisions.record refuses the waiting line. The control: a
    gastroenterology practice's round of the same answers runs the answer step as before. Synthetic values in the code
    shape, never coding advice."""

    READING = 'Dr. A medically directed one nurse anesthetist; one case; every condition met.'

    def fake(self):
        """Round 1 as ruling R3 (e) makes it - L1 waiting on the direction question, the checker agreeing - and a
        finder and an answer checker that would read that question's answer from the record."""
        item = {'code': TIME, 'units': None, 'modifiers': ['QK', 'P2'], 'status': 'needs_answer', 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': ['Q1'],
                'diagnosis_pointers': ['D1'], 'anesthesia': f.anesthesia(provider='anesthesiologist')}
        reader = f.reader_result([item], diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')],
                                 questions=[{'id': 'Q1', 'question': DIRECTION, 'affects': ['L1']}])
        review = {**r.review('L1', TIME, 'agree', status='needs_answer'), 'correct_units': None,
                  'correct_modifiers': ['QK', 'P2'], 'correct_diagnosis_pointers': ['D1'], 'question_ids': ['Q1']}
        checker = f.checker_result([review], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        found = r.found('q1', answer=self.READING, value='directed')
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))),
                           answer_finder=f.succeeded(r.finder_message([found])),
                           answer_checker=f.succeeded(r.answer_checker_message([r.verdict('q1')])))

    def coded(self, ws=None):
        """Round 1 of a new document of ``ws`` (the anesthesia practice by default) answered by fake(): (the encounter
        read again, the round, its member, the fake)."""
        enc, rev, user = self.document(ws)
        round_, fake = self.code_job(self.made(enc, rev, user), self.fake())
        return models.Encounter.objects.get(pk=enc.pk), round_, user, fake

    def test_j2_an_anesthesia_workspace_never_searches_the_record_whatever_auto_answer_says(self):
        # 'show' first: a round 'auto' would make is queued last, so no later subtest's job claims it
        for name, override in (('show', ALL_SHOW), ('auto', ALL_AUTO)):
            with self.subTest(auto_answer=name), override:
                workspace = models.Workspace.objects.select_related('category').get(pk=self.ws.pk)
                self.assertEqual(features.for_workspace(workspace), ('on', 'off'))
                enc, round_, user, fake = self.coded()
                # no finder request: the reader and the checker alone, sent the anesthesia pair
                self.assertEqual((jobs.round_anesthesia(round_), fake.roles(), systems(fake)),
                                 (MODE, ['reader', 'checker'], ANES))
                self.assertIsNone(round_.answer_result)
                self.assertFalse(models.FoundAnswer.objects.filter(round__encounter=enc).exists())
                self.assertEqual(list(Round.objects.filter(encounter=enc).values_list('number', flat=True)), [1])
                # the encounter awaits the office's answer, and the waiting line cannot be approved before it
                self.assertEqual([(row['line'], row['status']) for row in round_.codes], [('L1', 'needs_answer')])
                self.assertEqual([(q['text'], q['lines'], q['source']) for q in round_.questions],
                                 [(DIRECTION, ['L1'], 'reader')])
                self.assertEqual(enc.state, state.AWAITING_ANSWER)
                self.assertEqual(WaitingStaysWaitingThroughTheJobTests.approving(enc, user, round_, 'L1', TIME),
                                 (409, decisions.NOT_DECIDABLE['needs_answer']))
                self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())
                self.assertFalse(models.CodingAnswer.objects.filter(encounter=enc).exists())

    def test_the_control_a_gastroenterology_practice_s_round_runs_the_answer_step_as_before(self):
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        # 'show' first: the automatic round 'auto' makes is queued last, so no later subtest's job claims it
        for name, override, numbers in (('show', ALL_SHOW, [1]), ('auto', ALL_AUTO, [1, 2])):
            with self.subTest(auto_answer=name), override:
                workspace = models.Workspace.objects.select_related('category').get(pk=gi.pk)
                self.assertEqual(features.for_workspace(workspace), ('on', name))
                enc, round_, _user, fake = self.coded(gi)
                self.assertEqual((jobs.round_anesthesia(round_), fake.roles(), systems(fake)[:2]),
                                 (None, ['reader', 'checker', 'answer_finder', 'answer_checker'], DX))
                self.assertEqual(models.FoundAnswer.objects.filter(round=round_).count(), 1)
                # 'auto': the automatic round, made from the found answer; 'show': none
                self.assertEqual(list(Round.objects.filter(encounter=enc).values_list('number', flat=True)), numbers)


class SameModePairTests(ModeCase):
    """S2 (D-X-54's mixed pair): a round's reader and checker always come from the same mode - a paid reader a pass
    would reuse that was sent another mode's text fails the round before any checker is sent, both ways."""

    def resumed(self, enc, round_, system):
        """``round_``'s paid reader recorded as sent ``system``, then the round resumed and run: (the round read again,
        the fake, what was logged)."""
        run = Run.objects.get(scope__round=str(round_.pk), purpose=jobs.READER)
        Run.objects.filter(pk=run.pk).update(request_body={**run.request_body, 'system': system})
        self.assertIsNotNone(jobs.resume(models.Encounter.objects.get(pk=enc.pk), self.user))
        fake = self.fake_for(round_)
        with mock.patch.object(fable_client, 'coder', return_value=fake), \
                self.assertLogs('studio.jobs', level='ERROR') as logged:
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        return round_, fake, logged

    @ALL_ON
    def test_a_dx_reader_answer_is_never_paired_with_the_anesthesia_checker(self):
        enc, round_ = self.stopped()
        for system in (prompts.READER_SYSTEM_DX, prompts.READER_SYSTEM):
            with self.subTest(system=system[:40]):
                round_, fake, logged = self.resumed(enc, round_, system)
                self.assertEqual((round_.state, round_.failure_kind, fake.calls), (Round.FAILED, jobs.FAILED, []))
                self.assertIn("another mode's reader text", '\n'.join(logged.output))
                Round.objects.filter(pk=round_.pk).update(state=Round.CANCELLED, failure_kind='')

    @ALL_ON
    def test_a_reader_text_marked_for_the_prompt_cache_is_read_as_its_words(self):
        def marked(system):
            return [{'type': 'text', 'text': system, 'cache_control': dict(fable_client.CACHE_MARKER)}]
        for system, mixed in ((prompts.READER_SYSTEM_DX, True), (prompts.READER_SYSTEM_ANES, False)):
            with self.subTest(mixed=mixed):
                run = SimpleNamespace(request_body={'system': marked(system)})
                if mixed:
                    self.assertRaises(ValueError, jobs._same_mode, run, prompts.READER_SYSTEM_ANES, 'auto')
                else:
                    self.assertIsNone(jobs._same_mode(run, prompts.READER_SYSTEM_ANES, 'auto'))
                    self.assertRaises(ValueError, jobs._same_mode, run, prompts.READER_SYSTEM_DX, None)

    @ALL_ON
    def test_an_anesthesia_reader_answer_is_never_paired_with_a_dx_checker(self):
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        enc, rev, user = self.document(gi)
        round_ = self.made(enc, rev, user)

        def reader(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
            return f.succeeded(r.dx_reader_message(r.READER_DX))
        with mock.patch.object(fable_client, 'coder', return_value=f.FakeCoder(reader=reader)):
            jobs.run_job(jobs.claim_next())
        round_.refresh_from_db()
        self.user = user
        round_, fake, logged = self.resumed(enc, round_, prompts.READER_SYSTEM_ANES)
        self.assertEqual((round_.state, round_.failure_kind, fake.calls), (Round.FAILED, jobs.FAILED, []))

    @ALL_ON
    def test_every_other_round_s_reused_reader_is_read_as_before(self):
        # the control: a DX round whose paid reader was sent an older DX text, as a round of an earlier release's: its
        # Resume sends the DX checker, as it always has - nothing here reads it
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        enc, rev, user = self.document(gi)
        round_ = self.made(enc, rev, user)

        def reader(request):
            jobs.stop_encounter(models.Encounter.objects.get(pk=enc.pk), user)
            return f.succeeded(r.dx_reader_message(r.READER_DX))
        with mock.patch.object(fable_client, 'coder', return_value=f.FakeCoder(reader=reader)):
            jobs.run_job(jobs.claim_next())
        run = Run.objects.get(scope__round=str(round_.pk), purpose=jobs.READER)
        Run.objects.filter(pk=run.pk).update(request_body={**run.request_body, 'system': 'An older DX text.'})
        self.assertIsNotNone(jobs.resume(models.Encounter.objects.get(pk=enc.pk), user))
        round_.refresh_from_db()
        round_, fake = self.code_job(round_, self.fake_for(round_))
        self.assertEqual((fake.roles(), systems(fake)), (['checker'], [prompts.CHECKER_SYSTEM_DX]))


class SnapshotStatementTests(ModeCase):
    def test_the_snapshot_costs_no_statement_more(self):
        enc, _rev, _user = self.document()
        statements = {}
        for name, override in (('off', ALL_OFF), ('on', ALL_ON)):
            with override, CaptureQueriesContext(connection) as queries:
                snapshot = jobs.context_snapshot(enc)
            statements[name] = [query['sql'] for query in queries if 'SAVEPOINT' not in query['sql']]
            self.assertEqual(snapshot.get(KEY), MODE if name == 'on' else None)
        self.assertEqual(statements['on'], statements['off'])  # the mark read from the one read of the workspace
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        gi_enc = f.encounter(gi, f.member(gi), service_date='2026-10-05', insurance='medicare')
        with ALL_ON, CaptureQueriesContext(connection) as queries:
            self.assertNotIn(KEY, jobs.context_snapshot(gi_enc))
        self.assertEqual(len([query for query in queries if 'SAVEPOINT' not in query['sql']]), len(statements['on']))


class RoundAnesthesiaTests(SimpleTestCase):
    def test_the_round_s_own_context_alone_decides(self):
        cases = (
            ({'icd10': 'on', KEY: MODE}, MODE),
            ({'icd10': 'checker', KEY: MODE}, MODE),
            ({KEY: MODE}, None),  # no ICD-10 mode: coded as release 2 codes it
            ({'icd10': 'off', KEY: MODE}, None),
            ({'icd10': 'on', KEY: 'anesthesia@2'}, None),  # a mode this revision does not code
            ({'icd10': 'on', KEY: 'Anesthesia@1'}, None),
            ({'icd10': 'on', KEY: True}, None),
            ({'icd10': 'on', KEY: ['anesthesia@1']}, None),
            ({'icd10': 'on'}, None),
            ({}, None),
            (None, None),
            ('anesthesia@1', None),
        )
        for context, expected in cases:
            with self.subTest(context=context):
                self.assertEqual(jobs.round_anesthesia(SimpleNamespace(context=context)), expected)
        self.assertEqual((jobs.ANESTHESIA_KEY, jobs.ANESTHESIA_MODE, jobs.ANESTHESIA_MODES), (KEY, MODE, (MODE,)))


class NonObjectContextTests(ModeCase):
    """S2's fifth repair, R5BI-1 (the fifth re-attack's byte-identity lens): studio.jobs reads combine's ``answered``
    for every round, and read it as ``context.get('answers')`` on the round's stored context - so a round whose stored
    context is a JSON value that is not an object failed with an AttributeError, where main's _code reads that context
    only through prompts.practice_context, which reads a non-object as {}. Nothing writes such a context; the read now
    takes a non-object as {} too, so such a round is coded exactly as main codes it. The lens's probe
    (verify-r5-byte-identity/dj/test_probe_r5_context.py) kept as a regression test: a gastroenterology practice's round
    (ICD-10 off, release 2's path) coded to done, set back to cancelled - as a worker that stopped after both paid reads
    leaves it - its context hand-set to a value that is not an object, then resumed, both paid reads reused and nothing
    sent: done, its codes, questions and problems as they were. Synthetic values only."""

    NOT_AN_OBJECT = (['synthetic context that is not an object'], 'synthetic context that is not an object', 7, True)

    @ALL_OFF
    def test_a_resumed_round_whose_stored_context_is_not_an_object_is_coded_as_main_codes_it(self):
        for number, value in enumerate(self.NOT_AN_OBJECT, start=1):
            with self.subTest(context=value):
                ws = f.workspace(f'Synthetic GI practice {number}', slug=f.GI)
                user = f.member(ws)
                enc = f.encounter(ws, user, service_date='2026-11-02', insurance='medicare')
                jobs.start_round(enc, f.paste(enc, user), Round.UPLOAD, user)
                fake = f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                   checker=f.succeeded(r.checker_message(r.CHECKER)))
                with mock.patch.object(fable_client, 'coder', return_value=fake):
                    jobs.run_job(jobs.claim_next())
                round_ = jobs.latest_round(enc)
                self.assertEqual(round_.state, Round.DONE)
                self.assertNotIn(KEY, round_.context)  # a round of another category: never marked
                done = (json.dumps(round_.codes), json.dumps(round_.questions), json.dumps(round_.problems))
                Round.objects.filter(pk=round_.pk).update(state=Round.CANCELLED, finished_at=None, context=value)
                stored = Round.objects.get(pk=round_.pk)
                self.assertEqual(stored.context, value)
                self.assertEqual((jobs.round_anesthesia(stored), jobs.round_icd10(stored)), (None, None))
                self.assertIsNotNone(jobs.resume(models.Encounter.objects.get(pk=enc.pk), user))
                never = f.FakeCoder()
                with mock.patch.object(fable_client, 'coder', return_value=never):
                    job = jobs.run_job(jobs.claim_next())
                round_.refresh_from_db()
                self.assertEqual((round_.state, round_.failure_kind, job.state, len(never.calls)),
                                 (Round.DONE, '', models.Job.SUCCEEDED, 0))
                self.assertEqual((json.dumps(round_.codes), json.dumps(round_.questions), json.dumps(round_.problems)),
                                 done)



class MissingKeyThroughTheJobTests(ModeCase):
    """S2's eighth repair (the lead's D1096; the rulings' Clarification 7), through the shipped job path with the shared
    fake coder: an anesthesia round whose second check leaves out "diagnosis_reviews" - its sections still read exactly,
    no DXREVIEW written - reads its diagnoses as unread sections are, for the corrections and the citations as for the
    combination: no quote filed under a D or E line, the corrections told the sections are unread, every diagnosis line
    with SECTIONS_UNREAD, the gap in the problems. The same answer with the key present and empty files the reader's
    quote under D1 and reads its diagnoses as before. Synthetic data only; nothing is sent."""

    def round_with(self, checker):
        """A round of the anesthesia practice coded with READER_ANES and ``checker``: (the round, done; the call the job
        made to the diagnoses' second lookup, whose fifth argument is the sections' reading it gives the
        corrections)."""
        enc, rev, user = self.document()
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(r.READER_ANES)),
                           checker=f.succeeded(r.dx_checker_message(checker)))
        with mock.patch.object(jobs, '_diagnosis_fields', wraps=jobs._diagnosis_fields) as fields:
            round_, _fake = self.code_job(self.made(enc, rev, user), fake)
        self.assertEqual(fields.call_count, 1)
        return round_, fields.call_args

    def test_a_missing_diagnosis_key_leaves_the_diagnoses_unread_for_the_citations_and_the_corrections(self):
        with ALL_ON:
            missing, missing_call = self.round_with({key: value for key, value in r.CHECKER_ANES.items()
                                                     if key != 'diagnosis_reviews'})
            present, present_call = self.round_with({**r.CHECKER_ANES, 'diagnosis_reviews': []})
        self.assertEqual((jobs.round_anesthesia(missing), jobs.round_anesthesia(present)), (MODE, MODE))
        # the key absent: no quote under a D or E line, the corrections told the sections are unread, every diagnosis
        # line with SECTIONS_UNREAD, the gap named in the problems
        self.assertEqual([key for key in missing.citations if key[0] in 'DE'], [])
        self.assertIs(missing_call.args[4], False)
        self.assertTrue(missing.diagnoses)
        self.assertTrue(all(row['studio_reason'] == result.SECTIONS_UNREAD for row in missing.diagnoses))
        self.assertIn(result.GAP_KEY.format(answer="second check's", key='diagnosis_reviews', where=''),
                      missing.problems)
        # present and empty: the reader's quote under D1, the sections read, nothing held or named for a gap
        self.assertIn('D1', present.citations)
        self.assertIs(present_call.args[4], True)
        self.assertEqual([row.get('studio_reason') for row in present.codes + present.diagnoses
                          if row.get('studio_reason') in (result.SECTIONS_UNREAD, result.ANSWER_PART_UNREAD)], [])
        self.assertFalse([text for text in present.problems if 'final answer as written' in text])


class GapNeverErasesAReadableReviewThroughTheJobTests(ModeCase):
    """S2's ninth repair, R9-1 (the lead's D1103; the rulings' Clarification 8), through the shipped job path with the
    shared fake coder: the ninth re-attack's job probe (verify-r9/test_r9_job.py) kept as a regression test, with each
    of its disputes and cuts (tests/test_anesthesia_result.py: disputed_diagnosis_round, disputed_diagnosis_cuts). A
    reader's not_supported diagnosis D2 that a complete, placed review of the checker disputes - it disagrees and states
    correct_status ready (F1), it agrees and states correct_status ready (F1b), every D line held through a review
    placed nowhere (F1c) - is stored needs_review, and a member may approve or reject it, whichever of the five keys of
    the checker's diagnosis part the answer leaves out: in round 1 and in the answered round (round 1 answered whole,
    the office answering its direction question, round 2 coded with the gap). What the reader's exactly read answer
    contributes is as the eighth repair built it: no quote filed under a D or E line, the corrections told the sections
    are unread. F1c's review placed nowhere is given no section of its own in the reply, so the round's sections read
    exactly, as combine reads F1c (tests/test_anesthesia_result.py); written under the marker the shared builder gives
    it, which names no listed line, the sections cannot be read exactly (D-X-83), and D-X-134 keeps D2 not_supported in
    the complete answer and under each cut alike, as before. Synthetic data only; nothing is sent."""

    ANSWER = 'Dr. A personally performed it; no trainee.'

    @staticmethod
    def checker_message(reader, checker):
        """The checker's reply as tests.support.rounds.dx_checker_message writes it, but a diagnosis review that names
        none of the reader's D lines (F1c's, naming D9) given no section of its own - its final answer holds it."""
        listed = {f'D{number}' for number in range(1, len(reader['diagnoses']) + 1)}
        shown = {**checker, 'diagnosis_reviews': [item for item in checker['diagnosis_reviews']
                                                  if item.get('line') in listed]}
        return r.dx_checker_message(checker, sections=r.dx_checker_message(shown)['content'][1:-1])

    def run_with(self, round_, reader, checker, *, marked=False):
        """``round_`` (queued) coded by the shared fake answering ``reader`` and ``checker`` - the checker's reply
        written by checker_message, or with ``marked`` as the shared builder writes it, every diagnosis review under its
        own marker: (the round read again, done; the sections' reading the job gave the corrections - _diagnosis_fields'
        fifth argument)."""
        fake = f.FakeCoder(reader=f.succeeded(r.dx_reader_message(reader)),
                           checker=f.succeeded(r.dx_checker_message(checker) if marked
                                               else self.checker_message(reader, checker)))
        with mock.patch.object(jobs, '_diagnosis_fields', wraps=jobs._diagnosis_fields) as fields:
            round_, _fake = self.code_job(round_, fake)
        self.assertEqual(fields.call_count, 1)
        return round_, fields.call_args.args[4]

    def assert_to_a_person(self, round_, told, *, gap):
        """D2 stored needs_review, approve and reject allowed; with ``gap``, the corrections told the sections are
        unread, no quote under a D or E line and the gap named - without, the sections read and D1's quote filed."""
        self.assertEqual(jobs.round_anesthesia(round_), MODE)
        rows = {row['line']: row for row in round_.diagnoses}
        self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                         ('needs_review', ['approve', 'reject']))
        self.assertNotIn('ready', [row['status'] for row in round_.codes + round_.diagnoses] if gap else [])
        self.assertIs(told, not gap)
        self.assertEqual(bool([key for key in round_.citations if key[0] in 'DE']), not gap)
        self.assertEqual(bool([text for text in round_.problems if 'final answer as written' in text]), gap)

    @ALL_ON
    def test_f1_f1b_f1c_each_cut_d2_goes_to_a_person_in_round_one_and_the_answered_round(self):
        for dispute in DISPUTES:
            reader, checker = disputed_diagnosis_round(dispute)
            for name, cut in disputed_diagnosis_cuts(checker).items():
                with self.subTest(dispute=dispute, cut=name):
                    # round 1, coded with the gap (the eighth repair stored D2 not_supported, no action allowed)
                    enc, rev, user = self.document()
                    first, told = self.run_with(self.made(enc, rev, user), reader, cut)
                    self.assert_to_a_person(first, told, gap=True)
                    self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)
                    # the answered round: round 1 whole, its direction question answered, round 2 coded with the gap
                    enc, rev, user = self.document()
                    whole, told = self.run_with(self.made(enc, rev, user), reader, checker)
                    self.assert_to_a_person(whole, told, gap=False)
                    (asked,) = decisions.round_questions(whole)
                    second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user,
                                                      [(asked[0], self.ANSWER)])
                    second, told = self.run_with(second, reader, cut)
                    self.assertEqual((second.number, second.trigger, second.context['answers'][0]['answer']),
                                     (2, Round.ANSWERS, self.ANSWER))
                    self.assert_to_a_person(second, told, gap=True)

    @ALL_ON
    def test_f1c_under_a_marker_naming_no_line_the_sections_are_unread_and_d_x_134_reads_them_as_before(self):
        # the review placed nowhere written under the marker the shared builder gives it (DXREVIEW D9), which names no
        # listed line: the round's sections cannot be read exactly (D-X-83), the reader's own read exactly - so D2 stays
        # not_supported in the complete answer and under each cut alike (D-X-134: nothing offers a code no read
        # supports), never less review than the complete answer gives it
        reader, checker = disputed_diagnosis_round('F1c')
        for name, cut in (('complete', checker), *disputed_diagnosis_cuts(checker).items()):
            with self.subTest(cut=name):
                enc, rev, user = self.document()
                round_, told = self.run_with(self.made(enc, rev, user), reader, cut, marked=True)
                rows = {row['line']: row for row in round_.diagnoses}
                self.assertIs(told, False)
                self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                                 ('not_supported', []))


class SectionsReadPastTheGapsThroughTheJobTests(ModeCase):
    """S2's tenth repair, R10-1 (the lead's D1105; the rulings' Clarification 9), through the shipped job path with the
    shared fake coder: the tenth re-attack's job probe (verify-r10/test_r10_job.py) kept as a regression test, with each
    of the lens's cuts (tests/test_anesthesia_result.py: marker_cuts) - the missed diagnoses renamed, left out, written as
    text or as a number; E1's code left out or renamed; the missed codes renamed or left out - of a second check that
    also lists a missed code (with_missed_code), for F1 and F1b. Each reply is written as a coder writes it, every section
    under its own marker for the COMPLETE answer (written_whole; pair A's kept replies show the format), its final
    answer cut, so its analysis names the line the gap took away: that marker is the gap's, and studio.jobs reads the
    sections past it (result.round_reads). D2, the reader's not_supported diagnosis a complete, placed review disputes,
    is stored needs_review and a member may approve or reject it, in round 1 and in the answered round (round 1 answered
    whole, the office answering its direction question, round 2 coded with the gap), no line ready; the corrections and
    the citations take the same reading - a gap in the diagnosis part tells the corrections the sections are unread and
    files no quote under a D or E line, as the eighth repair built it; a gap in the code part (the missed codes) leaves
    the diagnoses read in full, the corrections told so and every D and E quote filed, the taken M1's under the
    document. The control: the same reply with one marker more, naming a line no gap took, leaves the sections unread
    and D-X-134 keeps D2 not_supported, as before. Synthetic data only; nothing is sent."""

    ANSWER = 'Dr. A personally performed it; no trainee.'

    def run_with(self, round_, reader, checker, cut, *, sections=None):
        """``round_`` (queued) coded by the shared fake answering ``reader`` and ``cut``, each reply written as a coder
        writes it for the complete answers ``reader`` and ``checker`` (``sections``: the checker's analysis blocks in
        their place): (the round read again, done; the sections' reading the job gave the corrections)."""
        reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
        if sections is not None:
            checker_message = r.dx_checker_message(cut, sections=sections)
        fake = f.FakeCoder(reader=f.succeeded(reader_message), checker=f.succeeded(checker_message))
        with mock.patch.object(jobs, '_diagnosis_fields', wraps=jobs._diagnosis_fields) as fields:
            round_, _fake = self.code_job(round_, fake)
        self.assertEqual(fields.call_count, 1)
        return round_, fields.call_args.args[4]

    def assert_to_a_person(self, round_, told, *, gap, code_part):
        """D2 stored needs_review, approve and reject allowed; with ``gap`` no line ready and the gap named; the
        corrections told the sections read, and D and E quotes filed, exactly when no gap is in the diagnosis part."""
        self.assertEqual(jobs.round_anesthesia(round_), MODE)
        rows = {row['line']: row for row in round_.diagnoses}
        self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                         ('needs_review', ['approve', 'reject']))
        read_in_full = not gap or code_part
        self.assertIs(told, read_in_full)
        self.assertEqual(sorted(key for key in round_.citations if key[0] in 'DE'),
                         ['D1', 'D2', 'E1'] if read_in_full else [])
        if gap:
            self.assertNotIn('ready', [row['status'] for row in round_.codes + round_.diagnoses])
            self.assertTrue([text for text in round_.problems if 'final answer as written' in text])
            # a code line's quotes as ever: the missed code's under M1, unless the gap took M1 away (its section then
            # cites under the document)
            self.assertEqual('M1' in round_.citations, not code_part)
        else:
            self.assertFalse([text for text in round_.problems if 'final answer as written' in text])

    @ALL_ON
    def test_r10_1_each_cut_d2_goes_to_a_person_in_round_one_and_the_answered_round(self):
        seen = set()
        for dispute in ('F1', 'F1b'):
            reader, base = disputed_diagnosis_round(dispute)
            checker = with_missed_code(base)
            for name, cut in marker_cuts(checker).items():
                code_part = name.startswith('missed_codes')
                seen.add(name)
                with self.subTest(dispute=dispute, cut=name):
                    # round 1, coded with the gap (the ninth repair stored D2 not_supported, no action allowed)
                    enc, rev, user = self.document()
                    first, told = self.run_with(self.made(enc, rev, user), reader, checker, cut)
                    self.assert_to_a_person(first, told, gap=True, code_part=code_part)
                    self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)
                    # the answered round: round 1 whole, its direction question answered, round 2 coded with the gap
                    enc, rev, user = self.document()
                    whole, told = self.run_with(self.made(enc, rev, user), reader, checker, checker)
                    self.assert_to_a_person(whole, told, gap=False, code_part=False)
                    (asked,) = decisions.round_questions(whole)
                    second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user,
                                                      [(asked[0], self.ANSWER)])
                    second, told = self.run_with(second, reader, checker, cut)
                    self.assertEqual((second.number, second.trigger, second.context['answers'][0]['answer']),
                                     (2, Round.ANSWERS, self.ANSWER))
                    self.assert_to_a_person(second, told, gap=True, code_part=code_part)
        self.assertEqual(seen, set(MARKER_CUTS))

    @ALL_ON
    def test_a_marker_naming_a_line_no_gap_took_leaves_the_sections_unread_as_before(self):
        # the control: the gap's marker beside one naming a line no gap took (DXREVIEW D7 - no listed line) - the
        # sections cannot be read exactly (D-X-83), the reader's own read exactly, so D-X-134 keeps D2 not_supported,
        # as before; the corrections told the sections are unread, no quote under a D or E line
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        cut = marker_cuts(checker)['missed_diagnoses renamed']
        blocks = list(r.dx_checker_message(checker)['content'][1:-1])
        at = next(number for number, block in enumerate(blocks) if block['text'].strip() == 'DXMISSED E1 K57.30')
        sections = blocks[:at] + [f.text_block('\nDXREVIEW D7 K63.5\n'), blocks[at + 1]] + blocks[at:]
        enc, rev, user = self.document()
        round_, told = self.run_with(self.made(enc, rev, user), reader, checker, cut, sections=sections)
        rows = {row['line']: row for row in round_.diagnoses}
        self.assertIs(told, False)
        self.assertEqual((rows['D2']['status'], decisions.allowed_actions(rows['D2'], None, True)),
                         ('not_supported', []))
        self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])


class ABrokenListLosesItsPlacesThroughTheJobTests(ModeCase):
    """S2's eleventh repair, R11-1 (the lead's D1108; the rulings' Clarification 10), through the shipped job path with
    the shared fake coder: the eleventh re-attack's reproduction (verify-r11/test_r11_repro.py, test_r11_shift.py)
    kept as a regression test. F1 with two and with three missed diagnoses (tests/test_anesthesia_result.py:
    with_missed_diagnoses) and the rich five-diagnosis fixture (rich_round), each checker's reply written as a coder
    writes it, every section under its own marker for the COMPLETE answer (written_whole), its final answer's missed
    diagnoses written as the four broken lists (broken_lists): [[E1, E2]], one item whose code is the list of every code,
    one text item naming every code, a leading item that is no object. D2 (rich: D3 and D4) is stored needs_review and
    a member may approve or reject it, as the complete answer gives them, in round 1 and in the answered round (round 1
    coded whole, every question it asks answered, round 2 coded with the cut); no line less review than the complete
    answer, none ready, the gap named, the corrections told the sections are unread and no quote filed under a D or E
    line, as for every gap in the diagnosis part. The same class for the missed codes cannot be shown: broken the same
    ways, the checker's answer is Unreadable and the round fails, as before. The reader's diagnoses broken the same
    ways: every diagnosis review is stored only on the D line holding its code, one that is not counted as placed
    nowhere on every D line (D-X-52), no line ready, no quote under a D or E line. Synthetic data only; nothing is
    sent."""

    ANSWER = 'Dr. A personally performed it; no trainee; every condition was met.'

    def run_with(self, round_, reader_message, checker_message):
        """``round_`` (queued) coded by the shared fake answering the two messages: (the round read again, done; the
        sections' reading the job gave the corrections - _diagnosis_fields' fifth argument)."""
        fake = f.FakeCoder(reader=f.succeeded(reader_message), checker=f.succeeded(checker_message))
        with mock.patch.object(jobs, '_diagnosis_fields', wraps=jobs._diagnosis_fields) as fields:
            round_, _fake = self.code_job(round_, fake)
        self.assertEqual(fields.call_count, 1)
        return round_, fields.call_args.args[4]

    def answered_round(self, reader, checker, messages):
        """Round 1 of a new document coded with the complete answers, every question it asks answered, then round 2
        coded with ``messages``: (round 2, the sections' reading the job gave its corrections)."""
        enc, rev, user = self.document()
        whole, _told = self.run_with(self.made(enc, rev, user), *written_whole(reader, checker))
        asked = decisions.round_questions(whole)
        self.assertTrue(asked)
        second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user,
                                          [(ident, self.ANSWER) for ident, _item in asked])
        second, told = self.run_with(second, *messages)
        self.assertEqual((second.number, second.trigger), (2, Round.ANSWERS))
        return second, told

    @staticmethod
    def stored(round_):
        return {row['line']: row for row in round_.codes + round_.diagnoses}

    @ALL_ON
    def test_r11_1_each_broken_list_d2_d3_d4_go_to_a_person_in_round_one_and_the_answered_round(self):
        seen = set()
        reader, base = disputed_diagnosis_round('F1')
        rich_reader, rich_checker = rich_round()
        rounds = [('F1 with 2 missed diagnoses', reader, with_missed_diagnoses(with_missed_code(base), 2), ('D2',)),
                  ('F1 with 3 missed diagnoses', reader, with_missed_diagnoses(with_missed_code(base), 3), ('D2',)),
                  ('rich', rich_reader, rich_checker, ('D3', 'D4'))]
        for name, reader_, checker_, disputed in rounds:
            # the complete answer, both rounds: the statuses each cut is held to, the disputed lines with a person
            enc, rev, user = self.document()
            first_whole, told = self.run_with(self.made(enc, rev, user), *written_whole(reader_, checker_))
            self.assertIs(told, True)
            second_whole, told = self.answered_round(reader_, checker_, written_whole(reader_, checker_))
            self.assertIs(told, True)
            complete = {1: self.stored(first_whole), 2: self.stored(second_whole)}
            for number, rows in complete.items():
                for label in disputed:
                    self.assertEqual((rows[label]['status'], decisions.allowed_actions(rows[label], None, True)),
                                     ('needs_review', ['approve', 'reject']), (name, number, label))
            for form, cut in broken_lists(checker_, 'missed_diagnoses').items():
                seen.add(form)
                with self.subTest(round=name, form=form):
                    messages = written_whole(reader_, checker_, cut_checker=cut)
                    enc, rev, user = self.document()
                    first, told_first = self.run_with(self.made(enc, rev, user), *messages)
                    self.assertEqual(models.Encounter.objects.get(pk=enc.pk).state, state.AWAITING_ANSWER)
                    second, told_second = self.answered_round(reader_, checker_, messages)
                    for number, round_, told in ((1, first, told_first), (2, second, told_second)):
                        rows = self.stored(round_)
                        self.assertEqual(jobs.round_anesthesia(round_), MODE)
                        for label in disputed:  # the tenth repair stored each not_supported, no action allowed
                            self.assertEqual((rows[label]['status'],
                                              decisions.allowed_actions(rows[label], None, True)),
                                             ('needs_review', ['approve', 'reject']), (number, label))
                        for label, row in rows.items():  # no line less review than the complete answer gives it
                            if label in complete[number]:
                                self.assertIn(row['status'], TOWARD[complete[number][label]['status']],
                                              (number, label))
                        self.assertNotIn('ready', [row['status'] for row in rows.values()])
                        self.assertIs(told, False)  # a gap in the diagnosis part: the corrections told so
                        self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])
                        self.assertTrue([text for text in round_.problems if 'final answer as written' in text])
        self.assertEqual(seen, set(BROKEN_LISTS))

    @ALL_ON
    def test_the_missed_codes_broken_the_same_ways_fail_the_round_unreadable_as_before(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_code(base)
        checker['missed_codes'].append({**json.loads(json.dumps(checker['missed_codes'][0])), 'code': '64447'})
        seen = set()
        for form, cut in broken_lists(checker, 'missed_codes').items():
            seen.add(form)
            with self.subTest(form=form):
                reader_message, checker_message = written_whole(reader, checker, cut_checker=cut)
                enc, rev, user = self.document()
                round_ = self.made(enc, rev, user)
                fake = f.FakeCoder(reader=f.succeeded(reader_message), checker=f.succeeded(checker_message))
                with mock.patch.object(fable_client, 'coder', return_value=fake):
                    jobs.run_job(jobs.claim_next())
                round_.refresh_from_db()
                self.assertEqual((round_.state, round_.failure_kind), (Round.FAILED, 'unreadable'))
                self.assertEqual((round_.codes, round_.diagnoses or []), ([], []))  # nothing stored, nothing read
        self.assertEqual(seen, set(BROKEN_LISTS))

    @ALL_ON
    def test_the_reader_s_diagnoses_broken_the_same_ways_place_each_review_on_its_own_code_alone(self):
        reader, base = disputed_diagnosis_round('F1')
        checker = with_missed_diagnoses(with_missed_code(base), 2)
        seen = set()
        for form, cut in broken_lists(reader, 'diagnoses').items():
            seen.add(form)
            with self.subTest(form=form):
                enc, rev, user = self.document()
                round_, told = self.run_with(self.made(enc, rev, user), *written_whole(reader, checker, cut_reader=cut))
                rows = self.stored(round_)
                own = {label: [review for review in checker['diagnosis_reviews'] if review['line'] == label
                               and review['code'] == row['code']] for label, row in rows.items() if label[0] == 'D'}
                unplaced = len(checker['diagnosis_reviews']) - sum(len(found) for found in own.values())
                self.assertGreater(unplaced, 0)
                for label, found in own.items():
                    self.assertEqual((rows[label]['second_check']['reviews'], rows[label]['second_check']['unplaced']),
                                     (len(found), unplaced), label)
                self.assertNotIn('ready', [row['status'] for row in rows.values()])
                self.assertIs(told, False)
                self.assertEqual([key for key in round_.citations if key[0] in 'DE'], [])
                self.assertTrue([text for text in round_.problems if 'final answer as written' in text])
        self.assertEqual(seen, set(BROKEN_LISTS))


class BlockDateThroughTheJobTests(ModeCase):
    """The anesthesia build's S5, item 1 (the plan's section 6: the block's date equals the round's date of service),
    through the shipped job path with the shared fake coder: studio.jobs gives combine the round's own date of
    service - the date a member corrected, else the one typed at upload (_lists_date, as its page reads it) - so a
    ready line whose block gives another date goes to needs_review with CPT Studio's sentence naming both dates, and
    one giving the round's date stays ready; a gastroenterology practice's round of the same answers reads no block.
    Round 1, a line of no time (the floor leaves it to the round's rules). Synthetic values in the code shape, never
    coding advice."""

    @staticmethod
    def fake(day):
        """A round-1 reader listing one ready line of no time whose block gives ``day``, agreed to exactly."""
        item = {'code': OTHER, 'units': 1, 'modifiers': [], 'status': 'ready', 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': [],
                'diagnosis_pointers': ['D1'],
                'anesthesia': f.anesthesia('separate', segments=(), minutes=None, date=day)}
        reader = f.reader_result([item], diagnoses=[f.diagnosis('Z12.11', 'ready', reason='Synthetic.')])
        review = {**r.review('L1', OTHER, 'agree'), 'correct_diagnosis_pointers': ['D1']}
        checker = f.checker_result([review], diagnosis_reviews=[f.dx_review('D1', 'Z12.11')])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def line(self, day, *, corrected=None, ws=None):
        """Round 1 of a new document (typed 2026-10-05; ``corrected`` the date a member corrected it to) coded with a
        block giving ``day``: (its one code row, the round)."""
        enc, rev, user = self.document(ws)
        if corrected is not None:
            enc.user_values = {**enc.user_values, 'service_date_corrected': corrected}
            enc.save(update_fields=['user_values'])
        round_, _fake = self.code_job(self.made(enc, rev, user), self.fake(day))
        (row,) = round_.codes
        return row, round_

    @ALL_ON
    def test_s5_a_block_dated_otherwise_than_the_round_holds_its_ready_line_and_the_round_s_date_reads_ready(self):
        row, round_ = self.line('2026-10-04')
        self.assertEqual(jobs.round_anesthesia(round_), MODE)
        self.assertEqual((row['status'], row['studio_reason']),
                         ('needs_review', result.DATE_NOT_THE_SERVICE_DATE.format(date='2026-10-04',
                                                                                 service='2026-10-05')))
        self.assertEqual((row['code'], row['units'], row['anesthesia']['date']), (OTHER, 1, '2026-10-04'))
        row, _round = self.line('2026-10-05')
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))

    @ALL_ON
    def test_s5_the_date_a_member_corrected_is_the_round_s_date_of_service(self):
        row, round_ = self.line('2026-10-04', corrected='2026-10-04')
        self.assertEqual(round_.context['service_date_corrected'], '2026-10-04')
        self.assertEqual((row['status'], row.get('studio_reason')), ('ready', None))
        row, _round = self.line('2026-10-05', corrected='2026-10-04')
        self.assertEqual((row['status'], row['studio_reason']),
                         ('needs_review', result.DATE_NOT_THE_SERVICE_DATE.format(date='2026-10-05',
                                                                                 service='2026-10-04')))

    @ALL_ON
    def test_s5_a_gastroenterology_practice_s_round_of_the_same_answers_reads_no_block(self):
        row, round_ = self.line('2026-10-04', ws=f.workspace('Synthetic digestive care', slug=f.GI))
        self.assertIsNone(jobs.round_anesthesia(round_))
        self.assertEqual((row['status'], row.get('studio_reason'), 'anesthesia' in row), ('ready', None, False))


class PartialAnswerThroughTheJobTests(ModeCase):
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1); the rulings' Clarification 11): the refutation's job-path
    probe (build/s8/clinical/test_zz_lens_an_clin_probe.py.txt, PartialAnswerReleasesTheFloorProbe) kept as a
    regression test, through the shipped job path, as installed (ICD-10 checker) and with ICD-10 on. Round 1 holds a
    nurse anesthetist's time line waiting; the office answers one question of it (decisions.record_answers takes any
    subset of a round's questions, as the page sends it), and the next round's reads list the line ready on its guessed
    pricing modifier, asking nothing, the checker agreeing. Case A (pair B's c15h shape): round 1 asks the direction
    facts and the missing end time, and the office answers the end time alone. Case B: round 1 asks a diagnosis question
    alone, the floor holding the line on CPT Studio's own question, and the office answers the diagnosis. In both the
    line waits - needs_answer, CPT Studio's reason saying why, CPT Studio's own question naming it -, the encounter
    awaits the office and decisions.record refuses its approval; the office answering every question releases it,
    as before. The previous round is the last one coded: past a failed round between them (Retry), the round the
    office answered. Synthetic values in the code shape, never coding advice."""

    CODE = '00840'
    DIRECTION = ("Who personally performed, directed or supervised the anesthesia, the most cases directed at once "
                 "across all patients and payers, whether every condition of medical direction was met, and any "
                 "trainee's part?")
    DIRECTION_A = 'The nurse anesthetist alone, with no anesthesiologist directing; no trainee.'
    END_Q = ('The anesthesia end box on the record is blank. At what exact time did anesthesia care end, from the '
             "anesthesia provider's own documentation?")
    END_A = "15:38, from the nurse anesthetist's signed addendum."
    DX_Q = 'The record states no diagnosis for this case: what was the reason for the procedure?'
    DX_A = 'Acute appendicitis.'

    @classmethod
    def coder(cls, status, *, questions=(), qids=(), dx_status='ready', dx_qids=(), segments=(('14:05', '15:38'),),
              minutes=93):
        """The reader lists L1 (the nurse anesthetist's time line, QZ P2) with ``status``, asking ``questions``; the
        checker agrees with it exactly and with D1."""
        block = f.anesthesia('time', provider='crna', segments=segments, minutes=minutes, mode='general',
                             physical_status='ASA 2')
        item = {'code': cls.CODE, 'units': None, 'modifiers': ['QZ', 'P2'], 'status': status, 'reason': 'Synthetic.',
                'evidence': [{'quote': 'removed by cold snare', 'page': 1}], 'question_ids': list(qids),
                'diagnosis_pointers': ['D1'], 'anesthesia': block}
        reader = f.reader_result([item], questions=list(questions), diagnoses=[
            f.diagnosis('Z12.11', dx_status, reason='Synthetic.', question_ids=dx_qids)])
        review = {**r.review('L1', cls.CODE, 'agree', status=status), 'correct_units': None,
                  'correct_modifiers': ['QZ', 'P2'], 'correct_diagnosis_pointers': ['D1'], 'question_ids': list(qids)}
        checker = f.checker_result([review], diagnosis_reviews=[
            f.dx_review('D1', 'Z12.11', status=dx_status, question_ids=dx_qids)])
        return f.FakeCoder(reader=f.succeeded(r.dx_reader_message(f.formed(reader, 'reader'))),
                           checker=f.succeeded(r.dx_checker_message(f.formed(checker, 'checker'))))

    def case_a_round_one(self):
        return self.coder('needs_answer', qids=('Q1', 'Q2'), segments=(), minutes=None,
                          questions=[{'id': 'Q1', 'question': self.DIRECTION, 'affects': ['L1']},
                                     {'id': 'Q2', 'question': self.END_Q, 'affects': ['L1']}])

    def case_b_round_one(self):
        return self.coder('ready', questions=[{'id': 'Q1', 'question': self.DX_Q, 'affects': ['D1']}],
                          dx_status='needs_answer', dx_qids=('Q1',))

    def answered_otherwise(self, round_one, answers):
        """Round 1 coded by ``round_one``; the office answers the questions ``answers`` gives ({text: answer}) and no
        other; the next round coded with the line ready, nothing asked: (the encounter read again, that round, its
        member, the texts it was sent)."""
        enc, rev, user = self.document()
        first, _fake = self.code_job(self.made(enc, rev, user), round_one)
        enc = models.Encounter.objects.get(pk=enc.pk)
        self.assertEqual([(row['line'], row['status']) for row in first.codes], [('L1', 'needs_answer')])
        self.assertEqual(enc.state, state.AWAITING_ANSWER)
        asked = {question['text']: ident for ident, question in decisions.round_questions(first)}
        second = decisions.record_answers(enc, user, [(asked[text], answer) for text, answer in answers.items()])
        self.assertEqual((second.number, second.trigger), (2, Round.ANSWERS))
        second, fake = self.code_job(second, self.coder('ready'))
        return models.Encounter.objects.get(pk=enc.pk), second, user, systems(fake)

    def assert_waits(self, enc, round_, user):
        """L1 needs the office's answer - its guessed pricing modifier never decidable -, CPT Studio's reason saying
        why and its own question naming it; the encounter awaits the office and no approval is recorded."""
        self.assertEqual([(row['line'], row['modifiers'], row['status']) for row in round_.codes],
                         [('L1', ['QZ', 'P2'], 'needs_answer')])
        self.assertEqual([row.get('studio_reason') for row in round_.codes], [result.DIRECTION_UNANSWERED])
        self.assertEqual([(q['text'], q['lines'], q['source']) for q in round_.questions],
                         [(result.UNASKED_QUESTION.format(code=self.CODE), ['L1'], 'studio')])
        self.assertEqual(enc.state, state.AWAITING_ANSWER)
        self.assertEqual(WaitingStaysWaitingThroughTheJobTests.approving(enc, user, round_, 'L1', self.CODE),
                         (409, decisions.NOT_DECIDABLE['needs_answer']))
        self.assertFalse(models.CodeDecision.objects.filter(encounter=enc).exists())

    def assert_released(self, enc, round_, user):
        self.assertEqual([(row['line'], row['status'], row.get('studio_reason')) for row in round_.codes],
                         [('L1', 'ready', None)])
        self.assertIsNone(WaitingStaysWaitingThroughTheJobTests.approving(enc, user, round_, 'L1', self.CODE))

    def case_a(self):
        enc, second, user, sent = self.answered_otherwise(self.case_a_round_one(), {self.END_Q: self.END_A})
        self.assertEqual((jobs.round_anesthesia(second), sent), (MODE, ANES))
        self.assertEqual([item['question'] for item in second.context['answers']], [self.END_Q])
        self.assert_waits(enc, second, user)
        # the control: the office answers both questions, and the same reads release the line, as before
        enc, second, user, _sent = self.answered_otherwise(self.case_a_round_one(), {self.DIRECTION: self.DIRECTION_A,
                                                                                     self.END_Q: self.END_A})
        self.assert_released(enc, second, user)

    def case_b(self):
        own = result.UNASKED_QUESTION.format(code=self.CODE)
        enc, second, user, _sent = self.answered_otherwise(self.case_b_round_one(), {self.DX_Q: self.DX_A})
        self.assert_waits(enc, second, user)
        enc, second, user, _sent = self.answered_otherwise(self.case_b_round_one(), {self.DX_Q: self.DX_A,
                                                                                     own: self.DIRECTION_A})
        self.assert_released(enc, second, user)

    @ALL_CHECKER
    def test_l1_clin_1_case_a_as_installed(self):
        self.case_a()

    @ALL_ON
    def test_l1_clin_1_case_a_with_icd10_on(self):
        self.case_a()

    @ALL_CHECKER
    def test_l1_clin_1_case_b_as_installed(self):
        self.case_b()

    @ALL_CHECKER
    def test_the_previous_round_is_the_last_one_coded_a_failed_round_between_them_read_past(self):
        enc, rev, user = self.document()
        first, _fake = self.code_job(self.made(enc, rev, user), self.case_a_round_one())
        asked = {question['text']: ident for ident, question in decisions.round_questions(first)}
        second = decisions.record_answers(models.Encounter.objects.get(pk=enc.pk), user,
                                          [(asked[self.END_Q], self.END_A)])
        unreadable = f.FakeCoder(reader=f.succeeded(f.message([f.text_block('No final answer was written.')])))
        with mock.patch.object(fable_client, 'coder', return_value=unreadable):
            jobs.run_job(jobs.claim_next())
        second.refresh_from_db()
        self.assertEqual((second.state, second.failure_kind), (Round.FAILED, 'unreadable'))
        third = decisions.retry(models.Encounter.objects.get(pk=enc.pk), user)
        self.assertEqual((third.number, third.trigger), (3, Round.RETRY))
        third, _fake = self.code_job(third, self.coder('ready'))
        self.assert_waits(models.Encounter.objects.get(pk=enc.pk), third, user)
