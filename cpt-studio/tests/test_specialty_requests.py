"""D572 (the build specification 8.3): the specialty check's three requests. Each is the coder's own shape (model,
max_tokens, the server-side fallbacks, the effort) over the coder's own document block for the same round, titled
'Document' - the file name never reaches a read - with citations on read A and the referee only. Their system texts,
instructions and request identities are pinned (measured twice at build); nothing but server data reaches an
instruction (no file name, practice name, member, date of service or insurance); the order in which a practice's
specialties were added never moves an identity; the referee is told the two reads' verdict words, specialty names and
page numbers only - never a word of the document, a quote or a reasoning. CPT Studio's five specialties are the
platform's own; the module is Django-free, loads the SDK inside request() only, and carries no pattern; its blob is
pinned in this file's own one-row table (never RELEASE_3_BLOBS, which accuracy-41 rewrites). Synthetic data only; no
real AI call: every answer is the shared fake coder's."""
import ast
import hashlib
import subprocess
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

from studio import jobs, models, specialty
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import specialty as fs
from studio.management.commands import provision
from tests.support import coding as f
from tests.support import rounds as r

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / 'studio' / 'fable' / 'specialty.py'
GI_PRACTICE = [(f.GI, 'Gastroenterology')]
VEIN_BARIATRICS = [(f.VEIN, 'Vascular surgery (vein)'), (f.BARIATRICS, 'Bariatrics (weight loss)')]
TEXT_FILE = 'SYNTHETIC CLINIC NOTE\nReason: heartburn for six months.\nPlan: upper endoscopy.\n'
PASTE = 'SYNTHETIC PROCEDURE NOTE\nProcedure: colonoscopy to the cecum.\nFindings: none.\n'
# the module's git blob, pinned here alone (the specification 8.3); it moves only in the commit that changes the module
# (REPAIR-1 moved it with V-2's repair: the quote's floor, its fold of typographic marks and its whole-word match;
# REPAIR-2 with L1's shown_quote and L2's word of care; the anesthesia build's S1 with anesthesia's row, listed only to
# a practice that holds anesthesia, and the guard's listed set - ruling R3 (i) on the owner's D960; it was 34df9ac4;
# S2, after S1's refutation (F2): the slug read from its one copy, studio/fable/anesthesia.py - SUBJECTS' row keyed by
# it - and no copy of its own; no instruction and no request moves (TEXT_PINS, IDENTITY_PINS); it was 1c296fc2)
BLOBS = {'studio/fable/specialty.py': '05ab914976d97e82a841cd44194d8c0079d82e15'}
# sha256 of each system text, and of each instruction (A's and B's) for a GI practice and a vein and bariatrics one
TEXT_PINS = {
    'SYSTEM_TEXT':
        '7a842366b9ee84fdd0b9cfa088d42ac061f63a0a1c2479d328fb9a876698f7da',
    'SYSTEM_PAGES':
        '6f67ade8b0ea51c3a37a7c243b4aa2ee4244f0c7462b7c53d26f06d7707af94c',
    'SYSTEM_REFEREE':
        'ebdb7cadc97458774ab3181c6bb1cdc41d6f32a93c926191eef149bbdc9b0801',
    ('instruction', 'gi', 'cite'):
        '6606ea59bda4e80a9c1fb6c3a01092e1b19f55cac207503a39a2b122eb3f3658',
    ('instruction', 'gi', 'plain'):
        '4b9a0cb5cfa6cc2b8c99fd6d6d83c53921fd3fe0d1f86447646b2d0c56c671f8',
    ('instruction', 'vein+bariatrics', 'cite'):
        '5ca0f84520def8c24325535154ae91c7de96e6c04bd07d11d215be1b67e8c75b',
    ('instruction', 'vein+bariatrics', 'plain'):
        'cbad18d80683d165ccd52ac7558062872b8c10ab681c3e774c989deccb4ecf7d',
}
# each request's identity (its sha256) over a text file, a paste and PDF_BYTES, for a GI practice and a vein and
# bariatrics one, read A and read B: twelve values, measured twice at build
IDENTITY_PINS = {
    ('text file', 'gi', fs.TEXT):
        '1e13bdcde8e9183dcb31bc39466a9029029b7acd6d053ad241fb149c6086acb5',
    ('text file', 'gi', fs.PAGES):
        '5513f1a0c6a1382ed9c0722a57f15df2f8bdead5bd9f523545e8e62a52d5a604',
    ('paste', 'gi', fs.TEXT):
        '34bdcb5c2d91c9630c74fc9de650160e8068063f061a69feee1964cd3ea4d143',
    ('paste', 'gi', fs.PAGES):
        'f9c2386c589e8c4b95b8cb0773addacf97f49a086a0e279b7a8f6e01bd017681',
    ('pdf', 'gi', fs.TEXT):
        '5f557d179c576ea81e582a0871977485a0a6fcfa664fe3d019dca22a05fac039',
    ('pdf', 'gi', fs.PAGES):
        '996c977f5e01f1b9e5024e2a93bac7d1d0faf90287c4a84acf8019d8f3472bd4',
    ('text file', 'vein+bariatrics', fs.TEXT):
        '4e21c8cb96a88427c113305566e6580656ab58353bb10d57ff392d8f195d2b7a',
    ('text file', 'vein+bariatrics', fs.PAGES):
        '6a40de170f29fec3c746c8ae1783e2db26fa52d83a66d946be70ddaad3d08af1',
    ('paste', 'vein+bariatrics', fs.TEXT):
        '92672024fd10fdfecef40b8230cf5f7d5e3e0038612bb587ea93fc990460bd2a',
    ('paste', 'vein+bariatrics', fs.PAGES):
        '017ed74a94a5aea84a295e3e2e90fc05c443f608981d594eb99a2817d0f9576e',
    ('pdf', 'vein+bariatrics', fs.TEXT):
        '18c7c2aaf98849b77b199169a4cb4c040ee26046cefa71a1bd948af04351dce7',
    ('pdf', 'vein+bariatrics', fs.PAGES):
        '82f7ea0ca980153f5d73dab46d23b434908f9ede0e80d04b1e45dc0be7e6e893',
}
PRACTICES = {'gi': GI_PRACTICE, 'vein+bariatrics': VEIN_BARIATRICS}
# Ruling R3 (i) (the owner's D960): an anesthesia practice - the one practice told of anesthesia's row and its overlap
# sentence - pinned apart, so TEXT_PINS and IDENTITY_PINS above, the five other specialties' practices', never move:
# its two instructions' sha256 and its six request identities (a text file, a paste and PDF_BYTES; read A and read B),
# measured twice at build
ANESTHESIA_PRACTICE = [(f.ANESTHESIA, 'Anesthesia')]
ANESTHESIA_TEXT_PINS = {
    ('instruction', 'anesthesia', 'cite'):
        '1a186ad21bd1657c609efdb2c3f6acd67f41725b842a44303708cc22da76d50e',
    ('instruction', 'anesthesia', 'plain'):
        '8ea99a320e99210de50ad1bf9b531c201630d99c6b844b1da8563fc6b2f046e8',
}
ANESTHESIA_IDENTITY_PINS = {
    ('text file', 'anesthesia', fs.TEXT):
        '3e10d46828f26580a4d1c38e5b8f2847462288a7c98a181ffe6cb71b361d8255',
    ('text file', 'anesthesia', fs.PAGES):
        'a2b7dfc57dfe25ce11289fc7e55f23f8866e402a9baa641630cbe954ae155aa4',
    ('paste', 'anesthesia', fs.TEXT):
        '954c7ade139dc68ed4aea02169ba22aa6596f8a664036c7a7846685e51fea710',
    ('paste', 'anesthesia', fs.PAGES):
        'd329b2dce188f9fdf7639e8ad5528745af08049e6a09decf5093a5e76e5543f4',
    ('pdf', 'anesthesia', fs.TEXT):
        '9747942f95375804753b4ec7554690255c0f2fc9448750c85c84ba863249a143',
    ('pdf', 'anesthesia', fs.PAGES):
        '9417258d343becde693c9818c8d3f6328e80fb40eda4052539b673639c3825da',
}
# The plan's words (BUILD-PLAN-v1 section 3), written out here so the module's own constants are checked against them
ANESTHESIA_ROW = ('anesthesia care by an anesthesiologist, nurse anesthetist or anesthesiologist assistant, recorded '
                  'on an anesthesia record: general, regional and neuraxial anesthesia, monitored anesthesia care, '
                  'labor epidurals, and the blocks, lines and pain care the anesthesia team gives - not sedation given '
                  'by the doctor doing the procedure')
