"""Tests for the verification documents, their manifest and generate.py.

    cd cpt-studio && .venv/bin/python -m unittest discover -s ops/verification -p 'test_*.py' -v
"""
import copy
import hashlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import docx
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# This suite reads the PDFs generate.py renders with plain pypdf (a test-only dependency in requirements-dev). The
# service no longer reads PDFs at all: the coding review receives the original file.


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses resolve their module while the class is built
    spec.loader.exec_module(module)
    return module


generate = _load('cpt_verification_generate', HERE / 'generate.py')

MANIFEST_PATH = HERE / 'manifest.json'
MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding='utf-8'))
DOCS = {d['id']: d for d in MANIFEST['documents']}
CODE_TOKEN = re.compile(r'(?<![\w.-])(?:\d{5}|\d{4}[FTU])(?![\w-])')


def normalized(text):
    return re.sub(r'\s+', ' ', text).strip()


def source_text(doc):
    return (HERE / doc['source']).read_text(encoding='ascii')


def docx_lines(data):
    document = docx.Document(io.BytesIO(data))
    lines = []
    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit('}', 1)[-1]
        if tag == 'p':
            lines.append(docx.text.paragraph.Paragraph(child, document).text)
        elif tag == 'tbl':
            for row in docx.table.Table(child, document).rows:
                lines.append(' | '.join(cell.text for cell in row.cells))
    return lines


