"""The day of service from the first two reads (the design of 2026-12-27; its tests 2 and 7): the two questions the
specialty check's reads A and B are asked of a document whose date of service nobody typed, and the reading of the
date's own answer (studio.fable.first_reading). Both long texts are pinned, by pins made from the design's words and not
from the module, and end with today's text of the read; the rest of each request is today's, and the referee's request
is today's whole. A reply that loses its form never mixes its two answers up: its date is read or there is none, its
verdict stands or its read is missing. Synthetic data only; no real AI call."""
import copy
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

from django.test import SimpleTestCase

from studio import dates
from studio.fable import client as fable_client
from studio.fable import first_reading as fr
from studio.fable import result as fable_result
from studio.fable import specialty as fs
from tests.support import coding as f
from tests.test_specialty_requests import ANESTHESIA_PRACTICE, GI_PRACTICE, ROOT, documents, git_blob_id, sha

PRACTICES = {'gi': GI_PRACTICE, 'anesthesia': ANESTHESIA_PRACTICE}
READS = (fs.TEXT, fs.PAGES)
# the module's git blob, pinned here alone; it moves only in the commit that changes the module
BLOBS = {'studio/fable/first_reading.py': 'f30007346d66e26e071a5077b213578b9e93c05a'}
# sha256 of the long text of read A (TEXT) and of read B (PAGES), for a GI practice and an anesthesia practice. Each
# ends with today's text of that read (tests/test_specialty_requests.py pins those), so a pin moves with it too
TEXT_PINS = {
    ('gi', fs.TEXT): 'bc9d0a65f3946783f8467bb4a2878d5e283e8d6101e9692ef9a7578fe8c95e3e',
    ('gi', fs.PAGES): 'd2bde11c78dc2c362f6797ace9d3aefab28b3582fc5a97bab45aa2421192e328',
    ('anesthesia', fs.TEXT): '4c19a1cb17c7ea94087750f15334f40bb7f83962a2024ed2e677126f62359d9c',
    ('anesthesia', fs.PAGES): 'fe00b7f4ae8e7ddc95eb0c687da6b93fba458782dc02f640a465f367f6254b9a',
}
WORDS = 'Date of service: 12/14/2026'
DATES = {fs.TEXT: {'date': '2026-12-14', 'quote': WORDS, 'page': 1},
         fs.PAGES: {'date': '2026-12-14', 'words': WORDS, 'page': 1, 'where': 'the first line',
                    'event': 'the office visit', 'this_encounter': True}}
VERDICT = f.specialty_result('ours', practice=f.GI)


class TextTests(SimpleTestCase):
    def test_both_long_texts_are_pinned_and_end_with_todays(self):
        measured, added = {}, {}
        for name, practice in PRACTICES.items():
            for purpose in READS:
                told = fr.instruction(practice, purpose=purpose)
                today = fs.instruction(practice, cite=purpose == fs.TEXT)
                with self.subTest(practice=name, read=purpose):
                    self.assertTrue(told.endswith(f'\n\n{today}'))
                measured[(name, purpose)] = sha(told)
                added.setdefault(purpose, set()).add(told.removesuffix(today))
        self.assertEqual(measured, TEXT_PINS)
        # what stands before today's text is one text for every practice, as long as the design counted it
        self.assertEqual({purpose: [len(text) for text in texts] for purpose, texts in added.items()},
                         {fs.TEXT: [1_640], fs.PAGES: [1_435]})

    def test_the_question_of_the_date_is_the_bulk_uploads_but_for_one_sentence(self):
        for purpose, question in ((fs.TEXT, dates.INSTRUCTION), (fs.PAGES, dates.VIEWER_INSTRUCTION)):
            with self.subTest(read=purpose):
                asked = fr.DATE_QUESTIONS[purpose]
                lines = zip(question.split('\n'), asked.split('\n'), strict=True)
                [(old, new)] = [(old, new) for old, new in lines if old != new]
                self.assertIn('as one JSON block and nothing after it:', old)
                self.assertIn('rite the answer to this question as one JSON block:', new)
                # one answer ends the reply, and it is the verdict's, asked for by today's text
                self.assertNotIn('nothing after it', asked)
                self.assertEqual(fr.instruction(GI_PRACTICE, purpose=purpose).replace('\n', ' ')
                                 .count('nothing after it'), 1)

    def test_the_form_asked_for_is_the_form_that_is_read(self):
        for purpose in READS:
            with self.subTest(read=purpose):
                asked = fr.DATE_QUESTIONS[purpose]
                [block] = fable_result._fenced_blocks(asked)
                self.assertEqual(set(json.loads(asked[block.body:block.end])), fr.KEYS[purpose])
                none = asked[asked.index('{"date": null'):asked.rindex('}') + 1]
                self.assertEqual(json.loads(none), dict.fromkeys(fr.KEYS[purpose]))
        # no answer is read as another: three answers, three sets of keys
        self.assertEqual(len({*map(frozenset, fr.KEYS.values()), frozenset(fs.KEYS)}), 3)