ANESTHESIA_SENTENCE = ("An anesthesia record is anesthesia's work whatever procedure it was for, and the note of that "
                       "procedure sent with it is part of that work; a procedure note alone, even one naming its "
                       "anesthesia or sedation, is the procedure's specialty's.")


def sha(text) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def documents() -> dict:
    """The coder's own documents of the three kinds, as studio.fable.document builds them (no database)."""
    return {'text file': fable_document._text_document('txt', 'heartburn-visit.txt', TEXT_FILE, sha(TEXT_FILE)),
            'paste': fable_document._text_document('paste', fable_document.PASTE_TITLE, PASTE, sha(PASTE)),
            'pdf': fable_document._pdf_document('pdf', 'synthetic-note.pdf', f.PDF_BYTES,
                                                hashlib.sha256(f.PDF_BYTES).hexdigest())}


def instruction_of(request) -> str:
    return request.stored['messages'][0]['content'][1]['text']


def block_of(request) -> dict:
    return request.stored['messages'][0]['content'][0]


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


class RequestShapeTests(SimpleTestCase):
    def test_each_request_is_the_coders_shape(self):
        for kind, document in documents().items():
            coder = fable_client.build_request(system='coder', document=document, instruction='x',
                                               effort=settings.CODING_EFFORT)
            reads = {purpose: fs.request(document, purpose=purpose, practice=GI_PRACTICE,
                                         effort=settings.SPECIALTY_CHECK_EFFORT,
                                         a=fs.Read(verdict='ours', practice_slug=f.GI), b=fs.Read(verdict='unsure'))
                     for purpose in fs.PURPOSES}
            for purpose, made in reads.items():
                with self.subTest(document=kind, read=purpose):
                    params = made.params
                    self.assertEqual((params['model'], params['max_tokens'], params['output_config'],
                                      params['betas'], params['fallbacks']),
                                     ('claude-fable-5-2', 96_000, {'effort': settings.SPECIALTY_CHECK_EFFORT},
                                      ['server-side-fallback-2026-07-01'], 'default'))
                    self.assertEqual(set(params), set(coder.params))
                    self.assertEqual(made.attempts, coder.attempts)
                    self.assertEqual(params['system'], fs.SYSTEMS[purpose])
                    block, coder_block = block_of(made), block_of(coder)
                    self.assertEqual(block['source'], coder_block['source'])  # the coder's own stored source
                    self.assertEqual(made.params['messages'][0]['content'][0]['source'],
                                     coder.params['messages'][0]['content'][0]['source'])  # and as sent
                    self.assertEqual(block['title'], 'Document')
                    self.assertEqual('citations' in block, purpose != fs.PAGES)
                    if purpose != fs.PAGES:
                        self.assertEqual(block['citations'], {'enabled': True})
            # the coder's own document is never changed by a variant (a text document's two blocks are one object)
            self.assertNotEqual(document.title, 'Document')
            self.assertEqual(document.block['citations'], {'enabled': True})
        self.assertEqual(settings.SPECIALTY_CHECK_EFFORT, settings.CODING_EFFORT)  # the coder's effort by default

    @override_settings(SPECIALTY_CHECK_EFFORT='low')
    def test_the_effort_is_its_own_setting(self):
        made = fs.request(documents()['pdf'], purpose=fs.TEXT, practice=GI_PRACTICE,
                          effort=settings.SPECIALTY_CHECK_EFFORT)
        self.assertEqual(made.params['output_config'], {'effort': 'low'})


