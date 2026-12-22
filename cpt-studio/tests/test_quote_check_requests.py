"""Release 4.7 (R47-1, R47-2, R47-6; the build plan's 3.2, 3.3 and 8): the quote check's request and its reading of a
reply (studio.fable.quotecheck). The request is the coder's own shape (model, max_tokens, the server-side fallbacks, the
effort) over the coder's own document block, titled 'Document' with citations off - the file name never reaches it, and
the API reads each page as its image - and carries the coding review's own quotes and their pages, and nothing else.
Its system text and instruction are composed of fixed parts, checked here (each part once, the four answer words once
in the system text and once in the answer's form, no code's shape, no list of words or codes, a first paragraph no
other send's) and pinned (measured twice at build), as is a request's identity over a synthetic drawn-text PDF; its
blob is pinned in this file's own one-row table (never RELEASE_3_BLOBS). Every arm of the reply's reading gives
not_read for the quotes it touches and never raises. Release 5.1 (R51-2, R51-3): the same request also asks where each
quote found on its page is, and a box is read apart from the answers (place, read_places): one that is no place changes
nothing. Synthetic data only; no real AI call."""
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from studio import jobs, models
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import quotecheck as fq
from studio.fable import result as fable_result
from studio.fable import specialty as fs
from tests.support import coding as f
from tests.support import pdf_corpus as corpus

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'studio' / 'fable' / 'quotecheck.py'
# the module's git blob, pinned here alone; it moves only in the commit that changes the module
# (the bench patch, 2026-12-20: request() takes the caller's model, settings.MODEL_QUOTE_CHECK - the coder's by
# default, so no request's bytes move; it was 4bb5582a)
# (release 5.1, 2026-12-22, R51-2 and R51-3: the instruction asks for each found quote's place - _PLACE and the form's
# "box" - and place and read_places read it; it was cd78daaa)
BLOBS = {'studio/fable/quotecheck.py': '52529f0f9a53beb92fdd802c457a4bfbff946ee3'}
# the quotes every pin below is measured over: two on page 2 (one with a line break and a soft hyphen as the coding
# review wrote it), one on page 3 with typographic marks and an accent, and one repeated with other spacing, sent once
FIXED = (('Polyp removed by cold\nsnare from the sig-­moid colon.', 2),
         ('No bleeding at the end of the procedure.', 2),
         ('Impression: “one 6 mm polyp”; café au lait spot noted.', 3),
         ('No   bleeding at the end of the procedure.', 2))
# sha256 of the system text, and of the instruction for FIXED. Release 5.1 (R51-2) moved the instruction alone, by the
# place it asks for (it was 86b795b0): the system text, with the four answers and their definitions, is release 4.7's
TEXT_PINS = {'SYSTEM': 'a3c37ec6c024956a8d298866c012398b06105006f880db51b18d811450b8b49f',
             ('instruction', 'fixed'): '8f2c5ae5d4fbd1a3a6def9a3ce36d028da04d2b1749bcd91ca180d944f3eac62'}
# the request's identity (its sha256) over the drawn-text PDF (DRAWN, below) and FIXED, at the effort 'high'; release
# 5.1's instruction moved it (it was e3918a49), so a reading an earlier release paid for is of another request
IDENTITY_PINS = {('drawn', 'fixed', 'high'): 'e3bb1d9af09d9a8b237cf6e95ef5f0aa7230f2e59b9ff983cbad7dceb276b5b3'}


# release 5.1 (R51-3): every box that is no place, by what is wrong with it
NO_PLACES = {
    'missing': None, 'a word': '62 101 938 124', 'an object': {'left': 62, 'top': 101, 'right': 938, 'bottom': 124},
    'a number': 62, 'empty': [], 'three numbers': [62, 101, 938], 'five numbers': [62, 101, 938, 124, 5],
    'a fraction': [62.5, 101, 938, 124], 'a whole float': [62.0, 101, 938, 124], 'a number as text': ['62', 101, 938, 124],
    'a null edge': [62, 101, None, 124], 'a bool': [False, 101, True, 124], 'a nested list': [[62], 101, 938, 124],
    'below 0': [-1, 101, 938, 124], 'beyond the right edge': [62, 101, 1001, 124],
    'beyond the bottom': [62, 990, 938, 1001], 'far beyond': [62, 101, 10 ** 30, 124],
    'left is right': [500, 101, 500, 124], 'left after right': [938, 101, 62, 124],
    'top is bottom': [62, 124, 938, 124], 'top below bottom': [62, 124, 938, 101],
    'taller than half the page': [0, 0, 1000, 501], 'the whole page': [0, 0, 1000, 1000],
    'tall, and wider than a line': [300, 91, 401, 675]}