class RequestTests(SimpleTestCase):
    def test_everything_but_the_question_is_todays(self):
        for kind, document in documents().items():
            for name, practice in PRACTICES.items():
                for purpose in READS:
                    for given in ({'effort': 'high'}, {'effort': 'low', 'model': 'claude-opus-5-6'}):
                        with self.subTest(document=kind, practice=name, read=purpose, **given):
                            made = fr.request(document, purpose=purpose, practice=practice, **given)
                            today = fs.request(document, purpose=purpose, practice=practice, **given)
                            told = [copy.deepcopy(today.params), copy.deepcopy(today.stored)]
                            for body in told:
                                body['messages'][0]['content'][1]['text'] = fr.instruction(practice, purpose=purpose)
                            self.assertEqual([made.params, made.stored], told)
                            self.assertEqual(made.attempts, today.attempts)
                            # a request of its own, found again by its own identity and never by today's
                            self.assertEqual(made.sha256,
                                             hashlib.sha256(fable_client.canonical(made.stored)).hexdigest())
                            self.assertNotEqual(made.sha256, today.sha256)

    def test_the_referee_is_told_of_no_date(self):
        told = {'purpose': fs.REFEREE, 'practice': GI_PRACTICE, 'effort': 'high', 'model': 'claude-opus-5-6',
                'a': fs.Read(verdict='ours', practice_slug=f.GI), 'b': fs.Read(verdict='unsure')}
        for kind, document in documents().items():
            with self.subTest(document=kind):
                self.assertEqual(fr.request(document, **told), fs.request(document, **told))
        with self.assertRaises(ValueError):
            fr.request(document, purpose='reader', practice=GI_PRACTICE, effort='high')


class ModuleTests(SimpleTestCase):
    def test_importing_it_loads_no_django(self):  # nor the SDK: tests/test_web_process.py
        step = 'import sys, studio.fable.first_reading; print("django" in sys.modules)'
        done = subprocess.run([sys.executable, '-B', '-c', step], cwd=ROOT, env=dict(os.environ), capture_output=True,
                              check=True)
        self.assertEqual(done.stdout.decode().strip(), 'False')

    def test_the_modules_blob_is_pinned(self):
        for path, blob in BLOBS.items():
            with self.subTest(path=path):
                self.assertEqual(git_blob_id((ROOT / path).read_bytes()), blob)
        try:
            prefix = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--show-prefix'], capture_output=True,
                                    check=False)
        except FileNotFoundError:
            self.skipTest('no git here (the image has no .git); the file on disk is checked above')
        if prefix.returncode != 0 or prefix.stdout.decode().strip() != 'cpt-studio/':
            self.skipTest('not a git checkout of the repository; the file on disk is checked above')
        listed = subprocess.run(['git', '-C', str(ROOT), 'ls-tree', '--full-name', 'HEAD', '--', *BLOBS],
                                capture_output=True, check=True).stdout.decode()
        found = {line.split('\t', 1)[1].removeprefix('cpt-studio/'): line.split()[2] for line in listed.splitlines()}
        self.assertEqual(found, BLOBS)


def fence(value, *, closed=True) -> str:
    """``value`` - an object, or text as written - in a fenced block of its own."""
    return f'```json\n{value if isinstance(value, str) else json.dumps(value)}\n' + ('```\n' if closed else '')