class PinnedTextTests(SimpleTestCase):
    def test_system_texts_and_templates_are_pinned(self):
        measured = {name: sha(getattr(fs, name)) for name in ('SYSTEM_TEXT', 'SYSTEM_PAGES', 'SYSTEM_REFEREE')}
        for name, practice in PRACTICES.items():
            measured[('instruction', name, 'cite')] = sha(fs.instruction(practice, cite=True))
            measured[('instruction', name, 'plain')] = sha(fs.instruction(practice, cite=False))
        self.assertEqual(measured, TEXT_PINS)
        # the three first paragraphs differ - the fake coder routes a send by its system text alone (D-X-55) - and the
        # rest is one text
        self.assertEqual(len({text.split('\n\n')[0] for text in fs.SYSTEMS.values()}), 3)
        self.assertEqual(fs.SYSTEM_TEXT.split('\n\n')[1:], fs.SYSTEM_PAGES.split('\n\n')[1:])
        self.assertTrue(fs.SYSTEM_REFEREE.endswith('When you are not sure, say so: a person at the practice will then '
                                                   'decide.'))
        self.assertNotIn(', citing them', fs.instruction(GI_PRACTICE, cite=False))
        self.assertIn('quote those words exactly, citing them.', fs.instruction(GI_PRACTICE, cite=True))

    def test_request_identities_are_pinned(self):
        self.assertEqual(settings.SPECIALTY_CHECK_EFFORT, 'high')  # the effort every pin here was measured at
        measured = {}
        for kind, document in documents().items():
            for name, practice in PRACTICES.items():
                for purpose in (fs.TEXT, fs.PAGES):
                    measured[(kind, name, purpose)] = fs.request(document, purpose=purpose, practice=practice,
                                                                 effort='high').sha256
        self.assertEqual(measured, IDENTITY_PINS)
        self.assertEqual(len(set(measured.values())), 12)


