"""Dictation's library of documents (dictation/notetypes, dictation.library): what every file must hold for the agents,
the page and the printed note to use it. What a type should hold is the research's own record, never a test's."""
from __future__ import annotations

import importlib.util
import json
import re
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

from dictation import library
from dictation.agents import instructions
from dictation.render import note_document, note_pdf

TITLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ()'/,&+%-]*\Z")
KEYS = {'id', 'name', 'kind', 'coded', 'when', 'sections', 'ask', 'basis'}


class TheFilesTests(SimpleTestCase):
    def assert_words(self, value, limit):
        self.assertTrue(isinstance(value, str) and value and value == value.strip(), value)
        self.assertLessEqual(len(value), limit, value)
        self.assertTrue(value.isascii() and not re.search(r'[|\n\r\t]', value), value)  # one line of an agent's list
        self.assertIsNone(re.search(r'(?<!\d)\d{5}(?!\d)', value), f'reads as a billing code: {value}')

    def test_every_specialty_has_its_ten_documents_in_shape(self):
        for path in sorted(library.FOLDER.glob('*.json')):
            data = json.loads(path.read_text('utf-8'))
            self.assertEqual((set(data), data['schema'], data['specialty'], len(data['types'])),
                             ({'schema', 'specialty', 'name', 'types'}, library.SCHEMA, path.stem, 10), path.name)
            self.assertEqual(len({one['name'].lower() for one in data['types']}), 10, path.name)
            for one in data['types']:
                with self.subTest(one['id']):
                    self.assertEqual(set(one), KEYS)
                    self.assertRegex(one['id'], rf'\A{path.stem}\.[a-z][a-z0-9_]*\Z')
                    self.assertLessEqual(len(one['id']), 60)
                    self.assertRegex(one['name'], TITLE)
                    for words, limit in ((one['name'], 60), (one['when'], 160), (one['basis'], 240),
                                         *((ask, 120) for ask in one['ask'])):
                        self.assert_words(words, limit)
                    self.assertIn(one['kind'], library.KINDS)
                    self.assertIs(type(one['coded']), bool)
                    self.assertFalse(one['coded'] and one['kind'] in library.NEVER_CODED)
                    self.assertTrue(2 <= len(one['sections']) <= 18 and len(one['ask']) <= 8)
                    self.assertEqual(len({part['title'].lower() for part in one['sections']}), len(one['sections']))
                    for part in one['sections']:
                        self.assertEqual(set(part), {'title', 'as', 'holds'} | ({'columns'} if part['as'] == 'table' else set()))
                        self.assertIn(part['as'], ('text', 'list', 'table'))
                        self.assertRegex(part['title'], TITLE)
                        self.assert_words(part['title'], 60)
                        self.assert_words(part['holds'], 240)

    def test_every_tables_columns_print_whole(self):
        seen, styles = set(), note_pdf._styles()
        for kind in library.types().values():
            for part in kind.sections:
                columns = part.get('columns', ())
                if not columns:
                    continue
                with self.subTest(kind.id, table=part['title']):
                    self.assertTrue(2 <= len(columns) <= 7)
                    self.assertEqual(len({one.lower() for one in columns}), len(columns))
                    for title in columns:
                        self.assertRegex(title, TITLE)
                        self.assertLessEqual(len(title), 30)
                        if (title, len(columns)) not in seen:
                            seen.add((title, len(columns)))
                            self.assertIsNone(note_document.printable_problem(title))
                            self.assertIsNotNone(note_pdf._fitted(title, note_pdf.cell_width(len(columns), 0),
                                                                  styles['column']), title)


class TheLibraryTests(SimpleTestCase):
    def test_it_covers_every_category_this_studio_codes_and_much_more(self):
        held = library.specialties()
        self.assertLessEqual(set(settings.SPECIALTY_SLUGS) | set(library.SHARED), set(held))
        self.assertGreaterEqual(len(held), 50)
        self.assertEqual(len(library.types()), 10 * len(held))  # no id twice
        self.assertEqual({kind.kind for kind in library.types().values()}, set(library.KINDS))
        self.assertEqual(tuple(library.SORTS), library.KINDS)
        for kind in library.types().values():
            self.assertEqual((library.find(kind.id), kind.version, len(kind.sha256)), (kind, library.RELEASE, 64))
        for unknown in ('', 'other', 'gi.colonoscopy', None, ['general.letter'], 5):
            self.assertIsNone(library.find(unknown))

    def test_a_practice_sees_its_own_first_then_what_everyone_makes_then_the_rest(self):
        order = [slug for slug, _name, _types in library.ordered(['ophthalmology-eyes', 'anesthesia', 'not-a-specialty'])]
        self.assertEqual(order[:4], ['ophthalmology-eyes', 'anesthesia', 'general', 'schedules'])
        self.assertEqual(sorted(order), sorted(library.specialties()))
        names = [library.specialties()[slug][0].lower() for slug in order[4:]]
        self.assertEqual(names, sorted(names))
        listed = instructions.kinds(['ophthalmology-eyes'])
        near, far = listed.split('EVERY OTHER KIND')
        for kind in library.types().values():  # the hearing agent may answer any of them
            self.assertIn(f'\n{kind.id} | {kind.name}', near if kind.specialty in ('ophthalmology-eyes', *library.SHARED) else far)

    def test_a_document_no_type_fits(self):
        for name, kind, expected in (('Fitness for duty statement', 'letter', ('Fitness for duty statement', 'letter', False)),
                                     ('', 'visit', (library.OTHER_NAME, 'visit', True)),
                                     (None, 'poem', (library.OTHER_NAME, 'report', True))):
            made = library.other(name, kind)
            self.assertEqual((made.id, (made.name, made.kind, made.coded), made.sections), ('other', expected, ()))
        self.assertIn('No outline', instructions.outline(made))

    def test_loading_the_module_reads_no_file(self):
        """A broken file fails here and at Dictation's first use, never the start of the whole application (D-DB-18)."""
        spec = importlib.util.spec_from_file_location('dictation.library_again', library.__file__)
        fresh = importlib.util.module_from_spec(spec)
        with mock.patch.dict('sys.modules', {spec.name: fresh}), \
                mock.patch.object(Path, 'read_text', side_effect=AssertionError('read at import')):
            spec.loader.exec_module(fresh)
        self.assertEqual(fresh.specialties.cache_info().currsize, 0)

    def test_a_file_of_another_specialty_or_schema_is_refused(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        good = json.loads((library.FOLDER / 'general.json').read_text('utf-8'))
        for change in ({'schema': 'dictation-library@2'}, {'specialty': 'schedules'}):
            (folder / 'general.json').write_text(json.dumps({**good, **change}), 'utf-8')
            with self.subTest(change), mock.patch.object(library, 'FOLDER', folder), self.assertRaises(ValueError):
                library.specialties.__wrapped__()