def sha(text) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def drawn_pdf() -> bytes:
    """A synthetic one-page PDF whose words are drawn shapes - 1,200 small filled paths and no text operator: the
    page check's drawn_text - written as crafted bytes, so its sha256 never moves (reportlab stamps a date)."""
    shapes = b''.join(b'%d %d m %d %d l %d %d l h f\n' % (40 + (n % 90) * 6, 740 - (n // 90) * 12,
                                                          42 + (n % 90) * 6, 746 - (n // 90) * 12,
                                                          44 + (n % 90) * 6, 740 - (n // 90) * 12)
                      for n in range(1200))
    return corpus.one_page(shapes)


DRAWN = drawn_pdf()


def pdf_document(data=DRAWN, name='synthetic-drawn-note.pdf'):
    return fable_document._pdf_document('pdf', name, data, hashlib.sha256(data).hexdigest())


def fixed_items():
    return fq.items(FIXED)


def instruction_of(request) -> str:
    return request.stored['messages'][0]['content'][1]['text']


def block_of(request) -> dict:
    return request.stored['messages'][0]['content'][0]


def reply(result, *, before='I looked at each page.', after=''):
    """A reply's message: its prose, then the fenced JSON (``result``: an object, or text as written) and ``after``."""
    body = result if isinstance(result, str) else f.fenced(result)
    return f.message([f.text_block(f'{before}\n'), f.text_block(body + after)])


class RequestShapeTests(SimpleTestCase):
    def test_the_request_is_the_coders_shape_over_its_own_document_titled_document_without_citations(self):
        document = pdf_document()
        sent, _ids = fixed_items()
        coder = fable_client.build_request(system='coder', document=document, instruction='x',
                                           effort=settings.CODING_EFFORT)
        made = fq.request(document, sent=sent, effort=settings.QUOTE_CHECK_EFFORT)
        params = made.params
        self.assertEqual((params['model'], params['max_tokens'], params['output_config'], params['betas'],
                          params['fallbacks']),
                         ('claude-fable-5-2', 96_000, {'effort': settings.QUOTE_CHECK_EFFORT},
                          ['server-side-fallback-2026-07-01'], 'default'))
        self.assertEqual(set(params), set(coder.params))
        self.assertEqual(made.attempts, coder.attempts)
        self.assertEqual(params['system'], fq.SYSTEM)
        block = block_of(made)
        self.assertEqual(block['source'], block_of(coder)['source'])  # the coder's own stored source: the whole PDF
        self.assertEqual(params['messages'][0]['content'][0]['source'], coder.params['messages'][0]['content'][0]['source'])
        self.assertEqual((block['title'], 'citations' in block), ('Document', False))
        self.assertEqual(len(params['messages']), 1)
        self.assertEqual(len(params['messages'][0]['content']), 2)  # the document, then the instruction: nothing else
        # the coder's own document is never changed by the variant
        self.assertEqual((document.title, document.block['citations']), ('synthetic-drawn-note.pdf', {'enabled': True}))
        self.assertEqual(settings.QUOTE_CHECK_EFFORT, settings.CODING_EFFORT)  # the coder's effort by default

    @override_settings(QUOTE_CHECK_EFFORT='low')
    def test_the_effort_is_its_own_setting(self):
        made = fq.request(pdf_document(), sent=fixed_items()[0], effort=settings.QUOTE_CHECK_EFFORT)
        self.assertEqual(made.params['output_config'], {'effort': 'low'})

    def test_a_request_asks_about_at_least_one_quotation(self):
        with self.assertRaises(ValueError):
            fq.request(pdf_document(), sent=[], effort='high')


class PinnedTests(SimpleTestCase):
    def test_the_texts_are_pinned(self):
        measured = {'SYSTEM': sha(fq.SYSTEM), ('instruction', 'fixed'): sha(fq.instruction(fixed_items()[0]))}
        self.assertEqual(measured, TEXT_PINS)

    def test_the_request_identity_is_pinned(self):
        self.assertEqual(settings.QUOTE_CHECK_EFFORT, 'high')  # the effort every pin here was measured at
        measured = {('drawn', 'fixed', 'high'): fq.request(pdf_document(), sent=fixed_items()[0], effort='high').sha256}
        self.assertEqual(measured, IDENTITY_PINS)
        # the file name never moves it: the block is retitled 'Document'
        other = fq.request(pdf_document(name='zqother-name.pdf'), sent=fixed_items()[0], effort='high')
        self.assertEqual(other.sha256, IDENTITY_PINS[('drawn', 'fixed', 'high')])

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


class CompositionTests(SimpleTestCase):
    """The build plan's 3.2: the texts are constants, so a failure here breaks the build, never a live round."""

    PARTS = {'SYSTEM': ('_ROLE', '_ANSWERS', '_DATA'), 'instruction': ('_LISTED', '_PLACE', '_FORM')}

    def test_each_part_occurs_exactly_once_in_its_text(self):
        made = fq.instruction(fixed_items()[0])
        self.assertEqual(fq.SYSTEM, '\n\n'.join((fq._ROLE, fq._ANSWERS, fq._DATA)))
        for text, parts in ((fq.SYSTEM, self.PARTS['SYSTEM']), (made, self.PARTS['instruction'])):
            for name in parts:
                with self.subTest(part=name):
                    self.assertEqual(text.count(getattr(fq, name)), 1)
        self.assertEqual(made.count('Read page'), 1)
        self.assertEqual(made.count(' of the document as printed.'), 1)

    def test_each_answer_word_occurs_once_in_the_answers_and_once_in_the_form(self):
        for word in fq.ANSWERS:
            with self.subTest(word=word):
                self.assertEqual(fq._ANSWERS.count(f'"{word}"'), 1)
                self.assertEqual(fq._FORM.count(f'"{word}"'), 1)
                self.assertEqual(fq.SYSTEM.count(f'"{word}"'), 1)  # its plain word may name it in prose too
                self.assertNotIn(f'"{word}"', fq._PLACE)
        self.assertNotIn(fq.NOT_READ, fq.SYSTEM + fq._PLACE + fq._FORM)  # no answer Fable gives: code's own word

    def test_the_place_is_asked_for_in_the_instruction_alone_by_the_rule_code_reads_it_by(self):
        # release 5.1 (R51-2): the words name the box, its four edges in the order place() reads them and its scale
        edges = '[left, top, right, bottom]'
        self.assertEqual((fq._PLACE.count(edges), fq._FORM.count(f'"box": {edges} | null')), (1, 1))
        self.assertIn(f'whole numbers from 0 to {fq.PLACE_SCALE}', fq._PLACE)
        self.assertNotIn('box', fq.SYSTEM + fq._LISTED + fq._READ)
        self.assertIn(f'\n\n{fq._PLACE}\n\n{fq._FORM}', fq.instruction(fixed_items()[0]))

    def test_no_code_shape_in_any_fixed_text(self):
        shape = re.compile(fable_result._CODE_SHAPE)
        dx = re.compile(r'\b[A-Z][0-9]{2}(?:\.[0-9A-Z]{1,4})?\b')  # an ICD-10-CM code's shape
        for name in ('_ROLE', '_ANSWERS', '_DATA', '_LISTED', '_READ', '_PLACE', '_FORM'):
            text = getattr(fq, name)
            with self.subTest(part=name):
                self.assertIsNone(shape.search(text))
                self.assertIsNone(dx.search(text))

    def test_the_first_paragraph_is_no_other_sends(self):
        firsts = {text.split('\n\n')[0]: role for text, role in f.systems().items()}
        self.assertEqual(firsts.get(fq._ROLE), f.QUOTE_CHECK_ROLE)
        self.assertEqual(sum(1 for first in firsts if first == fq._ROLE), 1)
        self.assertEqual(f.role_of(fq.SYSTEM), f.QUOTE_CHECK_ROLE)

    def test_no_word_list_and_no_code_list(self):
        tree = ast.parse(MODULE.read_text(encoding='utf-8'))
        declared = {'PURPOSES', 'RUN_LABELS', 'ANSWERS', 'ON_THE_PAGE', 'WORST_FIRST'}  # READINGS adds one word
        found = set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Tuple, ast.List, ast.Set, ast.Dict)):
                names = [target.id for target in node.targets if isinstance(target, ast.Name)]
                found.update(names)
        self.assertEqual(found - {'AS_WRITTEN', 'QUOTE_CHARS'}, declared)  # the tuple-unpacking lines aside
        self.assertFalse(any(isinstance(node, (ast.Import, ast.ImportFrom)) and any(alias.name == 're'
                                                                                     for alias in node.names)
                             for node in ast.walk(tree)))


class ItemTests(SimpleTestCase):
    def test_each_key_is_sent_once_at_its_first_appearance_under_ids_in_order(self):
        sent, ids = fixed_items()
        self.assertEqual([item['id'] for item in sent], ['Q1', 'Q2', 'Q3'])
        self.assertEqual([item['page'] for item in sent], [2, 2, 3])
        self.assertEqual(sent[0]['quotation'], FIXED[0][0])  # the coding review's own words as stored
        self.assertEqual(ids[fq.key(*FIXED[3])], 'Q2')  # other spacing: the same key, sent once
        self.assertEqual(len(ids), 3)
        # the same words on another page are another quote
        again, named = fq.items([('Same words.', 1), ('Same words.', 2)])
        self.assertEqual([(item['id'], item['page']) for item in again], [('Q1', 1), ('Q2', 2)])

    def test_the_caps_and_the_encoding_guard_read_not_read(self):
        long_one = 'x' * (fq.QUOTE_CHARS + 1)
        quotes = [('kept', 1), (long_one, 1), ('lone \ud800 surrogate', 1), ('a NUL \x00 here', 1),
                  ('x' * fq.QUOTE_CHARS, 1)]
        sent, ids = fq.items(quotes)
        self.assertEqual([item['quotation'] for item in sent], ['kept', 'x' * fq.QUOTE_CHARS])
        self.assertIsNone(ids[fq.key(long_one, 1)])
        self.assertIsNone(ids[fq.key('lone \ud800 surrogate', 1)])
        self.assertIsNone(ids[fq.key('a NUL \x00 here', 1)])
        many = [(f'quote {n}', 1) for n in range(fq.QUOTES_MAX + 3)]
        sent, ids = fq.items(many)
        self.assertEqual(len(sent), fq.QUOTES_MAX)
        self.assertEqual(sum(1 for ident in ids.values() if ident is None), 3)
        self.assertEqual(sent[-1]['id'], f'Q{fq.QUOTES_MAX}')
        # an unsendable quote takes no id, so the ids stay dense
        sent, _ids = fq.items([('a NUL \x00 here', 1), ('kept', 2)])
        self.assertEqual([(item['id'], item['quotation']) for item in sent], [('Q1', 'kept')])
        # every request it builds can be stored and hashed
        made = fq.request(pdf_document(), sent=fq.items(quotes)[0], effort='high')
        self.assertEqual(hashlib.sha256(fable_client.canonical(made.stored)).hexdigest(), made.sha256)

    def test_the_instruction_names_the_pages_and_the_quotes_and_nothing_else(self):
        made = fq.instruction(fixed_items()[0])
        listed = json.loads(made[len(fq._LISTED):made.index('\n\nRead ')])
        self.assertEqual(listed, [{'id': item['id'], 'page': item['page'], 'quotation': item['quotation']}
                                  for item in fixed_items()[0]])
        self.assertIn('\n\nRead pages 2 and 3 of the document as printed.\n\n', made)
        self.assertIn('Read page 4 of', fq.instruction(fq.items([('One.', 4)])[0]))
        self.assertIn('Read pages 1–3 of', fq.instruction(fq.items([('a', 3), ('b', 1), ('c', 2)])[0]))
        self.assertTrue(made.endswith(fq._FORM))


class ReadReplyTests(SimpleTestCase):
    IDS = ['Q1', 'Q2', 'Q3']

    def read(self, message):
        return fq.read_reply(message, self.IDS)

    def assertAllUnread(self, found, why=fq.REPLY):
        self.assertEqual(found, ({ident: fq.NOT_READ for ident in self.IDS}, why))

    def test_a_well_formed_reply(self):
        message = reply({'quotations': [{'id': 'Q1', 'answer': 'as_written'}, {'id': 'Q2', 'answer': 'other_words'},
                                        {'id': 'Q3', 'answer': 'not_on_page'}]})
        self.assertEqual(self.read(message), ({'Q1': 'as_written', 'Q2': 'other_words', 'Q3': 'not_on_page'}, ''))

    def test_every_arm_reads_not_read_and_never_raises(self):
        good = {'quotations': [{'id': 'Q1', 'answer': 'as_written'}]}
        for name, message in (
                ('no fence', f.message([f.text_block(json.dumps(good))])),
                ('text after the fence', reply(good, after='\nOne more thing.')),
                ('not an object', reply([good])),
                ('no quotations', reply({'answers': good['quotations']})),
                ('quotations not a list', reply({'quotations': {'id': 'Q1', 'answer': 'as_written'}})),
                ('a repeated key', reply('\n\n```json\n{"quotations": [], "quotations": []}\n```\n')),
                ('no message', None), ('not a message', 'a string'), ('no content', {'content': None}),
                ('an empty reply', f.message([]))):
            with self.subTest(arm=name):
                self.assertAllUnread(self.read(message))

    def test_items_answers_and_ids(self):
        message = reply({'quotations': [
            'Q1', ['Q2'], {'id': 'Q9', 'answer': 'as_written'},  # not objects; an id never asked
            {'id': 'Q1', 'answer': 'as_written', 'note': 'extra key, ignored'},
            {'id': 'Q2', 'answer': 'maybe'},  # a word outside the four
            {'id': 'Q3', 'answer': 'as_written'}, {'id': 'Q3', 'answer': 'as_written'}]})  # answered twice
        self.assertEqual(self.read(message), ({'Q1': 'as_written', 'Q2': 'not_read', 'Q3': 'not_read'}, ''))
        self.assertEqual(self.read(reply({'quotations': []})),
                         ({ident: fq.NOT_READ for ident in self.IDS}, ''))  # an empty list: none answered
        self.assertEqual(self.read(reply({'quotations': [{'id': 'Q2', 'answer': 'unreadable'}]})),
                         ({'Q1': 'not_read', 'Q2': 'unreadable', 'Q3': 'not_read'}, ''))  # never answered
        self.assertEqual(self.read(reply({'quotations': [{'id': 1, 'answer': 'as_written'},
                                                         {'answer': 'as_written'}]})),
                         ({ident: fq.NOT_READ for ident in self.IDS}, ''))

    def test_the_last_fenced_block_is_the_answer_and_the_prose_is_never_read(self):
        early = f.fenced({'quotations': [{'id': 'Q1', 'answer': 'not_on_page'}]})
        message = reply({'quotations': [{'id': 'Q1', 'answer': 'as_written'}]},
                        before=f'Q1 is "as_written"? No: {early} I read again.')
        self.assertEqual(self.read(message)[0]['Q1'], 'as_written')
        # prose naming answers, with no final block, gives none
        self.assertAllUnread(self.read(f.message([f.text_block('Q1: as_written. Q2: as_written. Q3: as_written.')])))

    def test_a_reply_of_96000_tokens(self):
        prose = ('The page shows the words where the quotation says they are. ' * 6000)  # about 96,000 tokens
        message = reply({'quotations': [{'id': ident, 'answer': 'as_written'} for ident in self.IDS]}, before=prose)
        self.assertEqual(self.read(message), ({ident: 'as_written' for ident in self.IDS}, ''))
        self.assertAllUnread(self.read(f.message([f.text_block(prose)])))

    def test_a_reply_with_boxes_gives_the_same_answers_and_its_places(self):
        # release 5.1 (R51-2): one box for each quote found on its page, null for the others; the answers are read as a
        # reply with no box is read
        message = reply({'quotations': [{'id': 'Q1', 'answer': 'as_written', 'box': [62, 101, 938, 124]},
                                        {'id': 'Q2', 'answer': 'other_words', 'box': [0, 0, 1000, 500]},
                                        {'id': 'Q3', 'answer': 'not_on_page', 'box': None}]})
        answers, why = self.read(message)
        self.assertEqual((answers, why), ({'Q1': 'as_written', 'Q2': 'other_words', 'Q3': 'not_on_page'}, ''))
        self.assertEqual(fq.read_places(message, answers), {'Q1': [62, 101, 938, 124], 'Q2': [0, 0, 1000, 500]})
        # a reply in the earlier form gives no place; nor does one that cannot be read
        self.assertEqual(fq.read_places(reply({'quotations': [{'id': 'Q1', 'answer': 'as_written'}]}), answers), {})
        for name, unread in (('no fence', f.message([f.text_block('Q1 is on the page.')])), ('no message', None),
                             ('a string', 'a string'), ('no content', {'content': None}),
                             ('another shape', reply({'answers': []}))):
            with self.subTest(reply=name):
                self.assertEqual(fq.read_places(unread, answers), {})

    def test_only_a_quote_found_on_its_page_has_a_place(self):
        box = [62, 101, 938, 124]
        for word in (*fq.ANSWERS, 'maybe'):
            message = reply({'quotations': [{'id': 'Q1', 'answer': word, 'box': box}, {'id': 'Q9', 'answer': word,
                                                                                       'box': box}]})
            answers, _why = self.read(message)
            with self.subTest(answer=word):
                self.assertEqual(fq.read_places(message, answers), {'Q1': box} if word in fq.ON_THE_PAGE else {})
        # answered twice: not read, so no place either - not the first box, nor the second
        twice = reply({'quotations': [{'id': 'Q1', 'answer': 'as_written', 'box': box}] * 2})
        answers, _why = self.read(twice)
        self.assertEqual((answers['Q1'], fq.read_places(twice, answers)), (fq.NOT_READ, {}))

    def test_a_box_that_is_no_place_is_left_out_and_changes_no_answer(self):
        # R51-3: each malformed or absurd box, beside a good one: the answers are the same, the good place stays, and
        # nothing raises
        good = [62, 101, 938, 124]
        plain, _why = self.read(reply({'quotations': [{'id': ident, 'answer': 'as_written'} for ident in self.IDS]}))
        for name, box in NO_PLACES.items():
            message = reply({'quotations': [{'id': 'Q1', 'answer': 'as_written', 'box': box},
                                            {'id': 'Q2', 'answer': 'as_written', 'box': good},
                                            {'id': 'Q3', 'answer': 'as_written'}]})
            with self.subTest(box=name):
                self.assertIsNone(fq.place(box))
                answers, why = self.read(message)
                self.assertEqual((answers, why), (plain, ''))
                self.assertEqual(fq.read_places(message, answers), {'Q2': good})

    def test_a_place_is_four_whole_numbers_of_thousandths_in_order_half_the_page_tall_or_a_line_down_it(self):
        # a line of 100 characters at 10 points runs down 0.58 of a Letter page scanned sideways: [300, 91, 316, 675]
        for box in ([0, 0, 1000, 500], [0, 500, 1000, 1000], [499, 0, 500, 1], [62, 101, 938, 124], [300, 91, 316, 675],
                    [900, 0, 1000, 1000]):
            with self.subTest(box=box):
                self.assertEqual(fq.place(box), box)
                self.assertIsNot(fq.place(box), box)  # its own list: the message read stays as it is
        self.assertEqual((fq.PLACE_SCALE, fq.PLACE_TALLEST, fq.PLACE_NARROW), (1000, 500, 100))

    def test_the_worst_answer_first(self):
        self.assertEqual(fq.WORST_FIRST, ('not_on_page', 'unreadable', 'not_read', 'other_words', 'as_written'))
        self.assertEqual(fq.worst('as_written', 'other_words'), 'other_words')
        self.assertEqual(fq.worst('other_words', 'not_read'), 'not_read')
        self.assertEqual(fq.worst('unreadable', 'not_on_page', 'as_written'), 'not_on_page')
        self.assertEqual(fq.worst('as_written', 'surely'), 'not_read')  # a word outside the five
        self.assertIsNone(fq.worst(None))


class PlatformTests(SimpleTestCase):
    def test_its_purpose_is_its_own(self):
        width = models.ProviderRun._meta.get_field('purpose').max_length
        self.assertEqual([len(purpose) for purpose in fq.PURPOSES], [11])
        self.assertTrue(all(len(purpose) <= width for purpose in fq.PURPOSES))
        self.assertFalse(set(fq.PURPOSES) & set(jobs.PURPOSES))  # never a coding send (R47-5)
        self.assertFalse(set(fq.PURPOSES) & set(fs.PURPOSES))
        self.assertEqual(fq.RUN_LABELS, {'quote_check': 'Quote check (page images)'})
        self.assertEqual(fq.ON_THE_PAGE, ('as_written', 'other_words'))  # R47-4: in other words counts as on the page

    def test_the_module_is_django_free_and_never_loads_the_sdk_at_import(self):
        tree = ast.parse(MODULE.read_text(encoding='utf-8'))
        top = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        named = {alias.name for node in top for alias in node.names}
        modules = {node.module for node in top if isinstance(node, ast.ImportFrom)}
        self.assertNotIn('client', named)
        self.assertFalse({module for module in modules if module and ('django' in module or 'models' in module)})
        self.assertFalse(any(alias.name.startswith('django') for node in top if isinstance(node, ast.Import)
                             for alias in node.names))
        inside = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                for child in ast.walk(node):
                    if isinstance(child, ast.ImportFrom) and any(alias.name == 'client' for alias in child.names):
                        inside[node.name] = True
        self.assertEqual(inside, {'request': True})