@override_settings(SPECIALTY_CHECK='on')
class ServerDataOnlyTests(r.CustomerCase, TestCase):
    """Through the shipped job path (studio.jobs._code -> studio.specialty.gate), with the shared fake coder."""

    def check(self, *, workspace, user, title, filename, text=None, service_date='2026-11-02', insurance='medicare',
              a=None, b=None, c=None):
        enc = f.encounter(workspace, user, service_date=service_date, insurance=insurance, title=title)
        revision = (f.paste(enc, user, text=text) if text is not None else f.upload(enc, user, filename=filename))
        jobs.start_round(enc, revision, models.CodingRound.UPLOAD, user)
        fake = self.use(f.FakeCoder(reader=f.succeeded(r.reader_message(r.READER)),
                                    checker=f.succeeded(r.checker_message(r.CHECKER)),
                                    specialty_text=a or f.succeeded(f.specialty_message('ours', practice=f.GI)),
                                    specialty_pages=b or f.succeeded(f.specialty_message('ours', practice=f.GI)),
                                    specialty_ref=c))
        self.run_next()
        return enc, fake

    def test_nothing_but_server_data_reaches_an_instruction(self):
        markers = {'practice': 'Zqpracticemarker Clinic', 'member': 'zqmembermarker', 'title': 'Zqtitlemarker note',
                   'file': 'zqfilemarker.pdf'}
        workspace = f.workspace(markers['practice'], slug=f.GI)
        member = f.user(markers['member'])
        models.Membership.objects.create(user=member, workspace=workspace, role=models.Membership.REVIEWER)
        enc, fake = self.check(workspace=workspace, user=member, title=markers['title'], filename=markers['file'],
                               service_date='2026-07-19', insurance='medicaid')
        checks = [request for role, request in fake.calls if role in f.SPECIALTY_ROLES]
        self.assertEqual([role for role, _ in fake.calls][:2], [f.SPECIALTY_TEXT_ROLE, f.SPECIALTY_PAGES_ROLE])
        for request in checks:
            stored = fable_client.canonical(request.stored).decode()
            for marker in (*markers.values(), 'zqfilemarker', '2026-07-19', 'medicaid', 'Medicaid'):
                with self.subTest(marker=marker):
                    self.assertNotIn(marker.lower(), stored.lower())
            self.assertEqual(block_of(request)['title'], 'Document')
        # the coder's own requests are as they were: the file name is its title there (release 1's, untouched)
        reader = next(request for role, request in fake.calls if role == f.READER_ROLE)
        self.assertEqual(block_of(reader)['title'], markers['file'])

    def test_the_order_of_adding_never_moves_an_identity(self):
        one = f.workspace('Synthetic vein first', slug=f.VEIN)
        other = f.workspace('Synthetic bariatrics first', slug=f.BARIATRICS)
        models.Workspace.objects.filter(pk=one.pk).update(added_specialties=[f.BARIATRICS])
        models.Workspace.objects.filter(pk=other.pk).update(added_specialties=[f.VEIN])
        loaded = [models.Workspace.objects.select_related('category').get(pk=ws.pk) for ws in (one, other)]
        asked = [specialty.practice(ws) for ws in loaded]
        self.assertEqual(asked[0], asked[1])
        self.assertEqual(asked[0], VEIN_BARIATRICS)
        document = documents()['pdf']
        self.assertEqual(*(fs.request(document, purpose=fs.TEXT, practice=item, effort='high').sha256
                           for item in asked))
        # the labels keep the practice's own order: its first specialty first
        self.assertEqual([specialty.label(ws) for ws in loaded],
                         ['Vascular surgery (vein) and Bariatrics (weight loss)',
                          'Bariatrics (weight loss) and Vascular surgery (vein)'])

    def test_the_referee_sees_verdicts_names_and_pages_only(self):
        words = 'zqquotemarker removal of the medial meniscus'
        text = f'SYNTHETIC NOTE zqdocumentmarker\nProcedure: {words}.\n'
        a = f.succeeded(f.specialty_message('other', other=f.ORTHOPEDICS, quote=words, cite=words, text=text,
                                            reasoning='zqreasonmarker: the knee was operated on.'))
        b = f.succeeded(f.specialty_message('ours', practice=f.GI))
        c = f.succeeded(f.specialty_message('ours', practice=f.GI, sure=True))
        gi = f.workspace('Synthetic digestive care', slug=f.GI)
        member = f.member(gi)
        enc, fake = self.check(workspace=gi, user=member, title='Synthetic', filename='x.pdf', text=text, a=a, b=b,
                               c=c)
        self.assertEqual([role for role, _ in fake.calls][:3], list(f.SPECIALTY_ROLES))
        referee = fake.calls[2][1]
        told = referee.stored['system'] + instruction_of(referee)
        for marker in ('zqquotemarker', 'zqreasonmarker', 'zqdocumentmarker', 'meniscus'):
            with self.subTest(marker=marker):
                self.assertNotIn(marker, told)
        self.assertIn('- Reading 1, from the document\'s text: "other", naming Orthopedic Surgery.', told)
        self.assertIn('- Reading 2, from the printed pages: "ours", naming Gastroenterology.', told)
        coded = models.CodingRound.objects.get(encounter=enc)
        self.assertEqual((coded.state, coded.specialty_check['settled_by']), (models.CodingRound.DONE, fs.BY_REFEREE))