def replies(purpose) -> dict:
    """{what became of a reply's form: (the reply, whether its date is read, whether its verdict stands)}."""
    day, written = DATES[purpose], json.dumps(DATES[purpose])
    date, verdict = f'It says: {WORDS}.\n{fence(day)}', f'\nAn office visit for reflux.\n{fence(VERDICT)}'
    other = DATES[fs.PAGES if purpose == fs.TEXT else fs.TEXT]
    return {
        'both, as asked': (date + verdict, True, True),
        'both, the last fence open': (date + fence(VERDICT, closed=False), True, True),
        'a third block between them': (date + fence({'names': []}) + verdict, True, True),
        # a slip in the date is no date, and never touches the verdict
        'no date block': (verdict, False, True),
        'the date outside a fence': (written + verdict, False, True),
        'a date block cut short': (fence(written[:-9]) + verdict, False, True),
        'a date block with a comma too many': (fence(f'{written[:-1]},}}') + verdict, False, True),
        'a date block with its date twice': (fence('{"date": "2026-12-10", ' + written[1:]) + verdict, False, True),
        'the date block twice': (date + date + verdict, False, True),
        'two date blocks of two dates': (date + fence({**day, 'date': '2026-12-10'}) + verdict, False, True),
        'a key more': (fence({**day, 'sure': True}) + verdict, False, True),
        'a key less': (fence({key: value for key, value in day.items() if key != 'page'}) + verdict, False, True),
        "the other read's keys": (fence(other) + verdict, False, True),
        'the date block in a list': (fence([day]) + verdict, False, True),
        # a reply that does not end with the verdict's own block gives no verdict: the read is missing
        'the date block last': (verdict + date, True, False),
        'the date block last, its fence open': (verdict + fence(day, closed=False), True, False),
        'the date last, outside a fence': (verdict + written, False, False),
        'the date block first, its fence open': (fence(day, closed=False) + verdict, False, False),
        'one block for both': (fence({**day, **VERDICT}), False, False),
        'one block for both, each its own object': (fence(f'{written}\n{json.dumps(VERDICT)}'), False, False),
    }


class ReplyTests(SimpleTestCase):
    def test_the_date_is_read_or_there_is_none_and_the_verdict_stands_or_its_read_is_missing(self):
        document = documents()['pdf']
        for purpose, read in ((fs.TEXT, dates.read_answer), (fs.PAGES, dates.read_view)):
            shown = fs.variant(document, citations=purpose == fs.TEXT)
            for name, (reply, dated, judged) in replies(purpose).items():
                with self.subTest(read=purpose, reply=name):
                    message = f.message([f.text_block(reply)])
                    self.assertEqual(read(fr.date_block(message, purpose)), DATES[purpose] if dated else {})
                    found = fs.read_answer(message, purpose=purpose, practice_slugs=[f.GI], document=shown)
                    self.assertEqual((found.verdict, found.practice_slug, found.why),
                                     (fs.OURS, f.GI, '') if judged else (None, None, fs.SHAPE))

    def test_a_read_that_found_no_date_says_so_in_the_same_form(self):
        for purpose, read in ((fs.TEXT, dates.read_answer), (fs.PAGES, dates.read_view)):
            with self.subTest(read=purpose):
                none = dict.fromkeys(fr.KEYS[purpose])
                message = f.message([f.text_block(fence(none) + fence(VERDICT))])
                self.assertEqual(read(fr.date_block(message, purpose)), none)

    def test_the_dates_own_guards_take_the_block_with_the_citations_of_the_whole_reply(self):
        day = dt.date(2027, 1, 5)

        def settled(citations):
            said = f.message([f.text_block('It says: '), f.text_block(WORDS, citations),
                              f.text_block(f'.\n{fence(DATES[fs.TEXT])}{fence(VERDICT)}')])
            seen = f.message([f.text_block(fence(DATES[fs.PAGES]) + fence(VERDICT))])
            first = dates.verify(dates.read_answer(fr.date_block(said, fs.TEXT)), said, {}, today=day)
            second = dates.check_view(dates.read_view(fr.date_block(seen, fs.PAGES)), {}, today=day)
            return dates.agreed(first, second, today=day, uploaded=day), first['reason']
        self.assertEqual(settled([f.specialty_citation(f'{WORDS} Provider: A. Synthetic, MD')]), ('2026-12-14', None))
        self.assertEqual(settled(None), (None, 'quote_not_found'))  # the model's own words prove nothing