class DocumentContentTests(unittest.TestCase):
    def test_ten_documents_in_the_requested_delivery_formats(self):
        formats = [DOCS[f'gi-{n:02d}']['delivery']['format'] for n in range(1, 11)]
        self.assertEqual(formats, ['docx', 'pdf', 'scanned-pdf', 'paste', 'txt', 'pdf', 'paste', 'docx', 'pdf', 'txt'])

    def test_document_one_is_the_leads_draft_verbatim(self):
        data = (HERE / DOCS['gi-01']['source']).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         '585b1d0a02f6fa9d78657f6b897430f89fd85c67106c6d5c0e4366bae3048265')

    def test_every_source_matches_its_manifest_hash_and_carries_the_banner(self):
        for doc in MANIFEST['documents']:
            with self.subTest(doc=doc['id']):
                data = (HERE / doc['source']).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), doc['source_sha256'])
                text = data.decode('ascii')
                self.assertEqual(text.split('\n', 1)[0], generate.BANNER)
                self.assertNotIn('\r', text)
                self.assertTrue(text.endswith('\n'))

    def test_sources_contain_no_code_shaped_tokens(self):
        # Report checks look for code-shaped tokens; the documents must not supply any.
        for doc in MANIFEST['documents']:
            with self.subTest(doc=doc['id']):
                self.assertEqual(CODE_TOKEN.findall(source_text(doc)), [])

    def test_every_named_patient_and_clinician_is_marked_fictional(self):
        for doc in MANIFEST['documents']:
            with self.subTest(doc=doc['id']):
                text = source_text(doc)
                for line in text.splitlines():
                    if line.startswith(('Patient:', 'Endoscopist:', 'Clinician:')):
                        self.assertIn('(fictional)', line)

    def test_missing_information_note_documents_no_date_setting_status_or_basis(self):
        body = source_text(DOCS['gi-07']).split('\n', 1)[1].lower()
        self.assertIsNone(re.search(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}', body))
        for cue in ('office', 'clinic', 'hospital', 'telehealth', 'established', 'new patient', 'minutes',
                    'medical decision', 'mdm', 'today', 'visit', 'outpatient', 'inpatient'):
            self.assertIsNone(re.search(rf'\b{cue}\b', body), cue)

    def test_planned_and_historical_services_are_written_as_such(self):
        self.assertIn('is scheduled for 2026-11-04', source_text(DOCS['gi-01']))
        self.assertIn('No endoscopy or other procedure was performed today.', source_text(DOCS['gi-01']))
        five = source_text(DOCS['gi-05'])
        self.assertIn('A colonoscopy in May 2021', five)
        self.assertIn('No colonoscopy or other procedure was performed today.', five)
        self.assertIn('The cecum was not reached.', source_text(DOCS['gi-06']))


class ManifestTests(unittest.TestCase):
    def test_author_expectations_are_never_adjudicated(self):
        self.assertIn('not independent adjudication', MANIFEST['author_expectations'].lower())
        for doc in MANIFEST['documents']:
            with self.subTest(doc=doc['id']):
                expected = doc['author_expected_cpt']
                self.assertIs(expected['adjudicated'], False)
                self.assertTrue(expected['note'])


class SpecialtyDocumentTests(unittest.TestCase):
    """Owner direction 2026-11-22 (D390): one synthetic document per subcategory of Neurosurgery (16) and Orthopedic
    Surgery (14), beside the ten GI documents; subcategories are this coverage, not rules or a choice a member makes.
    Owner direction 2026-12-03 (D558): Vascular surgery (vein) (13) and Bariatrics (weight loss) (12) the same way;
    owner direction 2026-12-18 (D1120): Ophthalmology (eyes) (23)."""

    def test_each_specialty_covers_each_of_its_subcategories_once(self):
        for prefix, specialty, count in (('ns-', 'Neurosurgery', 16), ('or-', 'Orthopedic Surgery', 14),
                                         ('vn-', 'Vascular surgery (vein)', 13),
                                         ('ba-', 'Bariatrics (weight loss)', 12),
                                         ('ey-', 'Ophthalmology (eyes)', 23)):
            with self.subTest(specialty=specialty):
                docs = [doc for doc in MANIFEST['documents'] if doc['id'].startswith(prefix)]
                self.assertEqual([doc['id'] for doc in docs], [f'{prefix}{n:02d}' for n in range(1, count + 1)])
                self.assertEqual({doc['specialty'] for doc in docs}, {specialty})
                subcategories = [doc['subcategory'] for doc in docs]
                self.assertEqual(len(set(subcategories)), count)
                self.assertTrue({'short', 'realistic'} <= {doc['kind'] for doc in docs})
        self.assertEqual(len([doc for doc in MANIFEST['documents'] if doc['id'].startswith('gi-')]), 10)

    def test_specialty_documents_carry_author_codes_never_adjudicated(self):
        for doc in MANIFEST['documents']:
            if doc['id'].startswith(('ns-', 'or-', 'vn-', 'ba-', 'ey-')):
                with self.subTest(doc=doc['id']):
                    expected = doc['author_expected_cpt']
                    self.assertIs(expected['adjudicated'], False)
                    self.assertTrue(expected['codes'])
                    for code in expected['codes']:
                        self.assertRegex(code['code'], r'^(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})$')


class VeinAndBariatricsDocumentTests(unittest.TestCase):
    """Owner direction 2026-12-03 (D558): Vascular surgery (vein) and Bariatrics (weight loss) "with all subjects" - one
    synthetic document per subject family the lead's list names, and per variant it names (both legs and one leg; first
    and additional veins; 10 to 20 incisions and more; the balloon's placement and its removal) - each written from
    scratch, with the author's expected codes and diagnoses, never adjudicated."""

    SUBJECTS = {
        'vn-': ['Consultation', 'Venous duplex reflux study, both legs', 'Venous duplex reflux study, one leg',
                'Radiofrequency ablation, first and additional vein', 'Laser ablation, first and additional veins',
                'Cyanoacrylate adhesive closure', 'Mechanochemical ablation', 'Foam sclerosant injection',
                'Sclerotherapy of varicose tributaries', 'Sclerotherapy of spider veins (cosmetic)',
                'Stab phlebectomy, 10 to 20 incisions', 'Stab phlebectomy, more than 20 incisions',
                'Venous ulcer visit'],
        'ba-': ['Medical weight management visit', 'Obesity behavioral counseling', 'Medical nutrition therapy',
                'Anti-obesity medication follow-up', 'Endoscopic sleeve gastroplasty', 'Intragastric balloon placement',
                'Intragastric balloon removal', 'Laparoscopic sleeve gastrectomy', 'Gastric bypass', 'Duodenal switch',
                'Revision or conversion', 'Post-operative complication visit'],
    }
    ICD10CM = re.compile(r'^[A-TV-Z][0-9][0-9AB](?:\.[0-9A-TV-Z]{1,4})?$')
    HCPCS = re.compile(r'^(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})$')

    def docs(self, prefix):
        return [doc for doc in MANIFEST['documents'] if doc['id'].startswith(prefix)]

    def test_each_subject_family_and_variant_has_its_document(self):
        for prefix, subjects in self.SUBJECTS.items():
            with self.subTest(prefix=prefix):
                self.assertEqual([doc['subcategory'] for doc in self.docs(prefix)], subjects)

    def test_each_document_is_a_text_upload_written_for_d558_whose_date_is_the_documents_own(self):
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                with self.subTest(doc=doc['id']):
                    self.assertEqual(doc['delivery'], {'format': 'txt', 'file': Path(doc['source']).name})
                    self.assertEqual(doc['upload'], {'service_date': None})
                    self.assertIn('D558', doc['provenance'])
                    self.assertIn(doc['kind'], {'short', 'realistic'})
                    self.assertTrue(doc['source'].startswith(f'documents/{doc["id"]}-'))

    def test_each_document_carries_author_codes_and_diagnoses_of_their_shapes_never_adjudicated(self):
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                with self.subTest(doc=doc['id']):
                    for key in ('author_expected_cpt', 'author_expected_icd10'):
                        expected = doc[key]
                        self.assertIs(expected['adjudicated'], False)
                        self.assertTrue(expected['note'])
                        self.assertTrue(expected['codes'])
                        for item in expected['codes']:
                            self.assertTrue(item['basis'])
                    for item in doc['author_expected_cpt']['codes']:
                        self.assertRegex(item['code'], self.HCPCS)
                        self.assertIsInstance(item['units'], int)
                        self.assertGreaterEqual(item['units'], 1)
                    for item in doc['author_expected_icd10']['codes']:
                        self.assertRegex(item['code'], self.ICD10CM)
                    self.assertIsInstance(doc['author_expected_cpt']['expected_questions'], list)

    def test_each_specialty_has_a_short_and_a_realistic_document_and_one_deliberate_gap(self):
        for prefix in self.SUBJECTS:
            with self.subTest(prefix=prefix):
                docs = self.docs(prefix)
                self.assertTrue({'short', 'realistic'} <= {doc['kind'] for doc in docs})
                gaps = [doc['id'] for doc in docs if doc['author_expected_cpt']['expected_questions']]
                self.assertGreaterEqual(len(gaps), 1)

    def test_the_deliberate_gaps_are_gaps_in_the_text(self):
        # vn-09 never names the leg; ba-09 measures the Roux limb and never gives its length (the other limb's it does)
        nine = source_text(DOCS['vn-09'])
        self.assertIsNone(re.search(r'\b(?:right|left|bilateral|both legs)\b', nine, re.IGNORECASE))
        self.assertIn('the treated leg', nine)
        bypass = source_text(DOCS['ba-09'])
        sentences = re.findall(r'[^.]*\bRoux limb\b[^.]*\.', bypass)
        self.assertTrue(sentences)
        for sentence in sentences:
            with self.subTest(sentence=sentence):
                self.assertIsNone(re.search(r'\d+\s*cm', sentence))
        self.assertIn('biliopancreatic limb of 50 cm', bypass)

    def test_no_document_carries_a_word_the_customer_surfaces_refuse(self):
        # the walk scans what a member is shown (ops/verification/customer-denylist.json); a document's own words can
        # reach a page or a report as a quote, so these documents use none of the hard patterns
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        hard = [item for item in denylist['patterns'] if item['severity'] == 'hard']
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                text = source_text(doc)
                for item in hard:
                    with self.subTest(doc=doc['id'], pattern=item['id']):
                        flags = 0 if item.get('case_sensitive') else re.IGNORECASE
                        self.assertIsNone(re.search(item['source'], text, flags))


class OphthalmologyDocumentTests(unittest.TestCase):
    """Owner direction 2026-12-18 (D1120): Ophthalmology (eyes), "everything related to eyes" - one synthetic document per
    subject family the lead's list names, and per variant it names (an examination and a visit; the five diagnostic
    tests; injections, lasers and vitrectomy with detachment repair; glaucoma lasers, surgery and stents; eyelid, orbit
    and tear-duct surgery; refraction and contact lenses) - each written from scratch, with the author's expected codes
    and diagnoses, never adjudicated."""

    SUBJECTS = {
        'ey-': ['Eye examination, new patient', 'Eye visit, established patient', 'Optical coherence tomography',
                'Visual field examination', 'Fundus photography', 'Angiography', 'Biometry', 'Cataract surgery',
                'Intravitreal injection', 'Retinal laser', 'Vitrectomy and retinal detachment repair', 'Glaucoma laser',
                'Glaucoma surgery', 'Glaucoma stents', 'Cornea', 'Eyelid surgery', 'Orbit surgery', 'Tear-duct surgery',
                'Strabismus surgery', 'Pediatric eye care', 'Refraction', 'Contact lenses', 'Eye trauma'],
    }
    ICD10CM = re.compile(r'^[A-TV-Z][0-9][0-9AB](?:\.[0-9A-TV-Z]{1,4})?$')
    HCPCS = re.compile(r'^(?:[0-9]{4}[0-9FTU]|[A-Z][0-9]{4})$')

    def docs(self, prefix):
        found = [doc for doc in MANIFEST['documents'] if doc['id'].startswith(prefix)]
        self.assertEqual(len(found), len(self.SUBJECTS[prefix]))  # never a test of no documents
        return found

    def test_each_subject_family_and_variant_has_its_document(self):
        for prefix, subjects in self.SUBJECTS.items():
            with self.subTest(prefix=prefix):
                self.assertEqual([doc['subcategory'] for doc in self.docs(prefix)], subjects)
                self.assertEqual({doc['specialty'] for doc in self.docs(prefix)}, {'Ophthalmology (eyes)'})

    def test_each_document_is_a_text_upload_written_for_d1120_whose_date_is_the_documents_own(self):
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                with self.subTest(doc=doc['id']):
                    self.assertEqual(doc['delivery'], {'format': 'txt', 'file': Path(doc['source']).name})
                    self.assertEqual(doc['upload'], {'service_date': None})
                    self.assertIn('D1120', doc['provenance'])
                    self.assertIn(doc['kind'], {'short', 'realistic'})
                    self.assertTrue(doc['source'].startswith(f'documents/{doc["id"]}-'))

    def test_each_document_carries_author_codes_and_diagnoses_of_their_shapes_never_adjudicated(self):
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                with self.subTest(doc=doc['id']):
                    for key in ('author_expected_cpt', 'author_expected_icd10'):
                        expected = doc[key]
                        self.assertIs(expected['adjudicated'], False)
                        self.assertTrue(expected['note'])
                        self.assertTrue(expected['codes'])
                        for item in expected['codes']:
                            self.assertTrue(item['basis'])
                    for item in doc['author_expected_cpt']['codes']:
                        self.assertRegex(item['code'], self.HCPCS)
                        self.assertIsInstance(item['units'], int)
                        self.assertGreaterEqual(item['units'], 1)
                    for item in doc['author_expected_icd10']['codes']:
                        self.assertRegex(item['code'], self.ICD10CM)
                    self.assertIsInstance(doc['author_expected_cpt']['expected_questions'], list)

    def test_a_short_and_a_realistic_document_and_one_deliberate_gap(self):
        for prefix in self.SUBJECTS:
            with self.subTest(prefix=prefix):
                docs = self.docs(prefix)
                self.assertTrue({'short', 'realistic'} <= {doc['kind'] for doc in docs})
                gaps = [doc['id'] for doc in docs if doc['author_expected_cpt']['expected_questions']]
                self.assertEqual(gaps, ['ey-12'])

    def test_the_deliberate_gap_is_a_gap_in_the_text_and_its_file_name_does_not_give_it_away(self):
        # ey-12 never names the treated eye - only "the treated eye" and "the fellow eye"; its file name names no side
        # either (D575's F2-3, recorded LOW for D558's two gap documents' names)
        twelve = source_text(DOCS['ey-12'])
        self.assertIsNone(re.search(r'\b(?:right|left|OD|OS|OU|RE|LE)\b', twelve, re.IGNORECASE))
        self.assertIn('the treated eye', twelve)
        self.assertIn('the fellow eye', twelve)
        self.assertIsNone(re.search(r'right|left|side|not-stated', DOCS['ey-12']['source'].split('/', 1)[1]))
        self.assertEqual([item['modifier_considerations'] for item in DOCS['ey-12']['author_expected_cpt']['codes']],
                         [[]])

    def test_no_document_carries_a_word_the_customer_surfaces_refuse(self):
        # the walk scans what a member is shown (ops/verification/customer-denylist.json); a document's own words can
        # reach a page or a report as a quote, so these documents use none of the hard patterns
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        hard = [item for item in denylist['patterns'] if item['severity'] == 'hard']
        for prefix in self.SUBJECTS:
            for doc in self.docs(prefix):
                text = source_text(doc)
                for item in hard:
                    with self.subTest(doc=doc['id'], pattern=item['id']):
                        flags = 0 if item.get('case_sensitive') else re.IGNORECASE
                        self.assertIsNone(re.search(item['source'], text, flags))


class ExpectationRuleTests(unittest.TestCase):
    """Independent refutation 1 of D558's documents (F2-1, F2-2), held over the whole manifest so the next document
    cannot bring either back: a subsequent-vein add-on is reported once per leg, however many further veins are treated
    (the CPT code book's instruction, as CMS's billing article A55229 gives it; the practitioner MUE of 2 is a per-day
    ceiling across both legs, not a second unit for one leg); and a diagnosis the note states only as "consistent with"
    or "suspected" is not expected (ICD-10-CM Outpatient Guidelines IV.H and IV.K), the same in every varicose-vein
    document."""

    SUBSEQUENT_VEIN_ADD_ONS = ('36474', '36476', '36479', '36483')
    SIDES = {'RT', 'LT', '50'}

    def test_a_subsequent_vein_add_on_is_one_unit_on_one_line_per_leg_in_every_document(self):
        for doc in MANIFEST['documents']:
            lines = {}
            for item in doc['author_expected_cpt']['codes']:
                if item['code'] not in self.SUBSEQUENT_VEIN_ADD_ONS:
                    continue
                side = tuple(sorted(self.SIDES & set(item['modifier_considerations'])))
                with self.subTest(doc=doc['id'], code=item['code'], side=side):
                    self.assertEqual(item['units'], 1)
                    self.assertNotIn((item['code'], side), lines)
                    lines[(item['code'], side)] = item

    def test_the_varicose_vein_documents_agree_that_an_uncertain_venous_insufficiency_is_not_coded(self):
        for doc_id in ('vn-01', 'vn-02', 'vn-03'):
            with self.subTest(doc=doc_id):
                diagnoses = DOCS[doc_id]['author_expected_icd10']
                self.assertNotIn('I87.2', [item['code'] for item in diagnoses['codes']])
                refused = [item for item in diagnoses['not_expected'] if item['what'].startswith('I87.2')]
                self.assertEqual(len(refused), 1)
                self.assertRegex(refused[0]['reason'], r'not coded')
        # the wording the two duplex reports use for it is uncertain, which is why
        for doc_id in ('vn-02', 'vn-03'):
            with self.subTest(wording=doc_id):
                self.assertRegex(source_text(DOCS[doc_id]), r'consistent with (?:chronic|superficial) venous insufficiency')


class ClassifyAndWrapTests(unittest.TestCase):
    def test_classify_recognises_banner_title_headings_paragraphs_and_tables(self):
        text = (f'{generate.BANNER}\n\nPractice (fictional)\nReport\n\nPatient: A (fictional)\n\nFindings\n'
                'Normal mucosa.\n\nSpecimens\nJar | Site\nA | Rectum\n')
        kinds = [kind for kind, _ in generate.classify(text)]
        self.assertEqual(kinds, ['banner', 'blank', 'title', 'para', 'blank', 'para', 'blank', 'heading', 'para',
                                 'blank', 'heading', 'table'])
        self.assertEqual(generate.classify(text)[-1][1], [['Jar', 'Site'], ['A', 'Rectum']])

    def test_a_line_with_a_colon_or_full_stop_is_never_a_heading(self):
        text = f'{generate.BANNER}\n\nPlan: continue.\nNext line\n\nNot a heading.\nNext line\n'
        self.assertNotIn('heading', [kind for kind, _ in generate.classify(text)])
        self.assertNotIn('title', [kind for kind, _ in generate.classify(text)])

    def test_ragged_table_is_refused(self):
        with self.assertRaises(generate.ManifestError):
            generate.classify(f'{generate.BANNER}\nA | B\nC | D | E\n')

    def test_wrap_fits_the_width_and_keeps_an_overlong_word_whole(self):
        lines = generate.wrap('aaa bbb ccc dddddddddd e', 7, len)
        self.assertEqual(lines, ['aaa bbb', 'ccc', 'dddddddddd', 'e'])
        self.assertEqual(' '.join(lines), 'aaa bbb ccc dddddddddd e')


class ManifestValidationTests(unittest.TestCase):
    def write_manifest(self, folder, mutate):
        manifest = copy.deepcopy(MANIFEST)
        mutate(manifest)
        (folder / 'documents').mkdir(exist_ok=True)
        for doc in MANIFEST['documents']:
            (folder / doc['source']).write_bytes((HERE / doc['source']).read_bytes())
        path = folder / 'manifest.json'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        return path

    def assert_refused(self, mutate, message, *, edit_source=None):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'verification'
            folder.mkdir()
            path = self.write_manifest(folder, mutate)
            if edit_source:
                edit_source(folder)
            with self.assertRaisesRegex(generate.ManifestError, message):
                generate.generate(Path(tmp) / 'out', path)

    def test_duplicate_id_is_refused(self):
        self.assert_refused(lambda m: m['documents'][1].update(id='gi-01'), 'duplicate document id')

    def test_unknown_format_is_refused(self):
        self.assert_refused(lambda m: m['documents'][0]['delivery'].update(format='rtf'), 'unknown delivery format')

    def test_extension_must_match_the_format(self):
        self.assert_refused(lambda m: m['documents'][1]['delivery'].update(file='gi-02.docx'), 'must be a unique bare name')

    def test_path_in_delivery_file_is_refused(self):
        self.assert_refused(lambda m: m['documents'][1]['delivery'].update(file='../gi-02.pdf'), 'must be a unique bare name')

    def test_source_outside_the_manifest_directory_is_refused(self):
        self.assert_refused(lambda m: m['documents'][0].update(source='../outside.txt'), 'outside the manifest directory')

    def test_changed_source_is_refused_until_the_manifest_hash_is_updated(self):
        def edit(folder):
            path = folder / MANIFEST['documents'][4]['source']
            path.write_bytes(path.read_bytes().replace(b'2026-10-20', b'2026-10-19', 1))
        self.assert_refused(lambda m: None, 'does not match the manifest', edit_source=edit)

    def test_missing_banner_is_refused(self):
        def edit(folder):
            path = folder / MANIFEST['documents'][6]['source']
            path.write_bytes(path.read_bytes().replace(b'SYNTHETIC TEST DOCUMENT', b'TEST DOCUMENT', 1))

        def rehash(manifest):
            data = (HERE / MANIFEST['documents'][6]['source']).read_bytes().replace(
                b'SYNTHETIC TEST DOCUMENT', b'TEST DOCUMENT', 1)
            manifest['documents'][6]['source_sha256'] = hashlib.sha256(data).hexdigest()
        self.assert_refused(rehash, 'first line must be', edit_source=edit)

    def test_crlf_source_is_refused(self):
        def edit(folder):
            path = folder / MANIFEST['documents'][6]['source']
            path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))

        def rehash(manifest):
            data = (HERE / MANIFEST['documents'][6]['source']).read_bytes().replace(b'\n', b'\r\n')
            manifest['documents'][6]['source_sha256'] = hashlib.sha256(data).hexdigest()
        self.assert_refused(rehash, 'LF line endings', edit_source=edit)

    def test_output_inside_the_manifest_directory_is_refused(self):
        with self.assertRaisesRegex(generate.ManifestError, 'refusing to write outputs inside'):
            generate.generate(HERE / 'out', MANIFEST_PATH)

    def test_unknown_only_id_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(generate.ManifestError, 'unknown document ids'):
            generate.generate(Path(tmp), MANIFEST_PATH, {'gi-99'})


class GeneratedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.first = base / 'first'
        cls.second = base / 'second'
        cls.results = {row['id']: row for row in generate.generate(cls.first, MANIFEST_PATH)}
        generate.generate(cls.second, MANIFEST_PATH)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def output(self, doc_id):
        return (self.first / DOCS[doc_id]['delivery']['file']).read_bytes()

    def test_outputs_are_byte_identical_across_runs(self):
        names = sorted(p.name for p in self.first.iterdir())
        self.assertEqual(names, sorted(p.name for p in self.second.iterdir()))
        for name in names:
            with self.subTest(file=name):
                self.assertEqual((self.first / name).read_bytes(), (self.second / name).read_bytes())

    def test_index_lists_every_output_with_its_real_hash(self):
        index = json.loads((self.first / 'generated.json').read_text(encoding='utf-8'))
        self.assertEqual(index['manifest_sha256'], hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest())
        self.assertEqual([row['id'] for row in index['documents']], [doc['id'] for doc in MANIFEST['documents']])
        for row in index['documents']:
            with self.subTest(doc=row['id']):
                data = (self.first / row['file']).read_bytes()
                self.assertEqual(row['sha256'], hashlib.sha256(data).hexdigest())
                self.assertEqual(row['size'], len(data))

    def test_text_and_paste_outputs_are_the_source_bytes(self):
        for doc in MANIFEST['documents']:
            if doc['delivery']['format'] in {'txt', 'paste'}:
                with self.subTest(doc=doc['id']):
                    self.assertEqual(self.output(doc['id']), (HERE / doc['source']).read_bytes())

    def test_pdf_text_layer_reproduces_the_source(self):
        for doc in MANIFEST['documents']:
            if doc['delivery']['format'] == 'pdf':
                with self.subTest(doc=doc['id']):
                    reader = PdfReader(io.BytesIO(self.output(doc['id'])))
                    text = '\n'.join(page.extract_text() for page in reader.pages)
                    self.assertEqual(normalized(text), normalized(source_text(doc)))
                    self.assertEqual(reader.metadata['/Subject'], generate.BANNER)

    def test_scanned_pdf_is_image_only(self):
        reader = PdfReader(io.BytesIO(self.output('gi-03')))
        self.assertGreaterEqual(len(reader.pages), 1)
        for page in reader.pages:
            resources = page['/Resources']
            self.assertNotIn('/Font', resources)
            self.assertEqual(page.extract_text(), '')
            images = list(resources['/XObject'].values())
            self.assertEqual(len(images), 1)
            image = images[0].get_object()
            self.assertEqual((image['/Width'], image['/Height']), (2550, 3300))
            self.assertEqual(image['/ColorSpace'], '/DeviceGray')
            self.assertNotIn(b'BT', page.get_contents().get_data())
        self.assertEqual([round(float(v)) for v in reader.pages[0].mediabox], [0, 0, 612, 792])

    def test_docx_keeps_every_source_line_in_order_with_headings_and_a_table(self):
        for doc_id, tables in (('gi-01', 0), ('gi-08', 1)):
            with self.subTest(doc=doc_id):
                data = self.output(doc_id)
                expected = [line for line in source_text(DOCS[doc_id]).split('\n') if line.strip()]
                self.assertEqual(docx_lines(data), expected)
                document = docx.Document(io.BytesIO(data))
                self.assertEqual(len(document.tables), tables)
                headings = [p.text for p in document.paragraphs if p.style.name.startswith('Heading')]
                self.assertIn('Plan', headings)
                self.assertEqual(document.core_properties.author, generate.AUTHOR)
        table = docx.Document(io.BytesIO(self.output('gi-08'))).tables[0]
        self.assertEqual([c.text for c in table.rows[0].cells], ['Jar', 'Site', 'Method'])

    def test_docx_members_carry_fixed_timestamps(self):
        with zipfile.ZipFile(io.BytesIO(self.output('gi-01'))) as archive:
            self.assertEqual({info.date_time for info in archive.infolist()}, {generate.ZIP_TIME})
            self.assertEqual(archive.infolist()[0].filename, '[Content_Types].xml')


class NotUtf8DeliveryTests(unittest.TestCase):
    """The delivery the 2026-11-05 walk uses for the failure state: a .txt CPT Studio must refuse to read."""

    def test_the_source_and_one_byte_that_is_not_utf8(self):
        source = (generate.BANNER + '\nColonoscopy report (fictional).\n').encode('ascii')
        rendered = generate.RENDERERS['non-utf8-txt'](source, source.decode('ascii'), 'x (synthetic)')
        self.assertEqual(rendered, source + generate.NOT_UTF8)
        self.assertTrue(rendered.startswith(generate.BANNER.encode('ascii')))
        with self.assertRaises(UnicodeDecodeError):
            rendered.decode('utf-8')
        self.assertEqual(generate.FORMATS['non-utf8-txt'], '.txt')


if __name__ == '__main__':
    unittest.main()