class PlatformTests(SimpleTestCase):
    def test_subjects_match_the_platform(self):
        self.assertEqual(set(fs.SUBJECTS), settings.SPECIALTY_SLUGS)
        self.assertEqual(set(fs.SUBJECTS), set(provision.SPECIALTIES))
        self.assertEqual({slug: name for slug, (name, _subjects) in fs.SUBJECTS.items()},
                         {slug: name for slug, (name, _profiles) in provision.SPECIALTIES.items()})
        self.assertEqual(list(fs.SUBJECTS), [f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS, f.ANESTHESIA])
        self.assertEqual(fs.ANESTHESIA, f.ANESTHESIA)  # the row R3 (i) lists only to a practice that holds it
        self.assertEqual(specialty.MODES, settings.SPECIALTY_CHECK_MODES)
        self.assertEqual(settings.SPECIALTY_CHECK, 'off')  # the default: every request of release 4 as it was
        width = models.ProviderRun._meta.get_field('purpose').max_length
        self.assertEqual([len(purpose) for purpose in fs.PURPOSES], [14, 15, 13])
        self.assertTrue(all(len(purpose) <= width for purpose in fs.PURPOSES))
        self.assertFalse(set(fs.PURPOSES) & set(jobs.PURPOSES))  # never a coding send (F5)
        self.assertFalse(set(fs.RUN_LABELS) & set(jobs.PURPOSE_LABELS))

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
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr in ('compile', 'search', 'match', 'fullmatch', 'findall', 'sub', 'finditer')
                 and isinstance(node.func.value, ast.Name) and node.func.value.id == 're']
        self.assertEqual(calls, [])
        self.assertFalse(any(alias.name == 're' for node in ast.walk(tree) if isinstance(node, ast.Import)
                             for alias in node.names))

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


class AnesthesiaRowTests(SimpleTestCase):
    """Ruling R3 (i) (the owner's D960; the anesthesia build plan, section 3): anesthesia's row - the plan's words - and
    one overlap sentence are listed only to a practice that holds anesthesia (fs.listed). Every other practice is told
    the five rows and the overlap paragraph exactly as before - TEXT_PINS and IDENTITY_PINS above hold that, unchanged -
    and an anesthesia practice's own texts and identities are pinned apart."""

    FIVE = [f.GI, f.NEUROSURGERY, f.ORTHOPEDICS, f.VEIN, f.BARIATRICS]
    OWN_GI = "The practice's specialties:\n- Gastroenterology (id: gastroenterology)\n\n"
    OWN_ANESTHESIA = "The practice's specialties:\n- Anesthesia (id: anesthesia)\n\n"

    def from_gi(self, gi_text):
        """An anesthesia practice's text built from a GI practice's: its own line, the sixth row after the fifth, and the
        overlap sentence after the paragraph - nothing else differs."""
        self.assertEqual(gi_text.count(self.OWN_GI), 1)
        self.assertEqual(gi_text.count('\n\n' + fs._OVERLAP), 1)
        return (gi_text.replace(self.OWN_GI, self.OWN_ANESTHESIA)
                .replace('\n\n' + fs._OVERLAP,
                         f'\n- Anesthesia (id: anesthesia): {ANESTHESIA_ROW}\n\n{fs._OVERLAP} {ANESTHESIA_SENTENCE}'))

    def test_the_module_holds_the_plans_words(self):
        self.assertEqual(fs.SUBJECTS[f.ANESTHESIA], ('Anesthesia', ANESTHESIA_ROW))
        self.assertEqual(fs._OVERLAP_ANESTHESIA, ANESTHESIA_SENTENCE)

    def test_an_anesthesia_practice_is_told_the_row_and_the_sentence_and_nothing_else_more(self):
        for cite in (True, False):
            with self.subTest(cite=cite):
                self.assertEqual(fs.instruction(ANESTHESIA_PRACTICE, cite=cite),
                                 self.from_gi(fs.instruction(GI_PRACTICE, cite=cite)))
        # the referee too (two reads that name no specialty, so their lines read alike in both practices)
        unsure, missing = fs.Read(verdict='unsure'), fs.Read.missing(None, fs.SHAPE)
        self.assertEqual(fs.referee_instruction(ANESTHESIA_PRACTICE, unsure, missing),
                         self.from_gi(fs.referee_instruction(GI_PRACTICE, unsure, missing)))
        self.assertEqual(list(fs.listed([f.ANESTHESIA])), [*self.FIVE, f.ANESTHESIA])

    def test_no_other_practice_is_told_of_anesthesia(self):
        practices = [[(slug, fs.SUBJECTS[slug][0])] for slug in self.FIVE]
        practices += [VEIN_BARIATRICS, [(f.GI, 'Gastroenterology'), (f.BARIATRICS, 'Bariatrics (weight loss)')],
                      [(f.SYNTHETIC_CATEGORY, 'Synthetic coding')], []]
        unsure = fs.Read(verdict='unsure')
        for practice in practices:
            slugs = [slug for slug, _name in practice]
            with self.subTest(practice=slugs):
                self.assertEqual(list(fs.listed(slugs)), self.FIVE)
                for text in (fs.instruction(practice, cite=True), fs.instruction(practice, cite=False),
                             fs.referee_instruction(practice, unsure, unsure)):
                    self.assertNotIn('anesthesia', text.casefold())
                    self.assertNotIn(ANESTHESIA_SENTENCE, text)

    def test_an_anesthesia_practices_texts_and_identities_are_pinned(self):
        self.assertEqual(settings.SPECIALTY_CHECK_EFFORT, 'high')  # the effort the pins were measured at
        for cite, name in ((True, 'cite'), (False, 'plain')):
            key = ('instruction', 'anesthesia', name)
            with self.subTest(pin=key):
                self.assertEqual(sha(fs.instruction(ANESTHESIA_PRACTICE, cite=cite)), ANESTHESIA_TEXT_PINS[key])
        measured = {}
        for kind, document in documents().items():
            for purpose in (fs.TEXT, fs.PAGES):
                key = (kind, 'anesthesia', purpose)
                measured[key] = fs.request(document, purpose=purpose, practice=ANESTHESIA_PRACTICE,
                                           effort='high').sha256
                with self.subTest(pin=key):
                    self.assertEqual(measured[key], ANESTHESIA_IDENTITY_PINS[key])  # an empty pin shows the value
        self.assertEqual(set(measured), set(ANESTHESIA_IDENTITY_PINS))
        # six identities of their own, none a pin of the other specialties' practices
        self.assertEqual(len(set(measured.values())), 6)
        self.assertFalse(set(measured.values()) & set(IDENTITY_PINS.values()))
